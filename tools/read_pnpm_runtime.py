"""Read the authored pnpm v9 runtime/registry package boundary offline."""
import json
import re
from urllib.parse import urlsplit

import yaml


def _is_url(value):
    if not isinstance(value, str) or any(c.isspace() for c in value):
        return False
    url = urlsplit(value)
    return url.scheme in ('http', 'https') and bool(url.hostname) and url.username is None


def _runtime_resolution(resolution, name):
    if set(resolution) != {'type', 'variants'} or resolution['type'] != 'variations':
        return False
    variants = resolution['variants']
    if not isinstance(variants, list) or len(variants) != 1:
        return False
    variant, = variants
    if not isinstance(variant, dict) or set(variant) != {'resolution', 'targets'}:
        return False
    binary, targets = variant['resolution'], variant['targets']
    return (
        isinstance(binary, dict) and set(binary) == {'type', 'url', 'bin'}
        and binary['type'] == 'binary' and binary['bin'] == name and _is_url(binary['url'])
        and isinstance(targets, list) and len(targets) == 1 and isinstance(targets[0], dict)
        and set(targets[0]) == {'os', 'cpu'}
        and all(isinstance(value, str) and value for value in targets[0].values())
    )


def pnpm_runtime_coordinates(path):
    directory = path.parent
    lock = yaml.safe_load(path.read_text())
    if lock.get('lockfileVersion') != '9.0' or set(lock) != {'lockfileVersion', 'importers', 'packages', 'snapshots'}:
        raise ValueError(f'{path}: unsupported pnpm runtime lock')
    workspace = yaml.safe_load((directory/'pnpm-workspace.yaml').read_text())
    if workspace != {'packages': ['packages/*']}:
        raise ValueError(f'{path}: unsupported pnpm runtime workspace shape')
    members = {
        file.parent.relative_to(directory).as_posix(): file
        for file in directory.glob('packages/*/package.json')
    }
    if len(members) != 1 or set(lock['importers']) != {'.', *members}:
        raise ValueError(f'{path}: pnpm runtime importer/member mismatch')

    def pinned_imports(importer, field, declared):
        locked = lock['importers'][importer]
        if locked != {field: {name: {'specifier': version, 'version': version}
                              for name, version in declared.items()}}:
            raise ValueError(f'{path}: pnpm runtime importer conflicts with its literal manifest requests')
        return {(name, entry['version']) for name, entry in locked[field].items()}

    root = json.loads((directory/'package.json').read_text())
    runtimes = {}
    for entry in root['devEngines']['runtime']:
        name, version = entry['name'], entry['version']
        if (name not in {'node', 'deno', 'bun'} or name in runtimes
                or not isinstance(version, str) or not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', version)):
            raise ValueError(f'{path}: unsupported pnpm runtime request')
        runtimes[name] = 'runtime:' + version
    runtime_records = pinned_imports('.', 'devDependencies', runtimes)

    (member, manifest), = members.items()
    dependencies = json.loads(manifest.read_text())['dependencies']
    if any(not re.fullmatch(r'[a-z][a-z0-9_-]*', name) or not isinstance(version, str)
           or not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', version) for name, version in dependencies.items()):
        raise ValueError(f'{path}: expected literal registry dependency pins')
    registry_records = pinned_imports(member, 'dependencies', dependencies)
    keys = {f'{name}@{version}' for name, version in runtime_records | registry_records}
    if keys != set(lock['packages']) or lock['snapshots'] != dict.fromkeys(keys, {}):
        raise ValueError(f'{path}: inconsistent pnpm package and snapshot tables')

    for name, version in runtime_records | registry_records:
        record = lock['packages'][f'{name}@{version}']
        resolution = record.get('resolution')
        if set(record) != {'resolution'} or not isinstance(resolution, dict):
            raise ValueError(f'{path}: unsupported pnpm runtime fixture package record')
        if (name, version) in runtime_records:
            supported = _runtime_resolution(resolution, name)
        else:
            supported = set(resolution) == {'tarball'} and _is_url(resolution['tarball'])
        if not supported:
            raise ValueError(f'{path}: pnpm resolution disagrees with dependency protocol for {name}@{version}')
    return registry_records
