#!/usr/bin/env python3
"""Validate corpus data and provenance. Never run a scanner or target program."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import tomllib
import xml.etree.ElementTree as ET
import zipfile
from urllib.parse import urlsplit

import yaml
from jsonschema import Draft202012Validator, FormatChecker

if __name__ == '__main__' and not __package__:
    import observed_packages, runtime_evidence
else:
    from tools import observed_packages, runtime_evidence


class InvalidCorpus(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InvalidCorpus(message)


def matches_observed_version(name, version, method, output):
    if not isinstance(method, dict) or Path(method.get('entrypoint', '')).name != name:
        return False
    lines = output.splitlines()
    if name == 'java' and method.get('arguments') == ['--version']:
        return len(lines) == 3 and re.fullmatch(r'.*Runtime Environment .*\(build ' + re.escape(version) + r'\)', lines[1]) is not None
    if len(lines) != 1:
        return False
    if name == 'go' and method.get('arguments') == ['env', 'GOVERSION']:
        return lines[0] == 'go' + version
    if name == 'rustc' and method.get('arguments') == ['--version']:
        return re.fullmatch(r'rustc ' + re.escape(version) + r' \([a-f0-9]{9,40} \d{4}-\d{2}-\d{2}\)', lines[0]) is not None
    return lines[0] == version


def observed_members(kind, method, output):
    command = PurePosixPath(method['entrypoint']).name
    args = method['arguments']
    lines = output.splitlines()
    if kind == 'java-compiler':
        probe = 'if command -v javac >/dev/null; then exec javac -version; else echo absent; fi'
        if command != 'sh' or args != ['-ec', probe]:
            raise ValueError('unexpected javac observation command')
        if lines == ['absent']:
            return []
        pattern = r'(javac) (\S+)'
    elif command == 'dotnet' and kind == 'dotnet-sdks' and args == ['--list-sdks']:
        pattern = r'(\S+) \[/[^\]]*/sdk\]'
    elif command == 'dotnet' and kind == 'dotnet-frameworks' and args == ['--list-runtimes']:
        pattern = r'(\S+) (\S+) \[/[^\]]*/shared/\1\]'
    else:
        raise ValueError('unexpected installation observation command')
    if kind == 'java-compiler' and len(lines) != 1:
        raise ValueError('expected one javac observation')
    values = []
    for line in lines:
        match = re.fullmatch(pattern, line)
        if not match:
            raise ValueError('unexpected installation observation line')
        values.append(('dotnet-sdk', match[1]) if kind == 'dotnet-sdks' else match.groups())
    return sorted(set(values))


def keys(value, allowed, required=()):
    require(isinstance(value, dict), 'expected JSON object')
    require(set(value) <= set(allowed), 'unknown fields: '+str(sorted(set(value)-set(allowed))))
    require(set(required) <= set(value), 'missing required fields: '+str(sorted(set(required)-set(value))))


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def relative(root, value):
    require(isinstance(value, str) and value and '\\' not in value, 'invalid relative path')
    p = PurePosixPath(value)
    require(not p.is_absolute() and '..' not in p.parts and str(p) == value and value != '.', 'unsafe path: '+value)
    result = root.joinpath(*p.parts)
    require(not any(x.is_symlink() for x in [result, *result.parents] if x != root.parent), 'symlink in data path: '+value)
    require(result.resolve().is_relative_to(root.resolve()), 'path escapes data root: '+value)
    return result


def load(path):
    require(path.is_file() and path.stat().st_size <= 8 * 1024**2, 'missing or oversized JSON: '+str(path))
    def unique_pairs(pairs):
        result = {}
        for k, v in pairs:
            require(k not in result, 'duplicate JSON key: '+k)
            result[k] = v
        return result
    try:
        result = json.loads(path.read_text(), object_pairs_hook=unique_pairs)
        require(isinstance(result, dict), 'expected JSON object: '+str(path))
        return result
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise InvalidCorpus(str(error)) from error


def bundler_records(path):
    """Decode the single-remote GEM sections used by the line-record contracts."""
    rows = {}
    remotes, in_gem, in_specs = [], False, False
    for number, line in enumerate(path.read_text().splitlines()):
        if line and not line.startswith(' '):
            remotes, in_gem, in_specs = [], line == 'GEM', False
        elif in_gem and line.startswith('  remote: '):
            remotes.append(line.removeprefix('  remote: '))
        elif in_gem and line == '  specs:':
            in_specs = True
        elif in_specs and (match := re.fullmatch(r'    ([^ ()]+) \(([^() -]+)(?:-[^() ]+)?\)', line)):
            require(len(remotes) == 1, 'expected one registry for Bundler spec')
            rows[str(number)] = {'name': match[1], 'version': match[2], 'registry': remotes[0]}
    return {'lines': rows}


def file_ref(root, ref):
    require(isinstance(ref, dict) and isinstance(ref.get('sha256'), str) and re.fullmatch(r'[0-9a-f]{64}', ref['sha256']), 'missing SHA-256')
    path = relative(root, ref.get('path'))
    require(path.is_file() and not path.is_symlink(), 'missing regular file: '+str(path))
    require(digest(path) == ref['sha256'], 'hash mismatch: '+str(path))
    return path


def text(value):
    return isinstance(value, str) and bool(value.strip()) and not any(ord(c) < 32 for c in value)


def fixture_file_limit(path):
    """Allow small binary metadata contracts without relaxing text limits."""
    suffix = path.suffix.lower()
    if suffix in {'.jar', '.war', '.whl', '.egg', '.nupkg'}:
        require(path.stat().st_size <= 65536, 'binary fixture is not minimized')
        try:
            with zipfile.ZipFile(path) as archive:
                entries = archive.infolist()
                require(len(entries) <= 64 and sum(e.file_size for e in entries) <= 65536,
                        'ZIP fixture is not minimized')
                require(all(e.file_size <= 8192 for e in entries), 'ZIP member is not minimized')
                require(archive.testzip() is None, 'invalid ZIP fixture CRC')
        except InvalidCorpus:
            raise
        except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as error:
            raise InvalidCorpus('invalid ZIP fixture') from error
        return 65536
    sdist = path.name.endswith(('.tar.gz', '.tar.bz2'))
    if sdist or suffix in {'.gem', '.tgz'}:
        require(path.stat().st_size <= 65536, 'binary fixture is not minimized')
        import tarfile
        member = 'metadata.gz' if suffix == '.gem' else 'package/package.json'
        mode = 'r:' if suffix == '.gem' else 'r:gz'
        if sdist:
            member = path.name.rsplit('.tar.', 1)[0] + '/PKG-INFO'
            if path.read_bytes().startswith(b'BZh'):
                mode = 'r:bz2'
        try:
            with tarfile.open(path, mode) as archive:
                entries = archive.getmembers()
                require(len(entries) <= 64 and sum(e.size for e in entries) <= 65536 and
                        all(e.isfile() and e.size <= 8192 for e in entries), 'invalid package members')
                require(sum(e.name == member for e in entries) == 1, 'missing or duplicate package metadata')
        except (tarfile.TarError, OSError, EOFError) as error:
            raise InvalidCorpus('invalid package archive') from error
        return 65536
    magic = {'.deb': b'!<arch>\n', '.rpm': bytes.fromhex('edabeedb')}.get(suffix)
    if path.name == 'rpmdb.sqlite':
        magic = b'SQLite format 3\x00'
    if magic:
        with path.open('rb') as stream:
            require(stream.read(len(magic)) == magic, 'invalid binary fixture magic')
        return 65536
    return 8192


def validate_archive(pop, ids):
    for field in ('embedded_jars','containment_edges', 'archive_references'):
        enabled = field in pop['metrics']
        require(enabled == (field in pop), 'inconsistent archive metric')
        if enabled:
            require(pop['lifecycle'] == 'artifact' and pop['closed_world'], 'archive scope must be closed')
    parents = {}
    for edge in pop.get('containment_edges', []):
        parent, child = edge['from'], edge['to']
        require(parent in ids and child in ids and child not in parents, 'invalid containment parent')
        parents[child] = parent
    for child in parents:
        visited = set()
        while child in parents:
            require(child not in visited, 'cyclic containment')
            visited.add(child)
            child = parents[child]
    paths = set()
    for jar in pop.get('embedded_jars', []):
        member = PurePosixPath(jar['path'])
        require(jar['owner'] in ids and jar['path'] not in paths, 'unknown owner or duplicate JAR path')
        paths.add(jar['path'])
        require(not member.is_absolute() and '..' not in member.parts and str(member) == jar['path']
                and chr(92) not in jar['path'], 'invalid JAR path')
        require((jar['version'] is None and jar['name'] == member.name)
                or (text(jar['version']) and len(jar['name'].split(':')) == 2
                    and all(text(x) for x in jar['name'].split(':'))), 'invalid JAR identity')
    for ref in pop.get('archive_references', []):
        require(ref['owner'] in ids and all(text(v) for v in ref.values()), 'invalid archive owner or value')
        member = PurePosixPath(ref['path'])
        require(not member.is_absolute() and member.parts and '..' not in member.parts
                and str(member) == ref['path'] and chr(92) not in ref['path'], 'invalid archive path')
        require((ref['kind'] == 'locked') == ('version' in ref) and
                (ref['kind'] == 'declared' or 'requirement' not in ref), 'invalid archive version')


def validate(root):
    root = root.resolve()
    schemas = {}
    for name in ['catalog','case','expected']:
        schema = load(Path(__file__).resolve().parents[1]/'schema'/(name+'.schema.json'))
        Draft202012Validator.check_schema(schema)
        schemas[name] = Draft202012Validator(schema, format_checker=FormatChecker())
    def structure(name, value):
        error = next(schemas[name].iter_errors(value), None)
        require(error is None, 'schema '+name+': '+str(error.message if error else ''))
    catalog = load(root/'catalog.json')
    structure('catalog', catalog)
    keys(catalog, {'schema_version','cases'})
    require(catalog.get('schema_version') == 1, 'unsupported catalog version')
    entries = catalog.get('cases')
    require(isinstance(entries, list) and entries, 'empty catalog')
    ids, paths = set(), set()
    summary = {'cases': 0, 'observed_images': 0, 'authored_contracts': 0, 'populations': 0, 'coordinate_expectations': 0, 'unknown_version_expectations': 0, 'runtime_cases': 0, 'runtime_records': 0, 'installed_runtime_records': 0}
    for entry in entries:
        keys(entry, {'id','path','sha256'})
        cid = entry.get('id')
        require(text(cid) and re.fullmatch(r'[a-z0-9]+(?:[.-][a-z0-9]+)*', cid), 'invalid case id')
        require(cid not in ids, 'duplicate case id: '+cid)
        ids.add(cid)
        require(entry.get('path') == 'cases/'+cid+'/case.json', 'case id/path mismatch')
        path = file_ref(root, entry)
        paths.add(path)
        case = load(path)
        structure('case', case)
        keys(case, {'schema_version','id','title','category','target','expectations','provenance','evidence','limitations'})
        home = path.parent
        require(case.get('schema_version') == 1 and case.get('id') == cid, 'case identity/version mismatch')
        require(text(case.get('title')) and case.get('limitations'), 'missing title or limitations')
        registered = {'case.json'}
        expected_path = file_ref(home, case.get('expectations'))
        registered.add(str(expected_path.relative_to(home)))
        expected = load(expected_path)
        structure('expected', expected)
        keys(expected, {'schema_version','populations','runtime_requirements','installed_runtimes','tool_inventories','workload_images'})
        require(expected.get('schema_version') == 1, 'unsupported expectations version')
        refs = case.get('evidence')
        require(isinstance(refs, list) and refs, 'missing evidence')
        evidence_paths = set()
        for ref in refs:
            keys(ref, {'path','sha256','method','claim'})
            require(isinstance(ref.get('method'), (str, dict)), 'invalid evidence method')
            if isinstance(ref.get('method'), dict):
                keys(ref['method'], {'entrypoint','arguments'}, {'entrypoint','arguments'})
                require(text(ref['method']['entrypoint']) and isinstance(ref['method']['arguments'], list) and all(isinstance(a,str) for a in ref['method']['arguments']), 'invalid oracle command data')
            ep = file_ref(home, ref)
            name = str(ep.relative_to(home))
            require(name not in evidence_paths, 'duplicate evidence: '+name)
            require(ref.get('method') and text(ref.get('claim')), 'missing evidence method/claim')
            evidence_paths.add(name)
            registered.add(name)
        target, provenance = case.get('target', {}), case.get('provenance', {})
        require(isinstance(target,dict) and isinstance(provenance,dict), 'invalid target or provenance')
        if case.get('category') == 'observed-image':
            keys(target, {'kind','reference','platform','config_digest'})
            keys(provenance, {'observed_at','observed_reference','index_reference','oracle_network','oracle_image_read_only','oracle_memory_bytes','oracle_cpus','oracle_tooling'})
            require(target.get('kind') == 'oci-image', 'observed image needs OCI target')
            require(re.fullmatch(r'[^\s@]+@sha256:[0-9a-f]{64}', target.get('reference', '')), 'mutable image reference')
            require(re.fullmatch(r'linux/(amd64|arm64)', target.get('platform', '')), 'explicit image platform required')
            require(re.fullmatch(r'sha256:[0-9a-f]{64}', target.get('config_digest', '')), 'image config digest required')
            manifest = home/'evidence/image-manifest.json'
            require('evidence/image-manifest.json' in evidence_paths, 'missing manifest evidence')
            require('sha256:'+digest(manifest) == target['reference'].rsplit('@', 1)[1], 'image manifest digest mismatch')
            require(load(manifest).get('config', {}).get('digest') == target['config_digest'], 'image config mismatch')
            index = home/'evidence/image-reference.json'
            require('evidence/image-reference.json' in evidence_paths and provenance.get('index_reference','').endswith('@sha256:'+digest(index)), 'image index digest mismatch')
            index_data = load(index)
            if 'manifests' in index_data:
                require(any(m.get('digest') == target['reference'].rsplit('@',1)[1] and m.get('platform',{}).get('os','')+'/'+m.get('platform',{}).get('architecture','') == target['platform'] for m in index_data['manifests']), 'image platform/manifest mismatch')
            else:
                require(digest(index) == digest(manifest), 'image reference/manifest mismatch')
            try:
                observed = datetime.datetime.fromisoformat(provenance['observed_at'])
                require(observed.tzinfo is not None, 'observation timestamp needs timezone')
            except (KeyError, ValueError) as error:
                raise InvalidCorpus('invalid observation time') from error
            require(provenance.get('oracle_network') == 'none' and provenance.get('oracle_image_read_only') is True, 'missing observation boundary')
            summary['observed_images'] += 1
        else:
            keys(target, {'kind','directory','files','layout'})
            require(target.get('layout','project') in {'project','rootfs','installed-prefix','kubernetes'}, 'unknown fixture layout')
            keys(provenance, {'authored_by','basis','specifications'})
            require(case.get('category') == 'authored-contract' and target.get('kind') == 'files', 'unknown case category')
            require(text(provenance.get('authored_by')) and text(provenance.get('basis')), 'missing authored provenance')
            directory = relative(home, target.get('directory'))
            require(directory.is_dir(), 'missing fixture directory')
            require(len(target.get('files', [])) <= 16, 'authored fixture has too many files; minimize it')
            declared = set()
            input_bytes = 0
            binary_input = False
            for ref in target.get('files', []):
                fp = file_ref(home, ref)
                limit = fixture_file_limit(fp)
                binary_input |= limit > 8192
                require(fp.stat().st_size <= limit, 'authored fixture is not minimized: '+str(fp))
                input_bytes += fp.stat().st_size
                require(input_bytes <= 131072, 'authored fixture input exceeds 128 KiB; minimize it')
                require(fp.is_relative_to(directory), 'fixture file outside input directory')
                require(fp not in declared, 'duplicate fixture file')
                if fp.name.endswith(('.toml', '.py.lock', '.pyw.lock')) or fp.name in {'Cargo.lock','uv.lock','poetry.lock'}:
                    try: tomllib.loads(fp.read_text())
                    except (ValueError,UnicodeError) as error: raise InvalidCorpus('invalid TOML fixture: '+str(fp)) from error
                elif (fp.name.endswith('.sbt.lock') or fp.suffix in {'.json', '.module'}
                      or fp.name in {'Pipfile.lock', 'bun.lock', 'deno.lock', 'renv.lock',
                                     'Package.resolved', 'conan.lock', '.nupkg.metadata'}):
                    load(fp)
                elif fp.suffix in {'.yaml','.yml'} or fp.name in {'pixi.lock', 'shard.lock', 'pubspec.lock', 'Podfile.lock', 'stack.yaml.lock'} or (fp.name == 'yarn.lock' and fp.read_text().lstrip().startswith('__metadata:')):
                    try:
                        docs = list(yaml.safe_load_all(fp.read_text()))
                        require(docs and all(isinstance(d,dict) for d in docs), 'invalid YAML document type: '+str(fp))
                    except yaml.YAMLError as error: raise InvalidCorpus('invalid YAML fixture: '+str(fp)) from error
                elif fp.suffix in {'.xml', '.pom', '.nuspec'}:
                    try: ET.fromstring(fp.read_bytes())
                    except ET.ParseError as error: raise InvalidCorpus('invalid XML fixture: '+str(fp)) from error
                declared.add(fp)
                registered.add(str(fp.relative_to(home)))
            require(binary_input or input_bytes <= 32768, 'text fixture input exceeds 32 KiB; minimize it')
            require(declared and declared == {f for f in directory.rglob('*') if f.is_file()}, 'fixture file inventory mismatch')
            summary['authored_contracts'] += 1
        populations = expected.get('populations')
        require(isinstance(populations, list) and (populations or 'runtime_requirements' in expected or 'installed_runtimes' in expected or 'tool_inventories' in expected or 'workload_images' in expected), 'missing evaluation')
        if 'tool_inventories' in expected:
            require(target['kind'] == 'oci-image', 'installation observations require an image')
            methods = {r['path']: r['method'] for r in refs}
            inventories = expected['tool_inventories']
            require(len({r['kind'] for r in inventories}) == len(inventories), 'duplicate installation inventory')
            for group in inventories:
                method = methods.get(group['evidence'])
                require(isinstance(method, dict), 'missing installation observation')
                try:
                    pairs = observed_members(group['kind'], method, (home/group['evidence']).read_text())
                except ValueError as exc:
                    raise InvalidCorpus(str(exc)) from exc
                require(pairs == sorted((m['name'], m['version']) for m in group['members']), 'installation inventory differs from observation')
        if target.get('layout') == 'kubernetes' or 'workload_images' in expected:
            require(target.get('layout') == 'kubernetes' and expected.get('workload_images'), 'missing workload declarations')
            require({'evidence/manifest.json','evidence/config.json'} <= evidence_paths, 'missing workload image evidence')
            manifest = load(home/'evidence/manifest.json')
            require(manifest['config']['digest'] == 'sha256:'+digest(home/'evidence/config.json') and
                    manifest['config']['size'] == (home/'evidence/config.json').stat().st_size and manifest['layers'] == [],
                    'inconsistent empty fixture image')
            image = 'localhost:5000/benchmark/empty@sha256:'+digest(home/'evidence/manifest.json')
            require(all(r['image'] == image for r in expected['workload_images']), 'unexpected fixture image')
        if 'installed_runtimes' in expected:
            require(target['kind'] == 'oci-image', 'installed runtimes require an observed image')
            observations = {ref['path']: ref['method'] for ref in refs}
            for runtime in expected['installed_runtimes']:
                method = observations.get(runtime['evidence'])
                require(isinstance(method, dict) and matches_observed_version(runtime['name'], runtime['version'], method,
                                                 (home/runtime['evidence']).read_text()),
                        'runtime version differs from its recorded output')
            summary['installed_runtime_records'] += len(expected['installed_runtimes'])
        if 'runtime_requirements' in expected:
            require(target['kind'] == 'files' and target.get('layout', 'project') == 'project', 'runtime declarations require project files')
            for record in expected['runtime_requirements']:
                source = record['input']
                require(source in evidence_paths and relative(home, source) in declared, 'unregistered runtime evidence')
                scope = directory if record['scope'] == '.' else relative(directory, record['scope'])
                require(scope.exists() and (scope == directory or scope in declared or any(p.is_relative_to(scope) for p in declared)), 'unknown runtime scope')
                selector = record['selector']
                require(selector == 'filename' or re.fullmatch(r'line:[1-9][0-9]*|(?:/(?:[^~]|~[01])*)+', selector), 'invalid runtime selector')
                try:
                    runtime_evidence.verify(home/source, record, load)
                except ValueError as exc:
                    raise InvalidCorpus(f'{cid}: {exc}') from exc
            summary['runtime_cases'] += 1
            summary['runtime_records'] += len(expected['runtime_requirements'])
        population_ids = set()
        for pop in populations:
            keys(pop, {'id','ecosystem','lifecycle','identity_fields','comparison','closed_world','metrics','coverage','evidence','packages','dependencies','forbidden_packages','source_records','root_dependencies','replacements','record_dependencies','configuration_memberships','embedded_jars','containment_edges','archive_references'})
            pid = pop.get('id')
            require(text(pid) and pid not in population_ids, 'duplicate/invalid population id')
            population_ids.add(pid)
            require(pop.get('ecosystem') in {'apk', 'deb', 'pypi', 'npm', 'gem', 'composer', 'r', 'golang', 'cargo', 'nuget', 'swift', 'maven', 'conda', 'jsr', 'conan', 'pub', 'julia', 'hex', 'rpm', 'cocoapods', 'hackage','helm','shards','github-actions','pear','wordpress'}, 'unknown ecosystem')
            require(pop.get('lifecycle') in {'installed', 'installed-metadata', 'resolved-declaration', 'declared', 'declared-project', 'artifact'}, 'unknown lifecycle')
            require(pop.get('identity_fields') == ['name', 'version'] and pop.get('comparison') == 'distinct-coordinates', 'undefined comparison')
            require(isinstance(pop.get('closed_world'), bool) and text(pop.get('coverage')), 'missing population boundary')
            metrics = pop.get('metrics', [])
            require(metrics and len(metrics) == len(set(metrics)) and set(metrics) <= {'artifact_sha256','coordinate_recall','coordinate_precision','dependency_edges','declared_distribution_urls','declared_origins','recorded_origins','forbidden_packages','source_records','empty_inventory','root_dependencies','go_replacements','record_dependencies','configuration_memberships','embedded_jars','containment_edges','archive_references'}, 'invalid metrics')
            require('recorded_origins' not in metrics or pop.get('lifecycle') in {'installed','installed-metadata'}, 'recorded origins require installed metadata')
            require('coordinate_precision' not in metrics or pop['closed_world'], 'precision on an open population')
            if case['category'] == 'observed-image':
                require(not pop['closed_world'] and metrics == ['coordinate_recall'],
                        f'{cid} {pid}: observed populations are open and recall-only')
            require(pop.get('evidence') and set(pop['evidence']) <= evidence_paths, 'population evidence not registered')
            packages = pop.get('packages')
            require(isinstance(packages, list) and (bool(packages) or metrics == ['empty_inventory'] and pop['closed_world']), 'empty expected packages require empty_inventory')
            require('empty_inventory' not in metrics or not packages, 'empty_inventory must have no packages')
            pkg_ids, coordinates = set(), set()
            for package in packages:
                keys(package, {'id','name','version','version_status','artifact_sha256','declared_distribution_url','declared_origins','recorded_origins'})
                require(all(text(package.get(k)) for k in ['id','name']), 'invalid expected identity')
                require('version' in package and (text(package['version']) or (package['version'] is None and package.get('version_status') == 'unknown')), 'invalid expected version')
                require(package.get('version_status') is None or (package['version'] is None and package['version_status'] == 'unknown'), 'contradictory version status')
                if package['version'] is None: summary['unknown_version_expectations'] += 1
                require(('artifact_sha256' in metrics) == ('artifact_sha256' in package), 'inconsistent artifact digest metric')
                if 'artifact_sha256' in metrics:
                    files = target.get('files', [])
                    require(pop['lifecycle'] == 'artifact' and len(packages) == len(files) == 1
                            and files[0]['path'] in pop['evidence']
                            and package['artifact_sha256'] == files[0]['sha256'], 'artifact digest must match the sole input')
                pair = (package['name'], package['version'])
                require(package['id'] not in pkg_ids and pair not in coordinates, 'duplicate expected identity')
                pkg_ids.add(package['id']); coordinates.add(pair)
                if pop['ecosystem'] == 'pypi':
                    require(re.sub(r'[-_.]+', '-', package['name']).lower() == package['name'], 'noncanonical PyPI name')
                if pop['ecosystem'] == 'nuget':
                    require(package['name'].lower() == package['name'], 'noncanonical NuGet name')
                if 'declared_distribution_urls' in metrics:
                    require(re.fullmatch(r'https://[^\s]+', package.get('declared_distribution_url','')), 'missing declared URL')
                for metric in ['declared_origins','recorded_origins']:
                    if metric in metrics:
                        require(metric in package, 'missing expected origins')
                    if metric not in package:
                        continue
                    origins = package[metric]
                    require(isinstance(origins, list) and len(origins) <= 32, 'invalid expected origins')
                    seen_origins = set()
                    for origin in origins:
                        keys(origin, {'kind','url','revision','subdirectory'}, {'kind','url'})
                        require(origin['kind'] in {'declared_registry','download_url','vcs'}, 'unknown origin kind')
                        require(text(origin['url']) and not re.search(r'\s', origin['url']), 'invalid origin URL')
                        try:
                            parsed = urlsplit(origin['url'])
                        except ValueError as error:
                            raise InvalidCorpus('invalid origin URL') from error
                        require(parsed.scheme in {'https','http','ssh','git'} and parsed.hostname and parsed.username is None and parsed.password is None and not parsed.query and not parsed.fragment, 'origin URL must be a clean explicit locator')
                        require(origin['kind'] == 'vcs' or parsed.scheme in {'http','https'}, 'unsupported distribution scheme')
                        for field in ['revision','subdirectory']:
                            if field in origin:
                                require(origin['kind'] == 'vcs' and text(origin[field]), 'invalid VCS origin field')
                        if 'revision' in origin:
                            require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]{0,127}', origin['revision']) and '..' not in origin['revision'], 'invalid VCS revision')
                        if 'subdirectory' in origin:
                            subdir = PurePosixPath(origin['subdirectory'])
                            require(not subdir.is_absolute() and '..' not in subdir.parts and str(subdir) == origin['subdirectory'] and str(subdir) != '.' and not re.search(r'[\\\x00\r\n]', origin['subdirectory']), 'invalid VCS subdirectory')
                        key = (origin['kind'], origin['url'], origin.get('revision',''), origin.get('subdirectory',''))
                        require(key not in seen_origins, 'duplicate expected origin')
                        seen_origins.add(key)
            if 'configuration_memberships' in metrics:
                require(pop['ecosystem'] == 'maven' and pop['lifecycle'] == 'resolved-declaration'
                        and pop['closed_world'], 'configuration memberships require closed resolved JVM records')
                memberships = pop.get('configuration_memberships')
                require(isinstance(memberships, list) and 0 < len(memberships) <= 64,
                        'undefined configuration memberships')
                inputs = {r['path'] for r in case['target'].get('files', [])}
                seen_memberships = set()
                for membership in memberships:
                    keys(membership, {'package','input','configurations'}, {'package','input','configurations'})
                    require(membership['package'] in pkg_ids and membership['input'] in inputs
                            and membership['input'] in pop['evidence'], 'unregistered configuration membership')
                    source = PurePosixPath(membership['input'])
                    names = membership['configurations']
                    if source.parent.parts[-2:] == ('gradle', 'dependency-locks'):
                        config = source.stem.removeprefix('buildscript-')
                        require(source.suffix == '.lockfile' and names == [config],
                                'configuration must match the legacy lock filename')
                    else:
                        require(source.name in {'gradle.lockfile','buildscript-gradle.lockfile'},
                                'unsupported configuration input')
                    require(isinstance(names, list) and 0 < len(names) <= 32
                            and all(text(n) and not re.search(r'[\s,=]', n) for n in names)
                            and len(names) == len(set(names)), 'invalid configuration names')
                    key = membership['package'], membership['input']
                    require(key not in seen_memberships, 'duplicate configuration membership')
                    seen_memberships.add(key)
                require({m['package'] for m in memberships} == pkg_ids, 'configuration memberships omit packages')
            if 'source_records' in metrics:
                require(pop['closed_world'] and pop.get('source_records'), 'source records require a closed explicit set')
                by_id = {p['id']: p for p in packages}
                seen_records = set()
                input_paths = {ref['path'] for ref in case['target'].get('files', [])}
                for record in pop['source_records']:
                    require(record['package'] in by_id and record['input'] in input_paths, 'unregistered source record')
                    selector = record['input'], record['pointer']
                    require(selector not in seen_records, 'duplicate source record selector')
                    seen_records.add(selector)
                    require(re.fullmatch(r'(?:/(?:[^~]|~[01])*)+', record['pointer']), 'invalid JSON pointer')
                    path = relative(home, record['input'])
                    require(path.suffix in {'.json','.lock','.yaml'}, 'unsupported source-record format')
                    try:
                        if path.name == 'Gemfile.lock':
                            require(pop['ecosystem'] == 'gem' and re.fullmatch(r'/lines/(0|[1-9][0-9]*)', record['pointer']),
                                    'invalid Bundler record selector')
                            value = bundler_records(path)
                        elif path.suffix == '.yaml' or path.name == 'yarn.lock':
                            value = list(yaml.safe_load_all(path.read_text()))
                        else:
                            value = load(path) if path.suffix == '.json' else tomllib.loads(path.read_text())
                        value, token = runtime_evidence.resolve(value, record['pointer'])
                        require(isinstance(value,dict), 'source record must select an object')
                        package = by_id[record['package']]
                        name = value.get('name')
                        if name is None and pop['ecosystem'] == 'npm' and 'node_modules/' in token:
                            name = token.rsplit('node_modules/',1)[1]
                        version = value.get('version')
                        if path.name == 'Gemfile.lock':
                            require(record['declared_origins'] == [{'kind':'declared_registry','url':value['registry']}],
                                    'Bundler origin differs from the owning GEM section')
                        elif pop['ecosystem'] == 'npm' and path.name == 'pnpm-lock.yaml':
                            base = token.lstrip('/').split('(',1)[0]
                            name, separator, version = base.rpartition('@')
                            require(bool(separator), 'invalid pnpm record identity')
                        elif pop['ecosystem'] == 'npm' and path.name == 'yarn.lock':
                            resolution = value.get('resolution','')
                            at = resolution.find('@',1 if resolution.startswith('@') else 0)
                            require(at > 0, 'invalid Yarn record identity')
                            name = resolution[:at]
                        if pop['ecosystem'] == 'pypi' and isinstance(name,str):
                            name = re.sub(r'[-_.]+','-',name).lower()
                        require(name == package['name'] and version == package['version'],
                                'source record identity differs from referenced package')
                    except InvalidCorpus:
                        raise
                    except (KeyError,IndexError,ValueError,TypeError,tomllib.TOMLDecodeError,yaml.YAMLError) as error:
                        raise InvalidCorpus('source-record pointer does not resolve') from error
                    require('declared_origins' in by_id[record['package']], 'source record lacks package origin union')
                    require(all(origin in by_id[record['package']]['declared_origins'] for origin in record['declared_origins']),
                            'source-record origin outside package origin union')
                require({r['package'] for r in pop['source_records']} == pkg_ids, 'source records omit an expected package')
                for package in packages:
                    observed = {json.dumps(o, sort_keys=True) for r in pop['source_records']
                                if r['package'] == package['id'] for o in r['declared_origins']}
                    require(observed == {json.dumps(o, sort_keys=True) for o in package['declared_origins']},
                            'source-record origins do not equal package origin union')
            if 'record_dependencies' in metrics:
                require(pop['closed_world'] and 'source_records' in metrics and isinstance(pop.get('record_dependencies'),list), 'record dependencies require explicit source records')
                seen_edges = set()
                for edge in pop['record_dependencies']:
                    keys(edge, {'from','to','relationship'}, {'from','to','relationship'})
                    endpoints = []
                    for field in ['from','to']:
                        keys(edge[field], {'input','pointer'}, {'input','pointer'})
                        selector = edge[field]['input'], edge[field]['pointer']
                        require(selector in seen_records, 'dangling record dependency')
                        endpoints.append(selector)
                    require(edge['relationship'] == 'depends_on', 'invalid record relationship')
                    key = tuple(endpoints)
                    require(key not in seen_edges, 'duplicate record dependency')
                    seen_edges.add(key)
            if 'root_dependencies' in metrics:
                require(pop['closed_world'] and isinstance(pop.get('root_dependencies'),list), 'root dependencies require a closed explicit set')
                seen_roots = set()
                for edge in pop['root_dependencies']:
                    require(edge['to'] in pkg_ids, 'dangling root dependency')
                    scopes = {'pypi':{'base','extra','group'}, 'maven':{'maven'}, 'nuget':{'nuget'},
                              'golang':{'go'}, 'cargo':{'cargo'}, 'npm':{'node','deno'},
                              'jsr':{'deno'}, 'composer':{'composer'}, 'gem':{'bundler'}}
                    require(edge['scope'] in scopes.get(pop['ecosystem'],set())
                            and (edge['name'] == '' if edge['scope'] == 'base' else text(edge['name'])), 'root scope ecosystem mismatch')
                    require(edge['scope'] != 'node' or edge['name'] in {'prod','dev','optional'}, 'invalid Node root scope')
                    require(edge['scope'] != 'deno' or edge['name'] == 'runtime', 'invalid Deno root scope')
                    require(edge['scope'] != 'composer' or edge['name'] in {'prod','dev'}, 'invalid Composer root scope')
                    require(edge['scope'] != 'bundler' or edge['name'] == 'declared', 'invalid Bundler root scope')
                    require(edge['scope'] != 'go' or edge['name'] == 'direct', 'invalid Go root scope')
                    require(edge['scope'] != 'nuget' or re.fullmatch(r'[A-Za-z0-9._,+=/\-]+',edge['name']), 'invalid NuGet target scope')
                    require(edge['scope'] != 'maven' or edge['name'] in {'compile','runtime','test','provided','system'}, 'invalid Maven root scope')
                    normalized = re.sub(r'[-_.]+','-',edge['name']).lower()
                    require(edge['scope'] in {'nuget','cargo'} or edge['name'] == normalized, 'noncanonical root scope name')
                    key = edge['to'], edge['scope'], edge['name'] if edge['scope'] in {'nuget','cargo'} else normalized
                    require(key not in seen_roots, 'duplicate root dependency')
                    seen_roots.add(key)
            if 'go_replacements' in metrics:
                require(pop['ecosystem'] == 'golang' and pop['closed_world'] and isinstance(pop.get('replacements'),list), 'Go replacements require a closed Go population')
                seen_replacements = set()
                for replacement in pop['replacements']:
                    keys(replacement, {'package','kind','target','version'}, {'package','kind','target','version'})
                    require(replacement['package'] in pkg_ids, 'dangling Go replacement')
                    target, version = replacement['target'], replacement['version']
                    require(text(target) and not re.search(r'[\\\s]',target), 'invalid Go replacement target')
                    if replacement['kind'] == 'local':
                        require(target.startswith(('./','../')) and version is None, 'local Go replacement has a module version or nonlocal target')
                    else:
                        require(replacement['kind'] == 'module' and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._~+!/-]*',target) and not target.startswith(('./','../')) and isinstance(version,str) and re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+[A-Za-z0-9.+-]*',version), 'invalid module Go replacement')
                    key = replacement['package'], replacement['kind'], target, version
                    require(key not in seen_replacements, 'duplicate Go replacement')
                    seen_replacements.add(key)
            validate_archive(pop, pkg_ids)
            for edge in pop.get('dependencies', []):
                keys(edge, {'from','to','relationship'})
                require(edge.get('from') in pkg_ids and edge.get('to') in pkg_ids and edge.get('relationship') == 'depends_on', 'dangling dependency edge')
            require('dependency_edges' not in metrics or 'dependencies' in pop, 'missing expected dependencies')
            for forbidden in pop.get('forbidden_packages', []):
                keys(forbidden, {'name','version'})
                require(text(forbidden.get('name')) and text(forbidden.get('version')), 'invalid negative assertion')
                require((forbidden['name'], forbidden['version']) not in coordinates, 'contradictory negative assertion')
            require('forbidden_packages' not in metrics or pop.get('forbidden_packages'), 'missing negative assertions')
            summary['populations'] += 1
            summary['coordinate_expectations'] += len(packages)
        if case['category'] == 'observed-image':
            try:
                observed_packages.verify(home, populations, {r['path']: r['method'] for r in refs})
            except ValueError as exc:
                raise InvalidCorpus(str(exc)) from exc
        actual = {str(f.relative_to(home)) for f in home.rglob('*') if f.is_file()}
        require(not any(f.is_symlink() for f in home.rglob('*')), 'symlink in case data')
        require(actual == registered, 'unregistered case files: '+str(sorted(actual ^ registered)))
        summary['cases'] += 1
    require(paths == set((root/'cases').glob('*/case.json')), 'unregistered case')
    require({p.name for p in (root/'cases').iterdir()} == ids, 'unregistered case directory')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result = validate(args.root)
    except InvalidCorpus as error:
        parser.exit(1, 'Invalid corpus: '+str(error)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
