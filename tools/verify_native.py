"""Check authored answers with package-manager readers. Never install or run a fixture."""
import argparse
import base64
import csv
from email.parser import BytesHeaderParser
from hashlib import sha256
from io import BytesIO, StringIO
import json
import os
from pathlib import Path, PurePosixPath
import re
from stat import S_IFMT, S_IFREG
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from uuid import UUID
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import yaml
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

if __name__ == '__main__' and not __package__:
    import read_conan, read_go_mvs, read_gradle_module, read_hackage, read_pub, read_renv, read_shards, read_wordpress
    import read_lock_exclusions, read_maven_declarations, read_maven_exclusions, read_maven_local
    import read_mix, read_npm_installed, read_nuget_cache, read_nuget_packages_config
    import read_pnpm_runtime, read_uv_static
    import read_pdm, read_pear, read_pipenv, read_pyproject, read_rebar, read_requirements
else:
    from tools import read_conan, read_go_mvs, read_gradle_module, read_hackage, read_pub, read_renv, read_shards, read_wordpress
    from tools import read_lock_exclusions, read_maven_declarations, read_maven_exclusions, read_maven_local
    from tools import read_mix, read_npm_installed, read_nuget_cache, read_nuget_packages_config
    from tools import read_pnpm_runtime, read_uv_static
    from tools import read_pdm, read_pear, read_pipenv, read_pyproject, read_rebar, read_requirements

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / 'cases'


def read(path):
    return json.loads(path.read_text())


def command(*args, text=True, **env):
    return subprocess.check_output(args, cwd=ROOT, text=text, timeout=60, env={**os.environ, **env})


def population(home, ecosystem, *, lifecycle=None):
    matches = [p for p in read(home / 'expected.json')['populations']
               if p['ecosystem'] == ecosystem and (lifecycle is None or p['lifecycle'] == lifecycle)]
    if len(matches) != 1:
        raise ValueError(f'{home.name}: need a single {ecosystem} population')
    return matches[0]


def check(home, ecosystem, coordinates, *, direct, edges=None, replacements=None, scopes=None,
          records=None, record_edges=None, origins=None, recorded_origins=None, forbidden=None, memberships=None,
          lifecycle=None):
    pop = population(home, ecosystem, lifecycle=lifecycle)
    ids = {p['id']: (p['name'], p['version']) for p in pop['packages']}

    def compare(field, actual, expected):
        if actual != expected:
            raise ValueError(f'{home.name} {field}: reader-only {actual - expected}, answer-only {expected - actual}')

    checked = set()
    remaining = set(pop['metrics']) - {'coordinate_precision', 'coordinate_recall', 'empty_inventory'}
    inventory = 'coordinates' if ids else 'empty_inventory'
    if coordinates is not None:
        compare('coordinates', coordinates, set(ids.values()))
        checked.add(inventory)
    else:
        remaining.add(inventory)
    if edges is not None and 'dependency_edges' in pop['metrics']:
        compare('edges', edges, {(ids[e['from']], ids[e['to']]) for e in pop['dependencies']})
        checked.add('dependency_edges')
    if direct is not None and 'root_dependencies' in pop['metrics']:
        compare('root targets', direct, {ids[e['to']] for e in pop['root_dependencies']})
        checked.add('root_targets')
        remaining.remove('root_dependencies')
        if scopes is not None:
            compare('root scopes', scopes,
                    {(ids[e['to']], e['scope'], e['name']) for e in pop['root_dependencies']})
            checked.add('root_scopes')
        else:
            remaining.add('root_scopes')
    if replacements is not None and 'go_replacements' in pop['metrics']:
        compare('replacements', replacements,
                {(ids[r['package']], r['target'], r['version']) for r in pop['replacements']})
        checked.add('go_replacements')

    def origin(o):
        locator = o['kind'], o['url'], o.get('revision')
        return (*locator, o['subdirectory']) if 'subdirectory' in o else locator

    if records is not None:
        if 'source_records' in pop['metrics']:
            expected_records = set()
            for r in pop['source_records']:
                sources = r['declared_origins']
                if len(sources) > 1 or (not sources and ecosystem != 'npm'):
                    raise ValueError(f'{home.name}: unsupported number of sources per record')
                source = origin(sources[0]) if sources else None
                expected_records.add((r['input'], r['pointer'], ids[r['package']], source))
            compare('source records', records, expected_records)
            checked.add('source_records')
        origins = {(coord, o) for _, _, coord, o in records if o is not None}
        if 'declared_distribution_urls' in pop['metrics']:
            compare('distribution URLs', {(coord, o) for _, _, coord, o in records},
                    {(ids[p['id']], ('download_url', p['declared_distribution_url'], None))
                     for p in pop['packages']})
            checked.add('declared_distribution_urls')
    for field, observed in (('declared_origins', origins), ('recorded_origins', recorded_origins)):
        if observed is not None and field in pop['metrics']:
            compare(field.replace('_', ' '), observed,
                    {(ids[p['id']], origin(o)) for p in pop['packages'] for o in p[field]})
            checked.add(field)
    if record_edges is not None and 'record_dependencies' in pop['metrics']:
        compare('record dependencies', record_edges,
                {tuple((e[k]['input'], e[k]['pointer']) for k in ('from', 'to')) for e in pop['record_dependencies']})
        checked.add('record_dependencies')
    if memberships is not None and 'configuration_memberships' in pop['metrics']:
        compare('configuration_memberships', memberships,
                {(ids[m['package']], m['input'], config)
                 for m in pop['configuration_memberships'] for config in m['configurations']})
        checked.add('configuration_memberships')
    if forbidden is not None and 'forbidden_packages' in pop['metrics']:
        requested = {(p['name'], p['version']) for p in pop['forbidden_packages']}
        compare('forbidden_packages', forbidden & requested, requested)
        checked.add('forbidden_packages')
    return {'case': home.name, 'population': pop['id'], 'checked': sorted(checked),
            'outside_reader_scope': sorted(remaining - checked)}


def check_rattler_pypi_declarations(path, native_origins):
    lock = yaml.safe_load(path.read_text())
    format_key = path.name, lock.get('version')
    if format_key == ('conda-lock.yml', 1):
        records = (record for record in lock['package'] if record['manager'] in ('pip', 'pypi'))
        locator = 'url'
        dependency_fields = ('dependencies', 'requires_dist')
        empty_shapes = ({}, [])
    elif format_key == ('pixi.lock', 7):
        records = (record for record in lock['packages'] if 'pypi' in record)
        locator = 'pypi'
        dependency_fields = ('requires_dist',)
        empty_shapes = ([],)
    else:
        raise ValueError(f'{path}: unsupported format for PyPI dependency declarations')

    # Inspect the input as well as the native API, since lock conversion may
    # discard declarations. Match the audited records to the native population.
    audited_origins = set()
    for record in records:
        coordinate = canonicalize_name(record['name'], validate=True), record['version']
        for field in dependency_fields:
            if field in record and record[field] not in empty_shapes:
                raise ValueError(f'{path}: unsupported PyPI dependencies in {field} for {coordinate}')
        audited_origins.add((coordinate, ('download_url', record[locator], None)))
    if audited_origins != native_origins:
        raise ValueError(f'{path}: PyPI dependency records differ from the selected native population')


def rattler_graph(path, *, check_pypi_edges=False):
    from rattler import CondaLockedBinaryPackage, LockFile, MatchSpec, PypiLockedPackage

    origins, edges = {}, set()
    for _, environment in LockFile.from_path(path).environments():
        for platform in environment.platforms():
            binaries = []
            for item in environment.packages(platform):
                if isinstance(item, CondaLockedBinaryPackage):
                    binaries.append(item)
                    ecosystem = 'conda'
                elif isinstance(item, PypiLockedPackage):
                    ecosystem = 'pypi'
                    if check_pypi_edges and item.requires_dist:
                        raise ValueError(f'{path}: unsupported PyPI dependencies from {item.name}')
                else:
                    raise ValueError(f'unhandled package type {type(item)}')
                coord = str(item.name), str(item.version)
                origins.setdefault(ecosystem, set()).add((coord, ('download_url', str(item.location), None)))
            for source in binaries:
                for dependency in source.package_record.depends:
                    if dependency.startswith('__'):
                        continue  # Virtual system constraints are outside the package set.
                    candidates = [p for p in binaries if p.satisfies(MatchSpec(dependency))]
                    if len(candidates) != 1:
                        raise ValueError(f'unresolved or ambiguous dependency {dependency}')
                    target = candidates[0]
                    edges.add(((str(source.name), str(source.version)), (str(target.name), str(target.version))))
    if check_pypi_edges:
        check_rattler_pypi_declarations(path, origins.get('pypi', set()))
    return origins, edges


def verify_rattler():
    for name in ('conda-lock.yml', 'pixi.lock'):
        for path in sorted(CASES.glob('*/input/' + name)):
            home = path.parents[1]
            check_pypi_edges = home.name in {'conda-lock-managers-contract', 'pixi-v7-environment-contract'}
            origins, edges = rattler_graph(path, check_pypi_edges=check_pypi_edges)
            scoped_edges = {'conda': edges}
            if check_pypi_edges:
                scoped_edges['pypi'] = set()
            ecosystems = {p['ecosystem'] for p in read(home/'expected.json')['populations']}
            if set(origins) != ecosystems:
                raise ValueError(f'{home.name}: environments and expected ecosystems differ')
            for ecosystem, sources in sorted(origins.items()):
                yield check(home, ecosystem, {coord for coord, _ in sources}, direct=None,
                            edges=scoped_edges.get(ecosystem), origins=sources)
    yield from verify_conda_installed()


def verify_conda_installed():
    from rattler import MatchSpec, PackageRecord

    def coordinate(record):
        return record.name.source, str(record.version)

    for home in sorted(CASES.glob('conda-installed-*-contract')):
        paths = sorted((home/'input').rglob('conda-meta/*.json'))
        if len({path.parent for path in paths}) != 1:
            raise ValueError(f'{home.name}: expected package records from one Conda prefix')
        records, origins = [], set()
        for path in paths:
            # Read the package fields without supplying absent prefix-only fields.
            record = PackageRecord.from_index_json(path)
            records.append(record)
            url = read(path).get('url')
            if url:
                origins.add((coordinate(record), ('download_url', url, None)))
        edges = set()
        for record in records:
            for dependency in record.depends:
                if dependency.startswith('__'):
                    continue
                spec = MatchSpec(dependency)
                matches = [candidate for candidate in records if candidate.matches(spec)]
                if len(matches) != 1:
                    raise ValueError(f'{home.name}: unresolved or ambiguous installed dependency {dependency}')
                edges.add((coordinate(record), coordinate(matches[0])))
        yield check(home, 'conda', {coordinate(record) for record in records}, direct=None, edges=edges,
                    recorded_origins=origins, lifecycle='installed-metadata')


APK_NUMBER = r'(?:0|[1-9][0-9]*)'
APK_NUMERIC_VERSION = rf'{APK_NUMBER}(?:\.{APK_NUMBER})*(?:-r{APK_NUMBER})?'
APK_NAME = r'[A-Za-z0-9][A-Za-z0-9+._:-]*'


def apk_relationships(value):
    for item in value.split():
        match = re.fullmatch(rf'({APK_NAME})(?:(>=|=|~)({APK_NUMERIC_VERSION}))?', item)
        if not match or (match[2] == '~' and '-r' in match[3]):
            raise ValueError(f'unsupported apk relationship: {item}')
        yield match.groups()


def apk_version_key(version):
    release, _, revision = version.partition('-r')
    # The absence of a revision sorts before an explicit -r0.
    return tuple(map(int, release.split('.'))), int(revision) if revision else -1


def apk_satisfies(version, operator, required):
    if operator is None:
        return True
    if version is None:
        return False
    actual, bound = apk_version_key(version), apk_version_key(required)
    if operator == '~':
        components = bound[0]
        return actual[0][:len(components)] == components
    return actual >= bound if operator == '>=' else actual == bound


def apk_installed_records(path):
    records = {}
    for paragraph in path.read_text().strip().split('\n\n'):
        fields = {}
        for line in paragraph.splitlines():
            key, separator, value = line.partition(':')
            if not separator or len(key) != 1:
                raise ValueError(f'{path}: invalid apk record field {line!r}')
            if key in {'P', 'V', 'D', 'p'}:
                if key in fields:
                    raise ValueError(f'{path}: duplicate apk field {key}')
                fields[key] = value
        coordinate = fields.get('P', ''), fields.get('V', '')
        if not re.fullmatch(APK_NAME, coordinate[0]) or not re.fullmatch(APK_NUMERIC_VERSION, coordinate[1]):
            raise ValueError(f'{path}: expected a package name and numeric apk version')
        if coordinate in records:
            raise ValueError(f'{path}: duplicate installed record for {coordinate}')
        records[coordinate] = fields
    return records


def verify_apk_installed():
    for home in sorted(CASES.glob('apk-*-contract')):
        path = home/'input/lib/apk/db/installed'
        records = apk_installed_records(path)
        candidates, forbidden = {}, set()
        for coordinate, fields in records.items():
            name, version = coordinate
            candidates.setdefault(name, set()).add((version, coordinate))
            for capability, operator, provided in apk_relationships(fields.get('p', '')):
                if operator not in (None, '='):
                    raise ValueError(f'{path}: unsupported provided version for {capability}')
                candidates.setdefault(capability, set()).add((provided, coordinate))
                if provided is not None:
                    forbidden.add((capability, provided))

        edges = set()
        for coordinate, fields in records.items():
            for name, operator, required in apk_relationships(fields.get('D', '')):
                targets = {target for version, target in candidates.get(name, ())
                           if apk_satisfies(version, operator, required)}
                if len(targets) > 1:
                    raise ValueError(f'{path}: ambiguous installed target for {name}')
                edges.update((coordinate, target) for target in targets)
        coordinates = set(records)
        yield check(home, 'apk', coordinates, direct=None, edges=edges, forbidden=forbidden - coordinates)


def dpkg_relationships(value):
    if not value.strip():
        return
    for part in value.split(','):
        match = re.fullmatch(
            r'([a-z0-9][a-z0-9+.-]*)(?:\s*\((<<|<=|=|>=|>>)\s*([0-9][A-Za-z0-9.+:~-]*)\))?',
            part.strip(),
        )
        if not match:
            raise ValueError(f'unsupported Debian relationship: {part}')
        yield match.groups()


def dpkg_satisfies(version, operator, required):
    if operator is None:
        return True
    if version is None:
        return False
    try:
        command('dpkg', '--compare-versions', version, operator, required, LC_ALL='C')
    except subprocess.CalledProcessError as error:
        if error.returncode == 1:
            return False
        raise
    return True


def verify_dpkg_status():
    fields = r'-f=${Package}\t${Version}\t${Status}\t${Depends}\t${Pre-Depends}\t${Provides}\n'
    for home in sorted(CASES.glob('dpkg-*-contract')):
        database = home/'input/var/lib/dpkg'
        rows = command('dpkg-query', f'--admindir={database}', '--no-pager', '-W', fields, LC_ALL='C')
        installed, forbidden = {}, set()
        for row in rows.splitlines():
            name, version, status, depends, pre_depends, provides = row.split('\t')
            state = status.split()[-1]
            if state == 'installed':
                coordinate = name, version
                if coordinate in installed:
                    raise ValueError(f'{home.name}: duplicate installed record for {coordinate}')
                installed[coordinate] = depends, pre_depends, provides
            elif state == 'config-files':
                forbidden.add((name, version))

        candidates = {}
        for coordinate, (_, _, provides) in installed.items():
            name, version = coordinate
            candidates.setdefault(name, set()).add((version, coordinate))
            for capability, operator, provided in dpkg_relationships(provides):
                if operator not in {None, '='}:
                    raise ValueError(f'{home.name}: unsupported Provides relation for {capability}')
                candidates.setdefault(capability, set()).add((provided, coordinate))
                if provided is not None:
                    forbidden.add((capability, provided))

        edges = set()
        for coordinate, (depends, pre_depends, _) in installed.items():
            for value in (depends, pre_depends):
                for name, operator, required in dpkg_relationships(value):
                    targets = {target for version, target in candidates.get(name, ())
                               if dpkg_satisfies(version, operator, required)}
                    if len(targets) != 1:
                        raise ValueError(f'{home.name}: expected one installed target for {name}')
                    edges.add((coordinate, next(iter(targets))))
        coordinates = set(installed)
        yield check(home, 'deb', coordinates, direct=None, edges=edges, forbidden=forbidden - coordinates)


def verify_deb_archives():
    fields = {'package', 'version', 'architecture', 'maintainer', 'description', 'depends', 'pre-depends'}
    for path in sorted(CASES.glob('deb-*-contract/input/*.deb')):
        control = BytesHeaderParser().parsebytes(command('dpkg-deb', '--field', path, text=False, LC_ALL='C'))
        if control.defects or {field.lower() for field in control.keys()} - fields:
            raise ValueError(f'{path}: unsupported Debian control fields')
        name, = control.get_all('Package', [])
        version, = control.get_all('Version', [])
        coordinates = {(name, version)}
        payload = command('dpkg-deb', '--fsys-tarfile', path, text=False, LC_ALL='C')
        with tarfile.open(fileobj=BytesIO(payload), mode='r:') as archive:
            if any(not member.isdir() or member.name.rstrip('/') != '.' for member in archive):
                raise ValueError(f'{path}: expected an empty Debian archive payload')
        forbidden = {(name, version) for field in ('Depends', 'Pre-Depends')
                     for name, _, version in dpkg_relationships(control.get(field, '')) if version is not None}
        yield check(path.parents[1], 'deb', coordinates, direct=None, edges=set(), origins=set(),
                    forbidden=forbidden - coordinates)


def verify_rpm(rpm_python):
    patterns = (('artifact', 'input/*.rpm'), ('installed-metadata', 'input/var/lib/rpm/rpmdb.sqlite'))
    for lifecycle, suffix in patterns:
        for path in sorted(CASES.glob('rpm-*-contract/' + suffix)):
            home = CASES/path.relative_to(CASES).parts[0]
            graph = json.loads(command(rpm_python, '-I', ROOT/'tools/read_rpm.py', path))
            coordinates = {tuple(coord) for coord in graph['coordinates']}
            edges = {(tuple(source), tuple(target)) for source, target in graph['edges']}
            forbidden = None
            if lifecycle == 'artifact':
                # The fixture filename has a name and a version but omits the RPM release.
                hint = re.fullmatch(r'([A-Za-z0-9_.+-]+)-([0-9]+\.[0-9]+\.[0-9]+)\.[A-Za-z0-9_]+\.rpm',
                                    path.name)
                if not hint:
                    raise ValueError(f'{path}: unsupported RPM archive filename hint')
                forbidden = {hint.groups()} - coordinates
            yield check(home, 'rpm', coordinates, direct=None, edges=edges, origins=set(),
                        forbidden=forbidden, lifecycle=lifecycle)


def go_checksum_history(file):
    if not file.is_file():
        return set()
    history = set()
    for line in file.read_text().splitlines():
        if line.strip():
            module, version, _ = line.split()
            history.add((module, version.removesuffix('/go.mod')))
    return history


def check_go_vendor(input_root, requirements, **env):
    vendor = input_root/'vendor'
    manifest = vendor/'modules.txt'
    lines = manifest.read_text().splitlines()
    env = {**env, 'GOPROXY': 'off', 'GOWORK': 'off', 'GOTOOLCHAIN': 'local',
           'GOFLAGS': '', 'GOENV': 'off', 'GONOPROXY': 'none', 'GOSUMDB': 'off',
           'GOVCS': '*:off', 'GOOS': 'linux', 'GOARCH': 'amd64', 'CGO_ENABLED': '0'}
    # Module listing checks Go's own requirement and replacement consistency.
    command('go', '-C', input_root, 'list', '-mod=vendor', '-m', **env)

    module = None
    listed = {}
    for line in lines:
        if line.startswith('# '):
            module = tuple(line[2:].partition(' => ')[0].split())
        elif line and not line.startswith('## '):
            if module not in requirements or not (line == module[0] or line.startswith(module[0] + '/')):
                raise ValueError(f'{manifest}: package {line} does not belong to a required module header')
            if line in listed:
                raise ValueError(f'{manifest}: duplicate listed package {line}')
            listed[line] = module

    sources = {}
    for file in vendor.rglob('*.go'):
        if file.is_file():
            package = file.parent.relative_to(vendor).as_posix()
            sources.setdefault(package, set()).add(file.name)
    if listed.keys() != sources.keys():
        raise ValueError(f'{manifest}: listed packages and vendor source directories differ: '
                         f'listed-only {sorted(listed.keys() - sources.keys())}, '
                         f'files-only {sorted(sources.keys() - listed.keys())}')
    if set(listed.values()) != requirements:
        raise ValueError(f'{manifest}: each required module in this fixture must supply a listed package')

    output = command('go', '-C', input_root, 'list', '-mod=vendor',
                     '-json=ImportPath,Dir,GoFiles,Module,Imports', *sorted(listed), **env)
    decoder = json.JSONDecoder()
    seen, edges = set(), set()
    output = output.lstrip()
    while output:
        record, end = decoder.raw_decode(output)
        output = output[end:].lstrip()
        package, owner = record['ImportPath'], record.get('Module', {})
        coord = owner.get('Path'), owner.get('Version')
        if package in seen or listed.get(package) != coord:
            raise ValueError(f'{manifest}: unexpected package or module ownership for {package}')
        if (Path(record['Dir']).resolve() != vendor.resolve()/package
                or set(record.get('GoFiles', [])) != sources[package]):
            raise ValueError(f'{manifest}: Go source files differ for package {package}')
        seen.add(package)
        for target in record.get('Imports', []):
            if target not in listed:
                raise ValueError(f'{manifest}: unexpected import {target!r} from {package}')
            if listed[target] != coord:
                edges.add((coord, listed[target]))
    if seen != listed.keys():
        raise ValueError(f'{manifest}: Go did not report every listed package')
    return edges


def verify_go():
    # Check literal requirements. Vendor contracts also assert agreement with go.mod.
    env = dict(GOPROXY='off', GOWORK='off', GOTOOLCHAIN='local')
    for home in sorted(CASES.glob('go-*-contract')):
        if home.name.startswith('go-mvs-'):
            coordinates, edges, scopes, forbidden = read_go_mvs.go_mvs_graph(home / 'input')
            yield check(home, 'golang', coordinates, direct={coord for coord, _, _ in scopes},
                        edges=edges, scopes=scopes, forbidden=forbidden, lifecycle='resolved-declaration')
            continue
        coordinates, direct, replacements = set(), set(), set()
        excluded, history = set(), set()
        modules = sorted((home / 'input').rglob('go.mod'))
        work = home / 'input/go.work'
        if work.is_file():
            workspace = json.loads(command('go', 'work', 'edit', '-json', work, **env))
            members = [work.parent / use['DiskPath'] / 'go.mod' for use in workspace.get('Use') or []]
            if sorted(members) != modules:
                raise ValueError(f'{home.name}: workspace members differ from the input modules')
        for file in modules:
            doc = json.loads(command('go', 'mod', 'edit', '-json', file, **env))
            excluded.update((e['Path'], e['Version']) for e in doc.get('Exclude') or [])
            history.update(go_checksum_history(file.with_name('go.sum')))
            by_version = {(r['Old']['Path'], r['Old'].get('Version')): r['New']
                          for r in doc.get('Replace') or []}
            for req in doc.get('Require') or []:
                coord = req['Path'], req['Version']
                coordinates.add(coord)
                if not req.get('Indirect'):
                    direct.add(coord)
                # An exact replacement takes priority over a path-only fallback.
                new = by_version.get(coord) or by_version.get((coord[0], None))
                if new:
                    replacements.add((coord, new['Path'], new.get('Version')))
        edges = None
        if home.name.startswith('go-vendor-'):
            module, = modules
            edges = check_go_vendor(module.parent, coordinates, **env)
        forbidden = None
        # Both metadata sources are present in the contracts with literal exclusion evidence.
        if excluded and history:
            replacement_targets = {(target, version) for _, target, version in replacements if version is not None}
            forbidden = (excluded | history | replacement_targets) - coordinates
        yield check(home, 'golang', coordinates, direct=direct, edges=edges,
                    replacements=replacements, forbidden=forbidden)


def verify_bundler():
    paths = sorted(CASES.glob('bundler-*/input/Gemfile.lock'))
    record_files = {file for file in paths if 'source_records' in population(file.parents[1], 'gem')['metrics']}
    # LockfileParser uses the Gemfile location to interpret PATH entries.
    rows = {}
    for group, flags in [(set(paths) - record_files, []), (record_files, ['--records'])]:
        if group:
            rows.update(json.loads(command('ruby', ROOT / 'tools/read_bundler.rb', *flags, *sorted(group),
                                           BUNDLE_GEMFILE=str(ROOT / 'Gemfile'))))
    for file in paths:
        metadata = rows[str(file)]
        packages = metadata['packages']
        coords = {tuple(c) for c, _, _ in packages}
        origins = {(tuple(c), tuple(o)) for c, o, _ in packages if o}
        records = record_edges = None
        if file in record_files:
            path = file.relative_to(file.parents[1]).as_posix()
            records = {(path, pointer, tuple(c), tuple(o) if o else None) for c, o, pointer in packages}
            record_edges = {((path, a), (path, b)) for a, b in metadata['record_edges']}
        direct = {tuple(c) for c in metadata['direct']}
        edges = {(tuple(a), tuple(b)) for a, b in metadata['edges']}
        yield check(file.parents[1], 'gem', coords, direct=direct, edges=edges,
                    scopes={(c, 'bundler', 'declared') for c in direct},
                    records=records, record_edges=record_edges, origins=origins)


def rubygems_archive(graph):
    coordinates, containment, references, jars = set(), set(), set(), set()
    exact_runtime_dependencies = set()

    def visit(package):
        owner = tuple(package['coordinate'])
        if owner in coordinates:
            raise ValueError(f'Ambiguous RubyGems archive coordinate {owner}')
        coordinates.add(owner)
        exact_runtime_dependencies.update(map(tuple, package['exact_runtime_dependencies']))
        for name, scope, requirement in package['dependencies']:
            references.add((owner, 'metadata.gz', 'gem', name, 'declared', requirement, '', scope))

        jar_coordinates = {}
        for requirement in package['requirements']:
            if not requirement.startswith('jar '):
                continue
            parts = re.split(r'[:,]\s*', requirement.removeprefix('jar '))
            if len(parts) != 3 or not all(re.fullmatch(r'[\w.-]+', part) for part in parts):
                raise ValueError(f'Unsupported JRuby requirement {requirement!r}')
            group, artifact, version = parts
            name = f'{group}:{artifact}'
            path = f"lib/{group.replace('.', '/')}/{artifact}/{version}/{artifact}-{version}.jar"
            jar_coordinates[path] = name, version
            references.add((owner, 'metadata.gz', 'maven', name, 'declared', version, '', 'jar'))

        for path, encoded in package['jars']:
            payload = base64.b64decode(encoded, validate=True)
            with ZipFile(BytesIO(payload)) as archive:
                if archive.testzip() is not None:
                    raise ValueError(f'Invalid embedded JAR {path}')
            name, version = jar_coordinates.get(path, (PurePosixPath(path).name, None))
            jars.add((owner, f'data.tar.gz!/{path}', sha256(payload).hexdigest(), name, version))
        for member in package['nested']:
            target = visit(member)
            containment.add((owner, target))
        return owner

    root = visit(graph)
    return coordinates, {
        'archive_references': references,
        'containment_edges': containment,
        'embedded_jars': jars,
        'artifact_sha256': {(root, graph['sha256'])},
        'forbidden_packages': exact_runtime_dependencies - coordinates,
    }


def check_rubygems(home, graph):
    coordinates, observed = rubygems_archive(graph)
    # The artifact records supply dependencies as declarations. There is no
    # locked resolution or explicit acquisition source in these archives.
    row = check(home, 'gem', coordinates, direct=None, edges=set(), origins=set(),
                forbidden=observed.pop('forbidden_packages'))
    return check_archive_fields(home, 'gem', row, observed)


def check_archive_fields(home, ecosystem, row, observed):
    pop = population(home, ecosystem)
    ids = {p['id']: (p['name'], p['version']) for p in pop['packages']}
    expected = {
        'archive_references': {
            (ids[r['owner']], r['path'], r['ecosystem'], r['name'], r['kind'],
             r.get('requirement', ''), r.get('version', ''), r.get('scope', ''))
            for r in pop.get('archive_references', [])
        },
        'containment_edges': {(ids[e['from']], ids[e['to']]) for e in pop.get('containment_edges', [])},
        'embedded_jars': {(ids[j['owner']], j['path'], j['sha256'], j['name'], j['version'])
                          for j in pop.get('embedded_jars', [])},
        'artifact_sha256': {(ids[p['id']], p['artifact_sha256']) for p in pop['packages']
                            if 'artifact_sha256' in p},
    }
    for field in sorted(set(observed) & set(pop['metrics'])):
        actual, wanted = observed[field], expected[field]
        if actual != wanted:
            raise ValueError(f'{home.name} {field}: reader-only {actual - wanted}, answer-only {wanted - actual}')
        row['checked'].append(field)
        row['outside_reader_scope'].remove(field)
    row['checked'].sort()
    return row


def verify_rubygems():
    paths = sorted(CASES.glob('gem-archive-*-contract/input/*.gem'))
    graphs = json.loads(command('ruby', ROOT/'tools/read_rubygems.rb', *paths))
    for path in paths:
        yield check_rubygems(path.parents[1], graphs[str(path)])

    homes = sorted(home for pattern in ('gem-installed-*-contract', 'gemspec-*-contract')
                   for home in CASES.glob(pattern))
    for home in homes:
        paths = sorted((home/'input').rglob('*.gemspec'))
        graph = json.loads(command('ruby', ROOT/'tools/read_gemspec.rb', *paths))
        coords = {tuple(c) for c in graph['coordinates']}
        edges = {(tuple(a), tuple(b)) for a, b in graph['edges']}
        yield check(home, 'gem', coords, direct=None, edges=edges)


def maven_pom_fields(node, namespace):
    return tuple(node.findtext(namespace + field, '').strip() for field in ('groupId', 'artifactId', 'version'))


def zip_member_names(archive, source):
    names = archive.namelist()
    if len(set(names)) != len(names):
        raise ValueError(f'{source}: duplicate ZIP member name')
    return names


def maven_archive_metadata(archive, names, source, *, inventory_only=False):
    identities, poms = set(), {}
    identity_fields = ('groupId', 'artifactId', 'version')
    for name in names:
        match = re.fullmatch(r'META-INF/maven/([^/]+)/([^/]+)/pom\.(properties|xml)', name)
        if not match:
            if inventory_only and not name.endswith(('/', '.jar')):
                if name != 'META-INF/MANIFEST.MF' or archive.read(name).strip() != b'Manifest-Version: 1.0':
                    raise ValueError(f'{source}: unsupported inventory member {name}')
            continue
        raw = archive.read(name)
        if match[3] == 'properties':
            lines = [line.strip() for line in raw.decode('utf-8').splitlines()]
            pairs = [line.split('=', 1) for line in lines if line and not line.startswith(('#', '!'))]
            props = {key.strip(): value.strip() for key, value in pairs}
            if len(props) != len(pairs):
                raise ValueError(f'{source}: duplicate Maven properties in {name}')
            if inventory_only and props.keys() - set(identity_fields):
                raise ValueError(f'{source}: unsupported inventory properties in {name}')
            fields = tuple(props.get(key, '') for key in identity_fields)
        else:
            pom = ET.fromstring(raw)
            namespace = pom.tag.removesuffix('project')
            if pom.tag != namespace + 'project' or namespace not in ('', '{http://maven.apache.org/POM/4.0.0}'):
                raise ValueError(f'{source}: unsupported Maven descriptor {name}')
            if inventory_only:
                tags = {namespace + field for field in (*identity_fields, 'project', 'modelVersion',
                                                        'dependencies', 'dependency', 'scope')}
                if any(node.tag not in tags for node in pom.iter()):
                    raise ValueError(f'{source}: unsupported inventory POM fields in {name}')
            fields = maven_pom_fields(pom, namespace)
            poms[name] = pom, namespace
        group, artifact, version = fields
        if fields[:2] != (match[1], match[2]) or not version or any('${' in field for field in fields):
            raise ValueError(f'{source}: nonliteral or inconsistent Maven coordinates in {name}')
        identities.add((f'{group}:{artifact}', version))
    if len(identities) > 1:
        raise ValueError(f'{source}: conflicting Maven archive descriptors')
    return next(iter(identities), None), poms


def jvm_archive(path, *, inventory_only=False):
    coordinates, containment, references = set(), set(), set()

    def visit(archive, source):
        names = zip_member_names(archive, source)
        owner, poms = maven_archive_metadata(archive, names, source, inventory_only=inventory_only)
        if owner is None:
            raise ValueError(f'{source}: missing Maven archive descriptor')
        if owner in coordinates:
            raise ValueError(f'{source}: ambiguous Maven archive coordinate {owner}')
        coordinates.add(owner)

        for member, (pom, namespace) in poms.items():
            for dep in pom.findall(f'{namespace}dependencies/{namespace}dependency'):
                group, artifact, requirement = maven_pom_fields(dep, namespace)
                scope = dep.findtext(namespace + 'scope', '').strip()
                if not group or not artifact or any('${' in v for v in (group, artifact, requirement, scope)):
                    raise ValueError(f'{source}: nonliteral Maven dependency in {member}')
                references.add((owner, member, 'maven', f'{group}:{artifact}', 'declared', requirement, '', scope))

        for name in names:
            if name.endswith('.jar'):
                with ZipFile(BytesIO(archive.read(name))) as child:
                    target = visit(child, f'{source}!/{name}')
                containment.add((owner, target))
        return owner

    with ZipFile(path) as archive:
        visit(archive, str(path))
    return coordinates, {'archive_references': references, 'containment_edges': containment}


def verify_jvm_archives():
    for kind in ('jar', 'war'):
        for home in sorted(CASES.glob(f'{kind}-*-containment-contract')):
            path, = (home / 'input').glob(f'*.{kind}')
            coordinates, observed = jvm_archive(path)
            row = check(home, 'maven', coordinates, direct=None)
            yield check_archive_fields(home, 'maven', row, observed)
        for home in sorted(CASES.glob(f'{kind}-*-inventory-contract')):
            path, = (home / 'input').glob(f'*.{kind}')
            coordinates, observed = jvm_archive(path, inventory_only=True)
            # These POM versions identify candidates for exclusion from the physical inventory.
            mentioned = {(name, version) for _, _, _, name, _, version, _, _ in observed['archive_references']
                         if re.fullmatch(r'[0-9]+(?:\.[0-9]+)*', version)}
            yield check(home, 'maven', coordinates, direct=None, origins=set(), forbidden=mentioned - coordinates,
                        lifecycle='artifact')


def nuget_archive_metadata(archive, names, source):
    descriptors = [name for name in names if '/' not in name and name.lower().endswith('.nuspec')]
    if len(descriptors) != 1:
        raise ValueError(f'{source}: expected one root nuspec')
    descriptor, = descriptors
    manifest = ET.fromstring(archive.read(descriptor))
    namespace, separator, local_name = manifest.tag.rpartition('}')
    if local_name != 'package':
        raise ValueError(f'{source}: expected a NuGet package descriptor')
    namespace += separator
    metadata, = manifest.findall(namespace + 'metadata')
    name = metadata.findtext(namespace + 'id', '').strip()
    version = metadata.findtext(namespace + 'version', '').strip()
    if not name or not version:
        raise ValueError(f'{source}: missing NuGet package identity')
    owner = name.lower(), version

    references = set()
    for dependencies in metadata.findall(namespace + 'dependencies'):
        flat = dependencies.findall(namespace + 'dependency')
        groups = dependencies.findall(namespace + 'group')
        if flat and groups:
            raise ValueError(f'{source}: mixed flat and grouped NuGet dependencies')
        declarations = [('', flat)]
        declarations.extend((group.get('targetFramework', ''), group.findall(namespace + 'dependency'))
                            for group in groups)
        for scope, members in declarations:
            for dep in members:
                name = dep.get('id', '').strip()
                if not name:
                    raise ValueError(f'{source}: missing NuGet dependency name')
                references.add((owner, descriptor, 'nuget', name, 'declared', dep.get('version', ''), '', scope))

    return owner, references


def nuget_archive(path):
    coordinates, containment, references, jars = set(), set(), set(), set()

    def visit(archive, prefix):
        source = f'{path}!/{prefix}' if prefix else str(path)
        names = zip_member_names(archive, source)
        owner, declared = nuget_archive_metadata(archive, names, source)
        if owner in coordinates:
            raise ValueError(f'{source}: ambiguous NuGet package coordinate {owner}')
        coordinates.add(owner)
        references.update(declared)

        for name in names:
            member = prefix + name
            if name.lower().endswith('.nupkg'):
                with ZipFile(BytesIO(archive.read(name))) as child:
                    containment.add((owner, visit(child, member + '!/')))
            elif name.lower().endswith('.jar'):
                payload = archive.read(name)
                with ZipFile(BytesIO(payload)) as child:
                    jar_source = f'{path}!/{member}'
                    identity, _ = maven_archive_metadata(child, zip_member_names(child, jar_source), jar_source)
                    if child.testzip() is not None:
                        raise ValueError(f'{jar_source}: invalid ZIP member')
                identity = identity or (PurePosixPath(name).name, None)
                jars.add((owner, member, sha256(payload).hexdigest(), *identity))
        return owner

    with ZipFile(path) as archive:
        visit(archive, '')
    return coordinates, {'archive_references': references, 'containment_edges': containment, 'embedded_jars': jars}


def verify_nuget_archives():
    homes = {home for pattern in ('nuget-archive-*-contract', 'nuget-artifact-identity-contract')
             for home in CASES.glob(pattern)}
    exact_version = re.compile(rf'\[({read_nuget_packages_config.VERSION})\]')
    for home in sorted(homes):
        path, = (home / 'input').glob('*.nupkg')
        coordinates, observed = nuget_archive(path)
        # The nuspec describes requirements. Physical children come from the ZIP payload.
        # A repository in nuspec metadata describes the development repository.
        forbidden = {(name.lower(), pin[1]) for _, _, _, name, _, requirement, _, _ in observed['archive_references']
                     if (pin := exact_version.fullmatch(requirement.strip()))}
        row = check(home, 'nuget', coordinates, direct=None, edges=set(), origins=set(),
                    forbidden=forbidden - coordinates)
        yield check_archive_fields(home, 'nuget', row, observed)


def verify_nuget_cache():
    for inputs in CASES.glob('nuget-cache-*-contract/input'):
        coordinates, origins = read_nuget_cache.nuget_cache_graph(inputs)
        yield check(inputs.parent, 'nuget', coordinates, direct=None, recorded_origins=origins,
                    lifecycle='installed-metadata')


def npm_archive(path):
    raw = path.read_bytes()
    modules = re.compile(r'(?:/node_modules/(?:@[^/@]+/)?[^/@]+)+')
    root = 'package'
    with tarfile.open(fileobj=BytesIO(raw), mode='r:gz') as archive:
        members = [member for member in archive if member.isfile()]
        if len({member.name for member in members}) != len(members):
            raise ValueError(f'{path}: duplicate tar member name')
        documents = {}
        for member in members:
            directory, _, filename = member.name.rpartition('/')
            if filename not in {'package.json', 'npm-shrinkwrap.json'} or not (
                directory == root or directory.startswith(root + '/') and modules.fullmatch(directory[len(root):])
            ):
                continue
            member_path = PurePosixPath(member.name)
            if str(member_path) != member.name or '..' in member_path.parts or '\\' in member.name:
                raise ValueError(f'{path}: invalid tar member name {member.name}')
            with archive.extractfile(member) as file:
                documents[directory, filename] = json.load(file)

    coordinates = {}
    for (directory, filename), doc in documents.items():
        if filename == 'package.json':
            coordinate = doc['name'], doc['version']
            if not all(isinstance(v, str) and v for v in coordinate):
                raise ValueError(f'{path}: incomplete npm manifest identity in {directory}')
            coordinates[directory] = coordinate
    if root not in coordinates or len(set(coordinates.values())) != len(coordinates):
        raise ValueError(f'{path}: missing root or ambiguous npm archive identity')

    containment, references, exact_runtime_pins = set(), set(), set()
    for directory, owner in coordinates.items():
        if directory != root:
            parent = directory.rsplit('/node_modules/', 1)[0]
            if parent not in coordinates:
                raise ValueError(f'{path}: missing packaged parent for {directory}')
            containment.add((coordinates[parent], owner))

        manifest = documents[directory, 'package.json']
        for scope in ('dependencies', 'optionalDependencies', 'peerDependencies', 'devDependencies'):
            for name, requirement in manifest.get(scope, {}).items():
                references.add((owner, f'{directory}/package.json', 'npm', name, 'declared', requirement, '', scope))
                if scope == 'dependencies' and name not in manifest.get('optionalDependencies', {}) and re.fullmatch(
                    r'(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}', requirement
                ):
                    exact_runtime_pins.add((name, requirement))

        shrinkwrap = documents.get((directory, 'npm-shrinkwrap.json'))
        if shrinkwrap is None:
            continue
        if shrinkwrap.get('lockfileVersion') != 3:
            raise ValueError(f'{path}: expected a v3 npm shrinkwrap')
        for location, entry in shrinkwrap['packages'].items():
            if location == '':
                continue
            location_path = PurePosixPath(location)
            if (not modules.fullmatch('/' + location) or str(location_path) != location
                    or '..' in location_path.parts or '\\' in location or entry.get('link')):
                raise ValueError(f'{path}: unsupported npm shrinkwrap entry {location}')
            name = entry.get('name', ('/' + location).rsplit('/node_modules/', 1)[-1])
            version = entry.get('version')
            if not all(isinstance(v, str) and v for v in (name, version)):
                raise ValueError(f'{path}: missing locked name or version for {location}')
            references.add((owner, f'{directory}/npm-shrinkwrap.json', 'npm', name, 'locked', '', version, location))

    inventory = set(coordinates.values())
    return inventory, {
        'archive_references': references,
        'containment_edges': containment,
        'artifact_sha256': {(coordinates[root], sha256(raw).hexdigest())},
        'forbidden_packages': exact_runtime_pins - inventory,
    }


def verify_npm_archives():
    for home in sorted(CASES.glob('npm-archive-*-contract')):
        path, = (home / 'input').glob('*.tgz')
        coordinates, observed = npm_archive(path)
        row = check(home, 'npm', coordinates, direct=None, edges=set(), origins=set(),
                    forbidden=observed.pop('forbidden_packages'))
        yield check_archive_fields(home, 'npm', row, observed)


def python_metadata(data, source):
    metadata = BytesHeaderParser().parsebytes(data)
    name, = metadata.get_all('Name', [])
    version, = metadata.get_all('Version', [])
    owner = canonicalize_name(name.strip(), validate=True), version.strip()
    if not owner[1]:
        raise ValueError(f'{source}: missing distribution version')
    return owner, metadata


def python_archive_metadata(read_member, member):
    owner, metadata = python_metadata(read_member(member), member)
    references, candidates, origins = set(), set(), set()
    for header in metadata.get_all('Requires-Dist', []):
        declaration = str(header).strip()
        requirement = Requirement(declaration)
        suffix = declaration[len(requirement.name):].strip()
        references.add((owner, str(member), 'pypi', requirement.name, 'declared', suffix, '', ''))
        specifiers = list(requirement.specifier)
        if len(specifiers) == 1:
            pin, = specifiers
            if pin.operator in {'==', '>='} and '*' not in pin.version:
                # A declared bound identifies an exclusion candidate, without resolving the requirement.
                candidates.add((canonicalize_name(requirement.name), pin.version))
    for header in metadata.get_all('Download-URL', []):
        origin = read_requirements.direct_origin(str(header).strip())
        if origin[0] != 'download_url':
            raise ValueError(f'{member}: expected a distribution download URL')
        origins.add((owner, origin))
    return owner, {'archive_references': references, 'declared_origins': origins,
                   'forbidden_packages': candidates}


def record_python_payloads(read_member, files, record):
    with StringIO(read_member(record).decode('utf-8'), newline='') as content:
        payloads = set()
        for filename, _, _ in csv.reader(content, strict=True):
            relative = PurePosixPath(filename)
            if (relative.is_absolute() or '..' in relative.parts or str(relative) != filename or '\\' in filename):
                continue
            if relative.suffix != '.py' or any(part.lower().endswith(('.dist-info', '.egg-info'))
                                               or part == 'EGG-INFO' for part in relative.parts):
                continue
            member = record.parent.parent / relative
            if member in files:
                read_member(member)
                payloads.add(member)
    return payloads


def python_archive_inventory(read_member, files, root, source):
    if root not in files:
        raise ValueError(f'{source}: missing root distribution metadata')
    outer, observed = python_archive_metadata(read_member, root)
    coordinates, containment, claimed = {outer}, set(), set()
    for metadata in sorted(files):
        if len(metadata.parts) < 3 or metadata.name != 'METADATA' or not metadata.parent.name.endswith('.dist-info'):
            continue
        record = metadata.with_name('RECORD')
        if record not in files:
            continue
        payloads = record_python_payloads(read_member, files, record)
        if not payloads:
            continue
        owner, declared = python_archive_metadata(read_member, metadata)
        if owner in coordinates or payloads & claimed:
            raise ValueError(f'{source}: ambiguous vendored distribution at {metadata}')
        claimed.update(payloads)
        coordinates.add(owner)
        containment.add((outer, owner))
        for field, rows in declared.items():
            observed[field].update(rows)
    observed['containment_edges'] = containment
    observed['forbidden_packages'].difference_update(coordinates)
    return outer, coordinates, observed


def python_zip_archive(path, *, digest=False):
    raw = path.read_bytes() if digest else None
    with ZipFile(BytesIO(raw) if raw is not None else path) as archive:
        zip_member_names(archive, path)
        files = set()
        for entry in archive.infolist():
            if entry.is_dir() or (entry.create_system == 3 and S_IFMT(entry.external_attr >> 16) not in (0, S_IFREG)):
                continue
            member = PurePosixPath(entry.filename)
            if member.is_absolute() or '..' in member.parts or str(member) != entry.filename or '\\' in entry.filename:
                raise ValueError(f'{path}: invalid ZIP member path {entry.filename}')
            files.add(member)
        if path.suffix == '.whl':
            root, = (file for file in files if len(file.parts) == 2 and file.parent.name.endswith('.dist-info')
                     and file.name == 'METADATA' and file.with_name('WHEEL') in files)
        else:
            root = PurePosixPath('EGG-INFO/PKG-INFO')
        outer, coordinates, observed = python_archive_inventory(
            lambda member: archive.read(str(member)), files, root, path)
    if raw is not None:
        observed['artifact_sha256'] = {(outer, sha256(raw).hexdigest())}
    return coordinates, observed


def check_python_archive(home, coordinates, observed):
    row = check(home, 'pypi', coordinates, direct=None, edges=set(),
                origins=observed.pop('declared_origins'), forbidden=observed.pop('forbidden_packages'))
    return check_archive_fields(home, 'pypi', row, observed)


def verify_python_zip_archives():
    for extension, single_dist in (('whl', 'wheel-artifact-identity-contract'),
                                   ('egg', 'python-egg-metadata-contract')):
        for path in sorted(CASES.glob(f'*/input/*.{extension}')):
            home = path.parents[1]
            metrics = population(home, 'pypi')['metrics']
            if 'containment_edges' not in metrics and home.name != single_dist:
                continue
            coordinates, observed = python_zip_archive(path, digest='artifact_sha256' in metrics)
            yield check_python_archive(home, coordinates, observed)


def sdist_cargo_references(read_member, files, directory, owner):
    manifest, lock = directory / 'Cargo.toml', directory / 'Cargo.lock'
    references = set()
    if manifest in files:
        doc = tomllib.loads(read_member(manifest).decode('utf-8'))
        for scope in ('dependencies', 'build-dependencies', 'dev-dependencies'):
            for alias, dep in doc.get(scope, {}).items():
                if isinstance(dep, str):
                    name, requirement = alias, dep
                else:
                    name, requirement = dep.get('package', alias), dep.get('version', '')
                references.add((owner, str(manifest), 'cargo', name, 'declared', requirement, '', scope))
    if lock in files:
        doc = tomllib.loads(read_member(lock).decode('utf-8'))
        for record in doc['package']:
            references.add((owner, str(lock), 'cargo', record['name'], 'locked', '', record['version'], ''))
    return references


def python_sdist_archive(path, *, digest=False):
    raw = path.read_bytes() if digest else None
    with tarfile.open(path, 'r:*', fileobj=BytesIO(raw) if raw is not None else None) as archive:
        members = {}
        for entry in archive:
            if not entry.isfile():
                continue
            member = PurePosixPath(entry.name)
            if member.is_absolute() or '..' in member.parts or str(member) != entry.name or '\\' in entry.name:
                raise ValueError(f'{path}: invalid tar member path {entry.name}')
            if member in members:
                raise ValueError(f'{path}: duplicate tar member {entry.name}')
            members[member] = entry
        root, = (member for member in members if len(member.parts) == 2 and member.name == 'PKG-INFO')
        if any(not member.is_relative_to(root.parent) for member in members):
            raise ValueError(f'{path}: file outside the sdist root')

        def read_member(member):
            with archive.extractfile(members[member]) as file:
                return file.read()

        outer, coordinates, observed = python_archive_inventory(read_member, members, root, path)
        observed['archive_references'].update(sdist_cargo_references(read_member, members, root.parent, outer))
    if raw is not None:
        observed['artifact_sha256'] = {(outer, sha256(raw).hexdigest())}
    return coordinates, observed


def verify_python_sdist_archives():
    patterns = ('sdist-*-containment-contract', 'python-sdist-legacy-contract',
                'python-sdist-compression-contract', 'python-sdist-metadata-contract')
    for pattern in patterns:
        for home in sorted(CASES.glob(pattern)):
            path, = (path for path in (home / 'input').iterdir() if path.name.endswith(('.tar.gz', '.tar.bz2')))
            metrics = population(home, 'pypi')['metrics']
            coordinates, observed = python_sdist_archive(path, digest='artifact_sha256' in metrics)
            yield check_python_archive(home, coordinates, observed)


def composer_graph(document, input_path='input/composer.lock'):
    packages, records = {}, set()
    for pointer, row in document['records'].items():
        name = row['name']
        if name in packages:
            raise ValueError(f'ambiguous Composer package {name}')
        coord = name, re.sub(r'^v(?=[0-9])', '', row['version'])
        packages[name] = coord
        origin = tuple(row['origin']) if row['origin'] else None
        records.add((input_path, pointer, coord, origin))
    edges = {(packages[row['name']], packages[child])
             for row in document['records'].values() for child in row['requires']}
    scopes = {(packages[name], scope) for scope, names in document['roots'].items() for name in names}
    return set(packages.values()), edges, scopes, records


def verify_composer(phar):
    # The separate runtime-composer fixture asserts only PHP version declarations.
    paths = sorted(CASES.glob('composer-*/input/composer.lock'))
    installed = {}
    for home in sorted(CASES.glob('composer-installed-*-contract')):
        path, = (home/'input').rglob('vendor/composer/installed.json')
        installed[home] = path
    parsed = json.loads(command('php', ROOT/'tools/read_composer.php', phar, *paths, *installed.values()))
    for path in paths:
        lock = parsed[str(path)]
        coords, edges, scopes, records = composer_graph(lock)
        exclusions = lock['exclusions']
        yield check(path.parents[1], 'composer', coords, direct={coord for coord, _ in scopes},
                    edges=edges, scopes={(c, 'composer', s) for c, s in scopes}, records=records,
                    forbidden={tuple(coord) for coord in exclusions} if exclusions is not None else None)
    for home, path in installed.items():
        coords, edges, _, records = composer_graph(parsed[str(path)], path.relative_to(home).as_posix())
        recorded = {(coord, origin) for _, _, coord, origin in records if origin is not None}
        yield check(home, 'composer', coords, direct=None, edges=edges, recorded_origins=recorded)


def poetry_origin(package):
    kind, url = package.source_type, package.source_url
    if package.source_subdirectory is not None:
        raise ValueError(f'Unsupported Poetry source subdirectory for {package.name}')
    if kind is None and url is None:
        return None
    if kind == 'legacy' and url:
        return 'declared_registry', url, None
    if kind == 'url' and url:
        return 'download_url', url, None
    if kind == 'git' and url and package.source_resolved_reference:
        return 'vcs', url, package.source_resolved_reference
    raise ValueError(f'Unsupported or incomplete Poetry source for {package.name}')


def poetry_graph(path):
    from poetry.core.factory import Factory
    from poetry.packages.locker import Locker

    project = Factory().create_poetry(cwd=path.parent) if (path.parent/'pyproject.toml').is_file() else None
    locker = Locker(path, project.pyproject.data if project else {})
    packages = locker.locked_repository().packages

    def coordinate(package):
        return package.name, str(package.version)

    def target(dep, *, direct=True):
        matches = [p for p in packages if p.satisfies(dep)]
        # A transitive range can deliberately exclude the only locked candidate.
        if not matches and not direct:
            return None
        if len(matches) != 1:
            raise ValueError(f'{path}: expected one locked target for {dep}, got {len(matches)}')
        return coordinate(matches[0])

    # Locker adds one package per [[package]] in file order. Keep each
    # position and its own resolved source before combining equal releases.
    records, edges = set(), set()
    for index, package in enumerate(packages):
        coord = coordinate(package)
        records.add(('input/poetry.lock', f'/package/{index}', coord, poetry_origin(package)))
        for dep in package.requires:
            dest = target(dep, direct=False)
            if dest is not None:
                edges.add((coord, dest))

    # Locked groups also contain transitive packages. Only the manifest
    # establishes which packages are direct dependencies in each group.
    scopes = None
    if project:
        root = project.package
        scopes = {(target(dep), 'extra', name) for name, deps in root.extras.items() for dep in deps}
        for name in root.dependency_group_names(include_optional=True):
            for dep in root.dependency_group(name).dependencies:
                if name != 'main':
                    scopes.add((target(dep), 'group', name))
                elif not dep.is_optional():
                    scopes.add((target(dep), 'base', ''))
    return {coordinate(p) for p in packages}, edges, scopes, records


def verify_poetry():
    for path in sorted(CASES.glob('poetry-*-contract/input/poetry.lock')):
        coords, edges, scopes, records = poetry_graph(path)
        direct = {c for c, _, _ in scopes} if scopes is not None else None
        yield check(path.parents[1], 'pypi', coords, direct=direct, scopes=scopes, edges=edges, records=records)


def uv_source(source):
    """Return the lock source key and the origin reported by uv."""
    match source:
        case {'registry': {'url': str(url)} as registry} if len(source) == len(registry) == 1:
            return ('registry', url), ('declared_registry', url, None)
        case {'url': str(url), 'subdirectory': None} if len(source) == 2:
            return ('url', url), ('download_url', url, None)
        case {'git': str(git)} if len(source) == 1:
            url, _, revision = git.partition('#')
            if url and '?' not in url and re.fullmatch(r'[0-9a-f]{40}', revision):
                return ('git', git), ('vcs', url, revision)
    raise ValueError(f'Unsupported uv source: {source}')


def uv_root_scope(node, project):
    kind = node['kind']
    if kind == 'script' and project is None:
        return 'base', ''
    if 'virtual' not in node.get('source', {}) or (node['name'], node['version']) != project:
        raise ValueError(f"Unexpected uv root: {node}")
    if kind == 'package':
        return 'base', ''
    if isinstance(kind, dict) and len(kind) == 1 and kind.keys() <= {'extra', 'group'}:
        return next(iter(kind.items()))
    raise ValueError(f'Unexpected uv scope: {kind}')


def uv_graph(path, tree):
    # uv orders the graph independently of the TOML array. Match by full
    # source as well as coordinate, including for two indexes of one release.
    positions = {}
    project = None
    for index, row in enumerate(tomllib.loads(path.read_text())['package']):
        coord = row['name'], row['version']
        if row['source'] == {'virtual': '.'} and project is None:
            project = coord
            continue
        if len(row['source']) != 1:
            raise ValueError(f'{path}: expected one source for {coord}')
        source, = row['source'].items()
        if (coord, source) in positions:
            raise ValueError(f'{path}: ambiguous uv record for {coord}')
        positions[coord, source] = f'/package/{index}'

    nodes = tree['resolution']
    roots = {root['id'] for root in tree['roots']}
    coords, records = {}, set()
    for key, node in nodes.items():
        if key in roots or (node['kind'] == 'workspace' and not node['dependencies']):
            continue
        if node['kind'] != 'package':
            raise ValueError(f'{path}: unexpected uv node {key}')
        coord = node['name'], node['version']
        source, origin = uv_source(node['source'])
        pointer = positions.pop((coord, source), None)
        if pointer is None:
            raise ValueError(f'{path}: missing uv record for {key}')
        coords[key] = coord
        records.add((f'input/{path.name}', pointer, coord, origin))
    if positions:
        raise ValueError(f'{path}: unmatched uv records {positions}')

    edges = {(coord, coords[dep['id']]) for key, coord in coords.items() for dep in nodes[key]['dependencies']}
    scopes = set()
    for key in roots:
        node = nodes[key]
        scope, label = uv_root_scope(node, project)
        for dep in node['dependencies']:
            target = dep['id']
            # An extra also links back to its owning virtual project.
            if scope == 'extra' and target in roots and nodes[target]['kind'] == 'package':
                continue
            scopes.add((coords[target], scope, label))
    return set(coords.values()), edges, scopes, records


def verify_uv():
    uv = Path(sys.executable).parent / 'uv'

    def verify(path, *args):
        tree = json.loads(command(uv, 'tree', '--no-config', '--offline', '--frozen', '--universal',
                                  '--no-python-downloads', '--format', 'json',
                                  '--preview-features', 'json-output', *args))
        coords, edges, scopes, records = uv_graph(path, tree)
        return check(path.parents[1], 'pypi', coords, direct={c for c, _, _ in scopes},
                     edges=edges, scopes=scopes, records=records)

    # Supply empty script metadata so the frozen reader uses only the copied lock.
    path = CASES / 'uv-script-manifest-contract/input/daily.py.lock'
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / 'daily.py'
        script.write_text('# /// script\n# dependencies = []\n# ///\n')
        script.with_suffix('.py.lock').write_bytes(path.read_bytes())
        yield verify(path, '--script', script)

    for manifest in sorted(CASES.glob('uv-*-contract/input/pyproject.toml')):
        yield verify(manifest.parent/'uv.lock', '--all-groups', '--project', manifest.parent)


def verify_python_origins():
    for home in sorted(CASES.glob('python-declared-installed-origin-*-contract')):
        inputs = home/'input'
        # This standalone lock records registry declarations without a project manifest.
        lock = tomllib.loads((inputs/'uv.lock').read_text())
        declared = set()
        for row in lock['package']:
            source = row['source']
            if source.keys() != {'registry'} or not isinstance(source['registry'], str) or not source['registry']:
                raise ValueError(f'{home.name}: expected a literal uv registry source')
            coordinate = canonicalize_name(row['name'], validate=True), row['version']
            declared.add((coordinate, ('declared_registry', source['registry'], None)))
        yield check(home, 'pypi', {coord for coord, _ in declared}, direct=None, origins=declared,
                    lifecycle='resolved-declaration')

        coordinates, recorded = set(), set()
        for path in sorted(inputs.rglob('site-packages/*.dist-info/METADATA')):
            coordinate, _ = python_metadata(path.read_bytes(), path)
            coordinates.add(coordinate)
            direct_url = path.with_name('direct_url.json')
            if direct_url.is_file():
                document = read(direct_url)
                url = document['url']
                if (not isinstance(document.get('archive_info'), dict)
                        or {'dir_info', 'vcs_info', 'subdirectory'} & document.keys()
                        or not isinstance(url, str) or not url.startswith(('https://', 'http://'))):
                    raise ValueError(f'{direct_url}: expected a recorded HTTP(S) archive URL')
                recorded.add((coordinate, ('download_url', url, None)))
        yield check(home, 'pypi', coordinates, direct=None, recorded_origins=recorded, lifecycle='installed-metadata')


def verify_python_readme_noise():
    for inputs in CASES.glob('readme-package-noise-contract/input'):
        entries = list(inputs.iterdir())
        if ({path.name for path in entries} != {'README.md', 'package.json', 'package-lock.json'}
                or any(path.is_symlink() or not path.is_file() for path in entries)):
            raise ValueError(f'{inputs}: expected README and npm-only machine-readable input')
        manifest = read(inputs/'package.json')
        if not isinstance(manifest, dict) or not all(
                isinstance(manifest.get(field), str) and manifest[field] for field in ('name', 'version')):
            raise ValueError(f'{inputs}: expected a named npm project manifest')
        read_lock_exclusions.npm_lock_inventory(inputs/'package-lock.json')
        yield check(inputs.parent, 'pypi', set(), direct=None, lifecycle='resolved-declaration')


def verify_python_installed():
    for home in sorted(CASES.glob('python-installed-*-contract')):
        inputs = home/'input'
        paths = sorted(inputs.rglob('site-packages/*.dist-info/METADATA'))
        if len({path.parents[1] for path in paths}) != 1:
            raise ValueError(f'{home.name}: expected METADATA from one site-packages directory')
        records = {}
        for path in paths:
            coordinate, metadata = python_metadata(path.read_bytes(), path)
            if coordinate in records:
                raise ValueError(f'{path}: duplicate installed Python coordinate {coordinate}')
            records[coordinate] = metadata

        def match_requirement(text):
            requirement = Requirement(text.strip())
            if requirement.marker or requirement.extras or requirement.url:
                raise ValueError(f'{home.name}: unsupported installed requirement {text}')
            name = canonicalize_name(requirement.name, validate=True)
            matches = {coord for coord in records if coord[0] == name
                       and requirement.specifier.contains(coord[1], prereleases=True)}
            return name, requirement.specifier, matches

        edges, absences = set(), {}
        for owner, metadata in records.items():
            for header in metadata.get_all('Requires-Dist', []):
                name, version_range, matches = match_requirement(str(header))
                if len(matches) > 1:
                    raise ValueError(f'{home.name}: ambiguous installed target for {header}')
                if matches:
                    target, = matches
                    edges.add((owner, target))
                else:
                    absences.setdefault(name, []).append(version_range)

        readme = inputs/'README.txt'
        if readme.is_file():
            for line in readme.read_text().splitlines():
                if not line.startswith('Example text: '):
                    continue
                name, version_range, matches = match_requirement(line.removeprefix('Example text: '))
                clauses = list(version_range)
                if len(clauses) != 1 or clauses[0].operator != '==' or '*' in clauses[0].version:
                    raise ValueError(f'{readme}: expected a literal exact-version example')
                if not matches:
                    absences.setdefault(name, []).append(version_range)

        # An unmatched range can establish absence for a matching candidate supplied by the contract.
        expected = population(home, 'pypi', lifecycle='installed-metadata')
        forbidden = {(item['name'], item['version']) for item in expected.get('forbidden_packages', [])
                     if any(spec.contains(item['version'], prereleases=True)
                            for spec in absences.get(item['name'], ()))}
        yield check(home, 'pypi', set(records), direct=None, edges=edges, forbidden=forbidden,
                    lifecycle='installed-metadata')


    for home in CASES.glob('python-legacy-egg-info-contract'):
        path, = (home/'input').rglob('site-packages/*.egg-info')
        coordinate, _ = python_metadata(path.read_bytes(), path)
        yield check(home, 'pypi', {coordinate}, direct=None, lifecycle='installed-metadata')


def npm_origin(entry, node):
    # Arborist can infer a source. Only the original lock can establish presence.
    if 'resolved' not in entry:
        return None
    if not node['origin'] or entry['resolved'] != node['resolved']:
        raise ValueError(f"{node['location']}: unsupported or inconsistent npm resolved source")
    return tuple(node['origin'])


def npm_graph(nodes):
    # Arborist can link an installed peer to its host. Compatibility alone
    # establishes neither a package dependency nor a direct root declaration.
    links = [(node['location'], edge['location'], edge['type'])
             for node in nodes for edge in node['dependencies']
             if edge['type'] not in {'peer', 'peerOptional'}]
    targets = {dest for _, dest, _ in links}
    packages = {n['location']: (n['name'], n['version'] or None) for n in nodes
                if n['location'] and ('node_modules' in Path(n['location']).parts or n['location'] in targets)}
    edges = {(packages[src], packages[dest]) for src, dest, _ in links
             if src in packages and dest in packages}
    scopes = {(packages[dest], kind) for src, dest, kind in links if not src and dest in packages}
    return packages, edges, scopes


def npm_locks(directory):
    # Arborist selects one lock per project, including independent nested projects.
    locks = {p for p in directory.rglob('*.json') if p.name in {'npm-shrinkwrap.json', 'package-lock.json'}}
    return sorted(p for p in locks if p.name == 'npm-shrinkwrap.json'
                  or p.with_name('npm-shrinkwrap.json') not in locks)


def npm_legacy_origin(lock, node):
    location, name = node['location'], node['name']
    if lock['lockfileVersion'] == 1:
        entry = lock['dependencies'].get(name)
        if location != f'node_modules/{name}' or entry is None:
            raise ValueError(f'{location}: expected a top-level npm v1 dependency record')
        version = entry.get('version')
        if isinstance(version, str) and version.startswith('git+'):
            # v1 records a Git locator in version without establishing a release.
            if entry.get('resolved', version) != version:
                raise ValueError(f'{location}: conflicting npm v1 Git locators')
            entry = {'resolved': version}
        return npm_origin(entry, node)

    packages = lock['packages']
    member = PurePosixPath(location)
    entry = packages.get(location, {})
    link = packages.get(f'node_modules/{name}', {})
    if (not member.parts or member.is_absolute() or '..' in member.parts or str(member) != location
            or link.get('link') is not True or link.get('resolved') != location
            or entry.get('name') != name or entry.get('version') != node['version']):
        raise ValueError(f'{location}: unsupported npm v2 local link')
    # The link's resolved field is a member path, not the package's locator.
    return npm_origin(entry, node)


def closed_lock_exclusions(home, coordinates, raw_inventory):
    pop = population(home, 'npm', lifecycle='resolved-declaration')
    if not pop['closed_world'] or coordinates != raw_inventory:
        raise ValueError(f'{home.name}: complete lock inventories disagree or the package scope is open')
    queries = {(item['name'], item['version']) for item in pop['forbidden_packages']}
    return queries - raw_inventory


def verify_npm():
    files = {}
    for home in sorted(CASES.iterdir()):
        paths = npm_locks(home/'input')
        if paths and any(p['ecosystem'] == 'npm' for p in read(home / 'expected.json')['populations']):
            files[home] = paths
    npm = Path(command('npm', 'root', '-g').strip()) / 'npm'
    parsed = json.loads(command('node', ROOT / 'tools/read_npm.cjs', npm,
                                *(p for paths in files.values() for p in paths)))
    for home, paths in files.items():
        coords, edges, scopes = set(), set(), set()
        locked_versions, missing = set(), set()
        metrics = population(home, 'npm')['metrics']
        locks = {path: read(path) for path in paths}
        records = None
        legacy_version = {'npm-v1-git-origins-contract': 1, 'npm-v2-local-link-contract': 2}.get(home.name)
        origins = set() if legacy_version is not None else None
        if legacy_version is not None and any(lock.get('lockfileVersion') != legacy_version for lock in locks.values()):
            raise ValueError(f'{home.name}: expected npm lock version {legacy_version}')
        if {'declared_origins', 'declared_distribution_urls', 'source_records'}.intersection(metrics) and all(
                lock.get('lockfileVersion') == 3 for lock in locks.values()):
            records = set()
        elif 'source_records' in metrics:
            raise ValueError(f'{home.name}: npm source records require v3 locks')
        for path in paths:
            nodes = parsed[str(path)]
            packages, lock_edges, lock_scopes = npm_graph(nodes)
            coords.update(packages.values())
            edges.update(lock_edges)
            scopes.update(lock_scopes)
            lock = locks[path]
            entries = lock.get('packages', {}) if lock.get('lockfileVersion') == 3 else {}
            for node in nodes:
                location = node['location']
                if location not in packages:
                    continue
                locked_versions.add((node['name'], node['normalizedVersion']))
                declared = entries.get(location, {}).get('dependencies', {})
                missing.update((edge['name'], edge['version']) for edge in node['missingExact']
                               if declared.get(edge['name']) == edge['spec'])
                if records is not None:
                    pointer = '/packages/' + location.replace('~', '~0').replace('/', '~1')
                    records.add((path.relative_to(home).as_posix(), pointer, packages[location],
                                 npm_origin(entries[location], node)))
                if origins is not None:
                    origin = npm_legacy_origin(lock, node)
                    if origin is not None:
                        origins.add((packages[location], origin))
        forbidden = missing - locked_versions if missing else None
        if home.name == 'npm-readme-noise-contract':
            readme = home/'input/README.md'
            example = re.compile(rf'An example for another project uses `({read_npm_installed.NAME})@'
                                 rf'({read_npm_installed.VERSION})`\.')
            candidates = {match.groups() for line in readme.read_text().splitlines()
                          if (match := example.fullmatch(line.strip()))}
            forbidden = (forbidden or set()) | (candidates - coords - locked_versions)
        elif home.name == 'npm-readme-baseline-contract':
            path, = paths
            forbidden = closed_lock_exclusions(home, coords, read_lock_exclusions.npm_lock_inventory(path))
        yield check(home, 'npm', coords, direct={coord for coord, _ in scopes},
                    edges=edges, scopes={(c, 'node', s) for c, s in scopes}, records=records, origins=origins,
                    forbidden=forbidden)


BUN_PACKAGE_NAME = r'(?:@[^@/\s]+/)?[^@/\s]+'
BUN_ROOT_SCOPES = {'dependencies': 'prod', 'devDependencies': 'dev', 'optionalDependencies': 'optional'}


def bun_workspaces(path, workspaces, version):
    if not isinstance(workspaces, dict) or '' not in workspaces:
        raise ValueError(f'{path}: expected a Bun root workspace')
    root = workspaces['']
    if not isinstance(root, dict) or root.keys() - {'name', *BUN_ROOT_SCOPES}:
        raise ValueError(f'{path}: unsupported Bun root workspace fields')
    manifest_path = path.with_name('package.json')
    manifest = read(manifest_path) if manifest_path.is_file() else {}
    if manifest_path.is_file() and any(manifest.get(field, {}) != root.get(field, {}) for field in BUN_ROOT_SCOPES):
        raise ValueError(f'{path}: Bun root dependencies differ from package.json')

    patterns = manifest.get('workspaces', [])
    members = set(workspaces) - {''}
    if not members and (version != 1 or not patterns):
        return root
    if version != 1 or not isinstance(patterns, list) or not patterns or manifest.get('name') != root.get('name'):
        raise ValueError(f'{path}: expected a Bun v1 workspace with a matching root manifest')
    manifests = {}
    directory = path.parent.resolve()
    for pattern in patterns:
        if (not isinstance(pattern, str) or not re.fullmatch(r'(?:[A-Za-z0-9_.-]+/)*(?:[A-Za-z0-9_.-]+|\*)', pattern)
                or {'.', '..'}.intersection(pattern.split('/'))):
            raise ValueError(f'{path}: unsupported Bun workspace pattern {pattern!r}')
        for file in path.parent.glob(pattern + '/package.json'):
            if not file.is_file() or not file.resolve().is_relative_to(directory):
                raise ValueError(f'{path}: expected a local Bun workspace manifest for {file}')
            manifests[file.parent.relative_to(path.parent).as_posix()] = read(file)
    if manifests.keys() != members:
        raise ValueError(f'{path}: Bun workspace paths differ from package.json')
    for location, manifest in manifests.items():
        member = workspaces[location]
        fields = {'name', 'version', *BUN_ROOT_SCOPES}
        if (not isinstance(member, dict) or member.keys() - fields
                or any(member.get(field, {}) != manifest.get(field, {}) for field in fields)
                or not all(isinstance(member.get(field), str) and member[field] for field in ('name', 'version'))):
            raise ValueError(f'{path}: Bun workspace fields differ from {location}/package.json')
    return root


def bun_text_record(path, slot, entry, lock_version, workspaces):
    if not isinstance(entry, list) or not entry or not isinstance(entry[0], str):
        raise ValueError(f'{path}: invalid Bun package record for {slot}')
    match = re.fullmatch(rf'({BUN_PACKAGE_NAME})@(.+)', entry[0])
    if not match:
        raise ValueError(f'{path}: invalid Bun package identifier {entry[0]}')
    name, resolution = match.groups()
    version, origin = None, None
    if lock_version == 1 and len(entry) == 1 and resolution.startswith('workspace:'):
        location = resolution.removeprefix('workspace:')
        member = workspaces.get(location)
        if not location or member is None or member['name'] != name:
            raise ValueError(f'{path}: Bun workspace link for {slot} does not match {location!r}')
        return (name, member['version']), None, member
    if (len(entry) == 4 and entry[1] == '' and isinstance(entry[3], str)
            and re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', resolution)):
        version, metadata = resolution, entry[2]
    elif lock_version == 2 and len(entry) == 3 and resolution.startswith(('git+https://', 'git+http://')):
        url, _, _ = resolution.removeprefix('git+').partition('#')
        metadata, revision = entry[1:]
        if not isinstance(revision, str) or not re.fullmatch(r'[0-9a-f]{40}', revision):
            raise ValueError(f'{path}: expected a resolved Git revision for {slot}')
        origin = 'vcs', url, revision
    elif lock_version == 2 and len(entry) == 2 and resolution.startswith(('https://', 'http://')):
        metadata = entry[1]
        origin = 'download_url', resolution, None
    else:
        raise ValueError(f'{path}: unsupported Bun package resolution for {slot}')
    fields = {'dependencies', 'optionalDependencies', 'os', 'cpu', 'libc'} if lock_version == 1 else {'dependencies'}
    if not isinstance(metadata, dict) or metadata.keys() - fields:
        raise ValueError(f'{path}: unsupported Bun package metadata for {slot}')
    return (name, version), origin, metadata


def bun_dependency_slot(entries, source, name):
    for depth in range(len(source), -1, -1):
        candidate = (*source[:depth], name)
        if candidate in entries:
            return candidate
    return None


def verify_bun(version):
    pattern = 'bun-interactions-*-contract' if version == 0 else 'bun-*-contract'
    for path in sorted(CASES.glob(pattern + '/input/bun.lock')):
        lock = read(path)
        lock_version = lock['lockfileVersion']
        if type(lock_version) is not int:
            raise ValueError(f'{path}: expected an integer Bun lockfile version')
        if lock_version != version:
            continue
        if lock.keys() - {'lockfileVersion', 'configVersion', 'workspaces', 'packages'}:
            raise ValueError(f'{path}: unsupported Bun v{version} lock fields')
        workspaces = lock['workspaces']
        root = bun_workspaces(path, workspaces, version)
        if not isinstance(lock['packages'], dict):
            raise ValueError(f'{path}: expected a Bun package table')
        entries, coordinates, origins, declarations = {}, {}, set(), {}
        for slot, entry in lock['packages'].items():
            names = tuple(re.findall(BUN_PACKAGE_NAME, slot))
            if not names or '/'.join(names) != slot or (version != 1 and len(names) != 1):
                raise ValueError(f'{path}: unsupported Bun package slot {slot!r}')
            coordinate, origin, metadata = bun_text_record(path, slot, entry, version, workspaces)
            entries[names] = entry[0]
            coordinates[names] = coordinate
            declarations[names] = metadata
            if origin is not None:
                origins.add((coordinate, origin))

        def targets(source, requests):
            if not isinstance(requests, dict) or any(not isinstance(spec, str) for spec in requests.values()):
                raise ValueError(f'{path}: expected a Bun dependency map')
            for name, request in requests.items():
                slot = bun_dependency_slot(entries, source, name)
                locked = entries.get(slot, '')
                if request == 'workspace:*':
                    matches = locked.startswith(f'{name}@workspace:')
                else:
                    target = request.removeprefix('npm:') if request.startswith('npm:') else f'{name}@{request}'
                    matches = locked == target
                if not matches:
                    raise ValueError(f'{path}: Bun request {name}={request} does not match its locked record')
                yield coordinates[slot]

        edges = {(coordinates[slot], target) for slot, metadata in declarations.items() for field in BUN_ROOT_SCOPES
                 for target in targets(slot, metadata.get(field, {}))}
        scopes = {(target, 'node', scope) for field, scope in BUN_ROOT_SCOPES.items()
                  for target in targets((), root.get(field, {}))}
        yield check(path.parents[1], 'npm', set(coordinates.values()), direct={coord for coord, _, _ in scopes},
                    edges=edges, scopes=scopes, origins=origins)


def node_lock_graph(path, graph):
    """Project pnpm or Yarn Berry entries while retaining their exact keys."""
    coords, records = {}, set()
    prefix = '/0/'
    if path.name == 'pnpm-lock.yaml':
        prefix += {'6.0': 'packages/', '9.0': 'snapshots/'}[graph['lockfileVersion']]

    def endpoint(key):
        return f'input/{path.name}', prefix + key.replace('~', '~0').replace('/', '~1')

    for key, name, version, tarball in graph['records']:
        coords[key] = name, version
        origin = ('download_url', tarball, None) if tarball is not None else None
        records.add((*endpoint(key), coords[key], origin))
    if graph.get('links'):
        # Match against the fixture's own manifests without opening a path supplied by a link.
        manifests = {p.parent.relative_to(path.parent).as_posix(): p for p in path.parent.rglob('package.json')}
        for member in graph['links']:
            if member not in manifests:
                raise ValueError(f'{path}: missing linked package manifest for {member}')
            package = read(manifests[member])
            coords[member] = package['name'], package['version']
    edges = {(coords[a], coords[b]) for a, b in graph['edges']}
    scopes = {(coords[key], 'node', scope) for key, scope in graph['roots']}
    if graph.get('links'):
        # Local member links have no snapshot selectors or remote origins.
        return set(coords.values()), edges, scopes, None, None
    record_edges = {(endpoint(a), endpoint(b)) for a, b in graph['edges']}
    return set(coords.values()), edges, scopes, records, record_edges


def pnpm_override_exclusions(path, graph, coordinates):
    workspace = path.with_name('pnpm-workspace.yaml')
    if 'unusedExactOverrides' not in graph or not workspace.is_file():
        return None
    overrides = (yaml.safe_load(workspace.read_text()) or {}).get('overrides')
    if not overrides:
        return None
    return {(name, version) for name, version in graph['unusedExactOverrides']
            if overrides.get(name) == version} - coordinates


def pnpm_exclusions(path, graph, coordinates):
    forbidden = pnpm_override_exclusions(path, graph, coordinates)
    home = path.parents[1]
    if (forbidden is None
            and (home.name.startswith('pnpm-interactions-')
                 or home.name in {'pnpm-v6-single-records-contract', 'pnpm-v6-split-records-contract'})
            and 'forbidden_packages' in population(home, 'npm')['metrics']):
        return closed_lock_exclusions(home, coordinates, read_lock_exclusions.pnpm_lock_inventory(path))
    return forbidden


def verify_node_locks(pattern, reader):
    paths = sorted(CASES.glob(pattern))
    parsed = json.loads(command('node', ROOT/'tools'/reader/'read.mjs', *paths))
    for path in paths:
        graph = parsed[str(path)]
        coords, edges, scopes, records, record_edges = node_lock_graph(path, graph)
        forbidden = pnpm_exclusions(path, graph, coords) if reader == 'pnpm-reader' else None
        yield check(path.parents[1], 'npm', coords, direct={c for c, _, _ in scopes},
                    edges=edges, scopes=scopes, records=records, record_edges=record_edges,
                    origins=set() if graph.get('links') else None, forbidden=forbidden)


def verify_pnpm():
    return verify_node_locks('pnpm-*-contract/input/pnpm-lock.yaml', 'pnpm-reader')


def verify_pnpm_runtime():
    for path in CASES.glob('runtime-pnpm-runtime-protocol-contract/input/pnpm-lock.yaml'):
        coordinates = read_pnpm_runtime.pnpm_runtime_coordinates(path)
        yield check(path.parents[1], 'npm', coordinates, direct=None, lifecycle='resolved-declaration')


def verify_yarn_classic():
    paths = sorted(CASES.glob('yarn-classic-*-contract/input/yarn.lock'))
    parsed = json.loads(command('node', ROOT/'tools/yarn-reader/read-classic.mjs', *paths))
    for path in paths:
        graph = parsed[str(path)]
        coordinates = {tuple(coord) for coord in graph['coordinates']}
        edges = {(tuple(source), tuple(target)) for source, target in graph['edges']}
        origins = {(tuple(coord), tuple(origin)) for coord, origin in graph['origins']}
        scopes = {(tuple(coord), kind, scope) for coord, kind, scope in graph['scopes']}
        yield check(path.parents[1], 'npm', coordinates, direct={coord for coord, _, _ in scopes},
                    scopes=scopes, edges=edges, origins=origins, lifecycle='resolved-declaration')


def verify_yarn_berry():
    return verify_node_locks('yarn-berry-*-contract/input/yarn.lock', 'yarn-reader')


def deno_tables(path, lock):
    version = lock['version']
    if version in {'2', '3'}:
        section_key, table_key = ('npm', 'packages') if version == '2' else ('packages', 'npm')
        section = lock[section_key]
        if (lock.keys() - {'version', 'remote', section_key}
                or lock.get('remote')
                or section.keys() - {table_key, 'specifiers'}):
            raise ValueError(f'{path}: unsupported Deno v{version} lock fields')
        return {'npm': section[table_key]}, section.get('specifiers', {})
    if lock.keys() - {'version', 'npm', 'jsr', 'specifiers'}:
        raise ValueError(f'{path}: unsupported Deno v{version} lock fields')
    records = {ecosystem: lock[ecosystem] for ecosystem in ('npm', 'jsr') if ecosystem in lock}
    return records, lock.get('specifiers', {})


def verify_deno(lock_version):
    legacy = lock_version in {'2', '3'}
    dependency_type = dict if legacy else list
    for path in sorted(CASES.glob('deno-*-contract/input/deno.lock')):
        lock = read(path)
        if lock['version'] != lock_version:
            continue
        records, specifiers = deno_tables(path, lock)
        if any(not isinstance(entries, dict) for entries in records.values()):
            raise ValueError(f'{path}: expected package tables')
        home = path.parents[1]
        ecosystems = {pop['ecosystem'] for pop in read(home/'expected.json')['populations']}
        # An empty population needs an explicit table. Extra empty tables carry no packages.
        if not ecosystems <= records.keys() or any(records[ecosystem] for ecosystem in records.keys() - ecosystems):
            raise ValueError(f'{path}: package tables and expected ecosystems differ')

        def resolve(specifier):
            ecosystem, _, request = specifier.partition(':')
            if lock_version == '2':
                target = specifiers.get(request)
            elif lock_version == '3':
                target_ecosystem, _, target = specifiers.get(specifier, '').partition(':')
                if target_ecosystem != ecosystem:
                    target = None
            else:
                name, _, constraint = request.rpartition('@')
                version = specifiers.get(specifier)
                target = f'{name}@{version}' if name and constraint and version else None
            if target not in records.get(ecosystem, {}):
                raise ValueError(f'{path}: unresolved specifier {specifier}')
            return ecosystem, target

        roots = {'npm': set(), 'jsr': set()}
        source = path.with_name('main.ts')
        if source.is_file():
            # These fixtures contain only side-effect imports with literal specifiers.
            for line in source.read_text().splitlines():
                if not line.strip():
                    continue
                match = re.fullmatch(r'''\s*import\s+(["'])([^\s"']+)\1\s*;?\s*''', line)
                if not match:
                    raise ValueError(f'{source}: expected a literal side-effect import')
                ecosystem, target = resolve(match[2])
                roots[ecosystem].add(target)

        for ecosystem in sorted(ecosystems):
            entries = records[ecosystem]
            coordinates = {key: tuple(key.rsplit('@', 1)) for key in entries}
            edges = set()
            for key, entry in entries.items():
                if entry.keys() - {'integrity', 'dependencies'}:
                    raise ValueError(f'{path}: unsupported fields for {key}')
                dependencies = entry.get('dependencies', dependency_type())
                if not isinstance(dependencies, dependency_type):
                    raise ValueError(f'{path}: invalid dependency entries for {key}')
                if legacy:
                    dependencies = dependencies.values()
                for dependency in dependencies:
                    target_ecosystem, target = resolve(dependency) if ecosystem == 'jsr' else ('npm', dependency)
                    if target_ecosystem != ecosystem or target not in coordinates:
                        raise ValueError(f'{path}: unsupported or missing target {dependency} for {key}')
                    edges.add((coordinates[key], coordinates[target]))
            direct = {coordinates[target] for target in roots[ecosystem]}
            scopes = {(coord, 'deno', 'runtime') for coord in direct}
            # These lock records contain integrity and dependency data, with no per-package URLs.
            yield check(home, ecosystem, set(coordinates.values()), direct=direct,
                        edges=edges, scopes=scopes, origins=set())


def verify_swiftpm():
    for path in sorted(CASES.glob('swift-*-contract/input/Package.resolved')):
        lock = read(path)
        lock_version = lock['version']
        if type(lock_version) is not int:
            raise ValueError(f'{path}: expected an integer SwiftPM lock version')
        if lock_version == 1:
            pins = lock['object']['pins']
        elif lock_version in (2, 3):
            pins = lock['pins']
        else:
            raise ValueError(f'{path}: unsupported SwiftPM lock version {lock_version}')
        if not isinstance(pins, list):
            raise ValueError(f'{path}: expected a SwiftPM pin list')

        coordinates, origins = set(), set()
        for pin in pins:
            if lock_version == 1:
                name, kind, location = pin['package'], 'remoteSourceControl', pin['repositoryURL']
            else:
                name, kind, location = pin['identity'], pin['kind'], pin['location']
            state = pin['state']
            version, revision = state.get('version'), state.get('revision')
            if not isinstance(name, str) or not name:
                raise ValueError(f'{path}: expected a literal package identity')
            if any(value is not None and (not isinstance(value, str) or not value)
                   for value in (version, revision)):
                raise ValueError(f'{path}: invalid release or revision for {name}')
            coordinate = name, version
            coordinates.add(coordinate)
            if kind == 'registry':
                if location != '' or version is None or revision is not None:
                    raise ValueError(f'{path}: unsupported registry pin for {name}')
                # originalLocation is the mapped package's former SCM URL.
                continue
            if (kind != 'remoteSourceControl' or not isinstance(location, str)
                    or not location.startswith(('https://', 'http://')) or (version is None and revision is None)):
                raise ValueError(f'{path}: expected a remote SCM pin with a version or revision for {name}')
            origins.add((coordinate, ('vcs', location, revision)))
        yield check(path.parents[1], 'swift', coordinates, direct=None, origins=origins)


def julia_manifest_graph(path):
    manifest = tomllib.loads(path.read_text())
    if 'manifest_format' not in manifest:
        packages = manifest
    elif manifest['manifest_format'] == '2.0' and manifest.keys() <= {
            'manifest_format', 'julia_version', 'project_hash', 'deps'}:
        packages = manifest.get('deps')
    else:
        raise ValueError(f'{path}: unsupported Julia manifest format')
    if not isinstance(packages, dict):
        raise ValueError(f'{path}: expected Julia package tables')

    def package_id(value):
        if not isinstance(value, str):
            raise ValueError(f'{path}: expected a Julia package UUID')
        try:
            return UUID(value)
        except ValueError as error:
            raise ValueError(f'{path}: invalid Julia package UUID {value!r}') from error

    coordinates, requirements, names, origins = {}, {}, {}, set()
    fields = {'uuid', 'deps', 'version', 'git-tree-sha1', 'repo-url', 'repo-rev', 'path'}
    for name, entries in packages.items():
        if not name or not isinstance(entries, list) or not entries:
            raise ValueError(f'{path}: expected a Julia package array for {name!r}')
        for entry in entries:
            if not isinstance(entry, dict) or entry.keys() - fields:
                raise ValueError(f'{path}: unsupported Julia package fields for {name}')
            identity = package_id(entry.get('uuid'))
            if identity in coordinates:
                raise ValueError(f'{path}: duplicate Julia package UUID {identity}')
            version = entry.get('version')
            if version is not None and (not isinstance(version, str) or not version):
                raise ValueError(f'{path}: invalid Julia package version for {name}')
            coordinate = name, version
            coordinates[identity] = coordinate
            names.setdefault(name, []).append(identity)
            requirements[identity] = entry.get('deps', [])
            if 'repo-url' in entry:
                url, revision = entry['repo-url'], entry.get('repo-rev')
                if ('path' in entry or not isinstance(url, str) or not url.startswith(('https://', 'http://'))
                        or (revision is not None and (not isinstance(revision, str) or not revision))):
                    raise ValueError(f'{path}: unsupported Julia repository for {name}')
                origins.add((coordinate, ('vcs', url, revision)))
            elif 'repo-rev' in entry:
                raise ValueError(f'{path}: Julia repository revision without a URL for {name}')

    inventory = set(coordinates.values())
    if len(inventory) != len(coordinates):
        raise ValueError(f'{path}: multiple Julia package UUIDs share a coordinate')

    def unique_id(name):
        matches = names.get(name, ())
        if len(matches) != 1:
            raise ValueError(f'{path}: Julia dependency name {name!r} has no unique package')
        return matches[0]

    edges = set()
    for source, dependencies in requirements.items():
        if isinstance(dependencies, list) and all(isinstance(name, str) for name in dependencies):
            targets = ((name, unique_id(name)) for name in dependencies)
        elif isinstance(dependencies, dict):
            targets = ((name, package_id(identity)) for name, identity in dependencies.items())
        else:
            raise ValueError(f'{path}: unsupported Julia dependency declarations for {coordinates[source][0]}')
        for name, target in targets:
            if target not in coordinates or coordinates[target][0] != name:
                raise ValueError(f'{path}: Julia dependency {name!r} does not match UUID {target}')
            edges.add((coordinates[source], coordinates[target]))
    return inventory, edges, origins


def verify_julia():
    for path in sorted(CASES.glob('julia-*-contract/input/Manifest.toml')):
        coordinates, edges, origins = julia_manifest_graph(path)
        yield check(path.parents[1], 'julia', coordinates, direct=None, edges=edges, origins=origins,
                    lifecycle='resolved-declaration')


def cocoapods_graph(path):
    lock = yaml.safe_load(path.read_text())
    fields = {'PODS', 'DEPENDENCIES', 'SPEC REPOS', 'EXTERNAL SOURCES', 'CHECKOUT OPTIONS',
              'SPEC CHECKSUMS', 'PODFILE CHECKSUM', 'COCOAPODS'}
    if not isinstance(lock, dict) or lock.keys() - fields or not isinstance(lock.get('PODS'), list):
        raise ValueError(f'{path}: unsupported CocoaPods lock shape')
    pod_pin = re.compile(r'([^\s()]+) \((= )?([0-9]+\.[0-9]+\.[0-9]+)\)')

    def coordinate(pin, *, dependency=False):
        match = pod_pin.fullmatch(pin) if isinstance(pin, str) else None
        if not match or bool(match[2]) != dependency:
            raise ValueError(f'{path}: unsupported CocoaPods pin {pin!r}')
        return match[1], match[3]

    packages = {}
    for entry in lock['PODS']:
        if isinstance(entry, str):
            pin, requires = entry, []
        elif isinstance(entry, dict) and len(entry) == 1:
            (pin, requires), = entry.items()
        else:
            raise ValueError(f'{path}: unsupported CocoaPods PODS entry {entry!r}')
        owner = coordinate(pin)
        if owner in packages or not isinstance(requires, list):
            raise ValueError(f'{path}: duplicate pod or invalid dependencies for {owner}')
        packages[owner] = {coordinate(dep, dependency=True) for dep in requires}

    edges = {(owner, target) for owner, requires in packages.items() for target in requires}
    if any(target not in packages for _, target in edges):
        raise ValueError(f'{path}: CocoaPods exact dependency is absent from PODS')

    sources = {}
    pod_roots = {name.split('/', 1)[0] for name, _ in packages}

    def add_source(root, kind, url, revision=None):
        if (root not in pod_roots or root in sources or not isinstance(url, str)
                or not re.fullmatch(r'https?://[^/\s@?#]+(?:/[^\s?#]*)?', url)):
            raise ValueError(f'{path}: ambiguous or unsupported CocoaPods source for {root}')
        sources[root] = kind, url, revision

    for url, roots in lock.get('SPEC REPOS', {}).items():
        if not isinstance(roots, list):
            raise ValueError(f'{path}: expected a list of pods for {url}')
        for root in roots:
            add_source(root, 'declared_registry', url)
    checkouts = lock.get('CHECKOUT OPTIONS', {})
    external = lock.get('EXTERNAL SOURCES', {})
    if set(checkouts) != {root for root, source in external.items() if ':git' in source}:
        raise ValueError(f'{path}: missing or unmatched CocoaPods checkout')
    for root, source in external.items():
        if root in checkouts:
            checkout = checkouts[root]
            url, revision = checkout.get(':git'), checkout.get(':commit')
            if (set(checkout) != {':git', ':commit'} or set(source) - {':git', ':branch'}
                    or not isinstance(url, str) or url != source[':git']
                    or not isinstance(revision, str) or not re.fullmatch(r'[0-9a-f]{40}', revision)):
                raise ValueError(f'{path}: unsupported CocoaPods Git checkout for {root}')
            add_source(root, 'vcs', url, revision)
        elif (root not in pod_roots or root in sources or set(source) != {':path'}
              or not isinstance(source[':path'], str)):
            raise ValueError(f'{path}: unsupported or ambiguous CocoaPods external source for {root}')

    origins = {(coord, sources[root]) for coord in packages
               if (root := coord[0].split('/', 1)[0]) in sources}
    return set(packages), edges, origins


def verify_static_cases(ecosystem, read_graph, *patterns):
    for pattern in patterns:
        for path in sorted(CASES.glob(pattern)):
            home = CASES/path.relative_to(CASES).parts[0]
            coordinates, edges, origins = read_graph(path)
            yield check(home, ecosystem, coordinates, direct=None, edges=edges, origins=origins)


def verify_requirements():
    for inputs in sorted(CASES.glob('requirements-*-contract/input')):
        coordinates, edges, origins, forbidden = read_requirements.requirements_graph(inputs)
        yield check(inputs.parent, 'pypi', coordinates, direct=None, edges=edges, origins=origins,
                    forbidden=forbidden, lifecycle='declared')


def verify_pyproject():
    for path in sorted(CASES.glob('pyproject-*-contract/input/pyproject.toml')):
        coordinates, scopes, origins, forbidden = read_pyproject.pyproject_graph(path)
        yield check(path.parents[1], 'pypi', coordinates, direct={coord for coord, _, _ in scopes},
                    scopes=scopes, origins=origins, forbidden=forbidden, lifecycle='declared')


def verify_npm_installed():
    for inputs in sorted(CASES.glob('npm-installed-*-contract/input')):
        coordinates, forbidden = read_npm_installed.npm_installed_graph(inputs)
        yield check(inputs.parent, 'npm', coordinates, direct=None, forbidden=forbidden,
                    lifecycle='installed-metadata')


def verify_pear():
    for inputs in sorted(CASES.glob('pear-*-contract/input')):
        coordinates, edges, origins, forbidden = read_pear.pear_graph(inputs)
        yield check(inputs.parent, 'pear', coordinates, direct=None, edges=edges, origins=origins,
                    forbidden=forbidden, lifecycle='installed-metadata')


def verify_cocoapods():
    for path in CASES.glob('cocoapods-subspec-sources-contract/input/Podfile.lock'):
        coordinates, edges, origins = cocoapods_graph(path)
        yield check(path.parents[1], 'cocoapods', coordinates, direct=None, edges=edges, origins=origins,
                    lifecycle='resolved-declaration')


def verify_helm():
    release = r'(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}'
    for filename, lifecycle in (('Chart.yaml', 'declared'), ('Chart.lock', 'resolved-declaration')):
        manifest = filename == 'Chart.yaml'
        for path in sorted(CASES.glob(f'helm-*-contract/input/{filename}')):
            chart = yaml.safe_load(path.read_text())
            if manifest and chart.get('apiVersion') != 'v2':
                raise ValueError(f'{path}: expected a Helm v2 chart manifest')
            dependencies = chart['dependencies']
            if not isinstance(dependencies, list):
                raise ValueError(f'{path}: expected a Helm dependency list')

            coordinates, origins = set(), set()
            for entry in dependencies:
                name, version = entry['name'], entry['version']
                if not isinstance(name, str) or not name or not isinstance(version, str):
                    raise ValueError(f'{path}: expected a chart dependency name and version string')
                match = re.fullmatch(rf'(~)?({release})', version)
                if not match or (not manifest and match[1]):
                    raise ValueError(f'{path}: unsupported chart dependency version {version}')
                coordinate = name, None if match[1] else match[2]
                coordinates.add(coordinate)
                if manifest:
                    repository = entry['repository']
                    if not isinstance(repository, str) or not repository.startswith(('https://', 'http://')):
                        raise ValueError(f'{path}: expected a literal HTTP(S) chart repository')
                    origins.add((coordinate, ('declared_registry', repository, None)))
            yield check(path.parents[1], 'helm', coordinates, direct=None, origins=origins if manifest else None,
                        lifecycle=lifecycle)


GITHUB_REPOSITORY_USE = re.compile(
    r'(?P<name>(?P<repo>[A-Za-z0-9-]+/[A-Za-z0-9_.-]+)(?P<path>(?:/[A-Za-z0-9_.-]+)*))'
    r'@(?P<ref>[A-Za-z0-9_.+/-]+)'
)


def github_workflow_uses(path):
    workflow = yaml.safe_load(path.read_text())
    if not isinstance(workflow, dict) or not isinstance(workflow.get('jobs'), dict):
        raise ValueError(f'{path}: expected a GitHub Actions job map')
    origins, mentions = set(), set()

    def observe(reference, *, reusable=False):
        if not isinstance(reference, str):
            raise ValueError(f'{path}: expected a literal GitHub Actions uses value')
        if reference.startswith(('./', '$/')) or (not reusable and reference.startswith('docker://')):
            return
        target = GITHUB_REPOSITORY_USE.fullmatch(reference)
        if not target or (reusable and not re.fullmatch(r'/\.github/workflows/[^/]+\.ya?ml', target['path'])):
            raise ValueError(f'{path}: unsupported GitHub Actions uses value {reference!r}')
        coordinate = target['name'], target['ref']
        origins.add((coordinate, ('vcs', f"https://github.com/{target['repo']}", None)))

    for job in workflow['jobs'].values():
        if not isinstance(job, dict) or not isinstance(job.get('steps', []), list):
            raise ValueError(f'{path}: expected GitHub Actions job and step declarations')
        if 'uses' in job:
            observe(job['uses'], reusable=True)
        for step in job.get('steps', []):
            if not isinstance(step, dict):
                raise ValueError(f'{path}: expected a GitHub Actions step map')
            if 'uses' in step:
                observe(step['uses'])
            run = step.get('run')
            if isinstance(run, str):
                for line in run.splitlines():
                    echoed = re.fullmatch(r"""echo\s+(['"])uses:\s+(.+)\1""", line.strip())
                    target = GITHUB_REPOSITORY_USE.fullmatch(echoed[2]) if echoed else None
                    if target:
                        mentions.add((target['name'], target['ref']))
    return origins, mentions


def verify_github_actions():
    for home in sorted(CASES.glob('github-actions-*-contract')):
        workflows = sorted(path for path in (home/'input/.github/workflows').glob('*')
                           if path.is_file() and path.suffix in {'.yml', '.yaml'})
        if not workflows:
            raise ValueError(f'{home.name}: expected a GitHub Actions workflow')
        origins, mentions = set(), set()
        for path in workflows:
            declared, echoed = github_workflow_uses(path)
            origins.update(declared)
            mentions.update(echoed)
        coordinates = {coordinate for coordinate, _ in origins}
        # Each uses belongs to the project workflow. The inputs provide no dependency between them.
        yield check(home, 'github-actions', coordinates, direct=None, edges=set(), origins=origins,
                    forbidden=mentions - coordinates, lifecycle='declared')


def nuget_graph(graph):
    coordinates, edges, scopes = set(), set(), set()
    for target in graph['targets']:
        framework = target['framework']
        name = framework + ('/' + target['rid'] if target['rid'] else '')
        # Resolve IDs inside this target before merging shared coordinates.
        libraries = {}
        for lib in target['libraries']:
            key = lib['name'].lower()
            if key in libraries or lib['type'] not in {'project', 'package'}:
                raise ValueError(f'{name}: ambiguous or unsupported library {key}')
            if lib['type'] == 'package' and not lib['version']:
                raise ValueError(f'{name}: missing package version for {key}')
            libraries[key] = lib
        packages = {key: (key, lib['version']) for key, lib in libraries.items() if lib['type'] == 'package'}
        coordinates.update(packages.values())

        if 'direct' in target:
            roots = {key.lower() for key in target['direct']}
        else:
            # In assets files RID-specific targets share the framework's dependency group.
            roots = {item.split()[0].lower() for item in graph['groups'][framework]}
        for key, lib in libraries.items():
            for child in lib['dependencies']:
                dest = child.lower()
                if dest not in libraries:
                    raise ValueError(f'{name}: missing dependency {dest}')
                if key not in packages:
                    roots.add(dest)
                elif dest in packages:
                    edges.add((packages[key], packages[dest]))
        for root in roots:
            if root not in libraries:
                raise ValueError(f'{name}: missing root {root}')
            if root in packages:
                scopes.add((packages[root], name))
    return coordinates, edges, scopes


def verify_nuget(reader):
    paths = sorted(path for name in ('project.assets.json', 'packages.lock.json')
                   for path in CASES.glob(f'*/input/**/{name}'))
    parsed = json.loads(command('dotnet', reader, *paths))
    for path in paths:
        home = CASES / path.relative_to(CASES).parts[0]
        coordinates, edges, scopes = nuget_graph(parsed[str(path)])
        yield check(home, 'nuget', coordinates, direct={coord for coord, _ in scopes},
                    edges=edges, scopes={(c, 'nuget', s) for c, s in scopes})


def verify_nuget_central(reader):
    projects = {}
    patterns = ('nuget-central-*-contract', 'nuget-conditional-*-contract', 'nuget-compound-*-contract')
    for home in sorted(home for pattern in patterns for home in CASES.glob(pattern)):
        project, = (path for path in (home/'input').rglob('*')
                    if path.suffix in {'.csproj', '.vbproj'} and path.is_file())
        projects[project] = home
    paths = [path for project, home in projects.items() for path in (home/'input', project)]
    declarations = json.loads(command('dotnet', reader, '--central', *paths))
    for project, home in projects.items():
        scopes = {((row['name'], row['version']), 'nuget', target['framework'])
                  for target in declarations[str(project)]['targets'] for row in target['packages']}
        coordinates = {coordinate for coordinate, _, _ in scopes}
        yield check(home, 'nuget', coordinates, direct=coordinates, scopes=scopes)


def maven_scopes(projects, output):
    scopes = {path: set() for path in projects}
    for line in output.splitlines():
        path, name, version, scope = line.split('\t')
        scopes[Path(path)].add(((name, version), scope))
    return scopes


def standalone_maven_pom(path):
    ns = {'': 'http://maven.apache.org/POM/4.0.0'}
    pom = ET.parse(path).getroot()
    imported_scopes = pom.findall('.//dependencyManagement/dependencies/dependency/scope', ns)
    return pom.find('parent', ns) is None and all((e.text or '').strip() != 'import' for e in imported_scopes)


def maven_local_model_paths():
    patterns = ('maven-local-parent-*-contract/input/app/pom.xml',
                'maven-local-bom-*-contract/input/pom.xml',
                'maven-bom-*-first-contract/input/pom.xml')
    return {path for pattern in patterns for path in CASES.glob(pattern)}


def maven_interaction_projects():
    for home in sorted(CASES.glob('maven-interactions-*-contract')):
        paths = sorted((home/'input').rglob('pom.xml'))
        if not paths:
            raise ValueError(f'{home.name}: missing Maven interaction POM')
        yield home, paths


def maven_projects():
    # Only include the application POMs for cases with multiple local models.
    patterns = ('maven-managed-precedence-contract/input/pom.xml',
                'maven-managed-reordered-contract/input/pom.xml',
                'maven-property-version-contract/input/pom.xml')
    projects = maven_local_model_paths()
    projects.update(path for pattern in patterns for path in CASES.glob(pattern))
    for _, paths in maven_interaction_projects():
        # An interaction case needs a complete local model for every project.
        if all(standalone_maven_pom(path) for path in paths):
            projects.update(paths)
    return sorted(projects)


def verify_maven(maven_home):
    projects = maven_projects()
    output = command('java', '--class-path', maven_home/'lib/*', ROOT/'tools/ReadMaven.java', *projects)
    by_case, exclusions = {}, {}
    local_models = maven_local_model_paths()
    for path, scopes in maven_scopes(projects, output).items():
        home = CASES / path.relative_to(CASES).parts[0]
        roots = {(coord, 'maven', scope) for coord, scope in scopes}
        if home.name.startswith('maven-interactions-'):
            incomplete, declarations = read_maven_local.maven_local_declarations(path)
            if incomplete or declarations != roots:
                raise ValueError(f'{path}: local declarations differ from the complete Maven model')
        if path in local_models:
            exclusions[home] = read_maven_exclusions.maven_local_exclusions(
                path, {coord for coord, _, _ in roots})
        by_case.setdefault(home, set()).update(roots)
    for home, scopes in by_case.items():
        coords = {coord for coord, _, _ in scopes}
        yield check(home, 'maven', coords, direct=coords, scopes=scopes, forbidden=exclusions.get(home))


def verify_maven_local_declarations():
    for home, paths in maven_interaction_projects():
        # Complete interaction cases keep their existing ModelBuilder results.
        if all(standalone_maven_pom(path) for path in paths):
            continue
        models = [read_maven_local.maven_local_declarations(path) for path in paths]
        if not any(incomplete for incomplete, _ in models):
            raise ValueError(f'{home.name}: expected an unavailable parent or BOM')
        scopes = {scope for _, roots in models for scope in roots}
        coordinates = {coord for coord, _, _ in scopes}
        yield check(home, 'maven', coordinates, direct=coordinates, scopes=scopes, lifecycle='declared')


def verify_maven_requirements():
    for path in CASES.glob('maven-version-requirements-contract/input/pom.xml'):
        coordinates = read_maven_declarations.maven_requirements(path)
        yield check(path.parents[1], 'maven', coordinates, direct=None, lifecycle='declared')


def maven_tree(path):
    coordinates, edges, scopes = set(), set(), set()
    node_fields = {'groupId', 'artifactId', 'version', 'type', 'classifier', 'scope', 'optional', 'children'}

    def visit(node, parent=None, *, project=False):
        if not isinstance(node, dict) or node.keys() - node_fields:
            raise ValueError(f'{path}: unsupported Maven tree node')
        group, artifact, version = (node[key] for key in ('groupId', 'artifactId', 'version'))
        if not all(isinstance(value, str) and value for value in (group, artifact, version)):
            raise ValueError(f'{path}: incomplete Maven tree coordinate')
        coordinate = f'{group}:{artifact}', version
        scope = node['scope']
        if project:
            if scope != '':
                raise ValueError(f'{path}: expected a Maven project node')
        else:
            if scope not in ('compile', 'runtime', 'test', 'provided', 'system'):
                raise ValueError(f'{path}: unsupported Maven scope {scope!r}')
            coordinates.add(coordinate)
            if parent is None:
                scopes.add((coordinate, 'maven', scope))
            else:
                edges.add((parent, coordinate))
        children = node.get('children', [])
        if not isinstance(children, list):
            raise ValueError(f'{path}: invalid Maven tree children')
        for child in children:
            visit(child, None if project else coordinate)

    visit(read(path), project=True)
    return coordinates, edges, scopes


def verify_maven_tree():
    for path in sorted(CASES.glob('maven-tree-*-contract/input/dependency-tree.json')):
        if any(other.is_file() and other != path for other in path.parent.rglob('*')):
            raise ValueError(f'{path}: expected a standalone Maven tree')
        coordinates, edges, scopes = maven_tree(path)
        # The supported tree fields contain no declared package origins.
        yield check(path.parents[1], 'maven', coordinates, direct={coord for coord, _, _ in scopes},
                    edges=edges, scopes=scopes, origins=set(), lifecycle='resolved-declaration')


def gradle_coordinate(value):
    group, artifact, version = value.split(':')
    if not all((group, artifact, version)):
        raise ValueError(f'incomplete Gradle coordinate {value!r}')
    return f'{group}:{artifact}', version


def gradle_locks(home):
    inputs = home / 'input'
    legacy = set(inputs.rglob('gradle/dependency-locks/*.lockfile'))
    claimed, records = {}, {}
    for name in ('gradle.lockfile', 'buildscript-gradle.lockfile'):
        for file in sorted(set(inputs.rglob(name)) - legacy):
            source = file.relative_to(home).as_posix()
            rows, empty = {}, set()
            for line in file.read_text().splitlines():
                if not line or line.startswith('#'):
                    continue
                module, names = line.split('=')
                configurations = set(names.split(',')) if names else set()
                if module == 'empty':
                    empty.update(configurations)
                    continue
                coord = gradle_coordinate(module)
                if coord in rows or not configurations or '' in configurations:
                    raise ValueError(f'{file}: invalid or duplicate module record')
                rows[coord] = configurations
            populated = set().union(*rows.values())
            if empty & populated or '' in empty:
                raise ValueError(f'{file}: invalid empty configurations')
            records[source] = rows
            claimed[file] = empty | populated
    for file in sorted(legacy):
        config = file.stem
        name = 'gradle.lockfile'
        if config.startswith('buildscript-'):
            name = 'buildscript-gradle.lockfile'
            config = config.removeprefix('buildscript-')
        unified = file.parents[2] / name
        # An explicit empty configuration also owns its lock state.
        if config not in claimed.get(unified, ()):
            records[file.relative_to(home).as_posix()] = {
                gradle_coordinate(line): {config} for line in file.read_text().splitlines()
                if line.strip() and not line.lstrip().startswith('#')
            }
    if not legacy and not any(claimed.values()):
        raise ValueError(f'{home.name}: no Gradle configuration lock state')
    return records


def check_gradle(home, locks):
    coordinates = {coord for records in locks.values() for coord in records}
    memberships = {(coord, source, config) for source, records in locks.items()
                   for coord, configurations in records.items() for config in configurations}
    return check(home, 'maven', coordinates, direct=None, memberships=memberships)


def verify_gradle():
    for home in sorted(CASES.glob('gradle-*-contract')):
        inputs = home/'input'
        modules = list(inputs.glob('*.module'))
        if not modules:
            yield check_gradle(home, gradle_locks(home))
            continue
        if len(modules) != 1 or any(p.is_file() and p not in modules for p in inputs.rglob('*')):
            raise ValueError(f'{home.name}: expected standalone Gradle Module Metadata')
        coordinates, edges, forbidden = read_gradle_module.gradle_module_graph(modules[0])
        yield check(home, 'maven', coordinates, direct=None, edges=edges, forbidden=forbidden,
                    lifecycle='declared')


def verify_cargo(reader):
    paths = sorted(CASES.glob('*/input/Cargo.lock'))
    parsed = json.loads(command(reader, *paths))
    for path in paths:
        graph = parsed[str(path)]
        rows = graph['records']
        identities = {r['index']: (r['name'], r['version']) for r in rows}
        links = {(r['index'], target) for r in rows for target in r['targets']}
        direct = scopes = None
        if graph['roots'] is not None:
            scopes = {(identities[index], 'cargo', name) for index, name in graph['roots']}
            direct = {coord for coord, _, _ in scopes}

        def endpoint(index):
            return 'input/Cargo.lock', f'/package/{index}'

        exclusions = graph['exclusions']
        yield check(path.parents[1], 'cargo', set(identities.values()), direct=direct, scopes=scopes,
                    edges={(identities[a], identities[b]) for a, b in links},
                    records={(*endpoint(r['index']), identities[r['index']], tuple(r['origin'])) for r in rows},
                    record_edges={(endpoint(a), endpoint(b)) for a, b in links},
                    forbidden={tuple(coord) for coord in exclusions} if exclusions is not None else None)


LIMITS = {
    'coordinates': 'The reader does not establish the full package inventory.',
    'root_scopes': 'Direct targets are compared without reconstructing their scopes.',
    'root_dependencies': 'The reader lacks a matching project manifest.',
    'source_records': 'The reader does not verify each source location and its origins together.',
    'declared_origins': 'Origin checks require supported source fields in the input.',
    'declared_distribution_urls': 'Standalone URL checks require supported lock records with explicit URLs.',
    'dependency_edges': 'Package edge checks require a supported dependency graph in the input.',
    'forbidden_packages': 'The reader checks the inventory, not the basis for each exclusion.',
}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--details', action='store_true', help='list the scope of each population check')
    parser.add_argument('--cargo-reader', type=Path, help='path to the compiled read-corpus-locks helper')
    parser.add_argument('--nuget-reader', type=Path, help='path to the compiled NuGetReader.dll helper')
    parser.add_argument('--composer-phar', type=Path, help='path to a trusted Composer 2 PHAR')
    parser.add_argument('--maven-home', type=Path, help='Maven 3 installation containing lib/ for the model reader')
    parser.add_argument('--rattler', action='store_true', help='check Pixi, conda-lock and installed Conda with py-rattler')
    parser.add_argument('--debian', action='store_true', help='check Debian status and archives with dpkg tools')
    parser.add_argument('--rpm-python', type=Path, help='Python executable with system RPM bindings')
    parser.add_argument('--pnpm', action='store_true', help='check v6 and v9 locks with the pnpm reader')
    parser.add_argument('--yarn-berry', action='store_true', help='check Berry locks with Yarn core')
    parser.add_argument('--yarn-classic', action='store_true', help='check v1 locks with the Yarn parser')
    args = parser.parse_args()
    readers = [('go', verify_go), ('bundler', verify_bundler), ('rubygems', verify_rubygems),
               ('npm', verify_npm), ('uv', verify_uv),
               ('uv-static', lambda: verify_static_cases(
                   'pypi', read_uv_static.uv_static_graph,
                   'uv-registry-dependency-contract/input/uv.lock',
                   'uv-environment-forks-contract/input/uv.lock',
                   'mixed-same-name-origins-contract/input/uv.lock')),
               ('pnpm-runtime', verify_pnpm_runtime),
               ('poetry', verify_poetry), ('gradle', verify_gradle), ('jvm-archives', verify_jvm_archives),
               ('nuget-archives', verify_nuget_archives), ('nuget-cache', verify_nuget_cache),
               ('npm-archives', verify_npm_archives),
               ('python-zip-archives', verify_python_zip_archives), ('python-sdist-archives', verify_python_sdist_archives),
               ('python-origins', verify_python_origins), ('python-installed', verify_python_installed),
               ('python-readme-noise', verify_python_readme_noise),
               ('deno-v2', lambda: verify_deno('2')), ('deno-v3', lambda: verify_deno('3')),
               ('deno-v4', lambda: verify_deno('4')), ('deno-v5', lambda: verify_deno('5')),
               ('bun-v0', lambda: verify_bun(0)), ('bun-v1', lambda: verify_bun(1)),
               ('bun-v2', lambda: verify_bun(2)), ('swiftpm', verify_swiftpm), ('apk-installed', verify_apk_installed),
               ('helm', verify_helm), ('maven-tree', verify_maven_tree), ('github-actions', verify_github_actions),
               ('maven-local-declarations', verify_maven_local_declarations),
               ('julia', verify_julia), ('cocoapods', verify_cocoapods),
               ('conan', lambda: verify_static_cases('conan', read_conan.conan_graph, 'conan-*-contract/input/conan.lock')),
               ('renv', lambda: verify_static_cases('r', read_renv.renv_graph, 'renv-*-contract/input/renv.lock')),
               ('pub', lambda: verify_static_cases('pub', read_pub.pub_graph, 'pub-*-contract/input/pubspec.lock')),
               ('shards', lambda: verify_static_cases('shards', read_shards.shards_graph, 'shards-*-contract/input/shard.lock')),
               ('hackage', lambda: verify_static_cases('hackage', read_hackage.hackage_graph,
                                                        'cabal-*-contract/input/cabal.project.freeze',
                                                        'stack-*-contract/input/stack.yaml.lock')),
               ('wordpress', lambda: verify_static_cases('wordpress', read_wordpress.wordpress_graph,
                                                          'wordpress-*-contract/input')),
               ('pdm', lambda: verify_static_cases('pypi', read_pdm.pdm_graph, 'pdm-*-contract/input/pdm.lock')),
               ('pipenv', lambda: verify_static_cases('pypi', read_pipenv.pipenv_graph, 'pipenv-*-contract/input/Pipfile.lock')),
               ('requirements', verify_requirements), ('pyproject', verify_pyproject),
               ('maven-version-requirements', verify_maven_requirements),
               ('sbt', lambda: verify_static_cases('maven', read_maven_declarations.sbt_graph,
                                                   'sbt-*-contract/input/build.sbt.lock')),
               ('npm-installed', verify_npm_installed),
               ('nuget-packages-config', lambda: verify_static_cases(
                   'nuget', read_nuget_packages_config.nuget_packages_config_graph,
                   'nuget-packages-config-*-contract/input/packages.config')),
               ('mix', lambda: verify_static_cases('hex', read_mix.mix_graph, 'mix-*-contract/input/mix.lock')),
               ('rebar', lambda: verify_static_cases('hex', read_rebar.rebar_graph, 'rebar-*-contract/input/rebar.lock')),
               ('pear', verify_pear)]
    if args.cargo_reader:
        readers.append(('cargo', lambda: verify_cargo(args.cargo_reader.resolve())))
    if args.nuget_reader:
        readers.append(('nuget', lambda: verify_nuget(args.nuget_reader.resolve())))
        readers.append(('nuget-central', lambda: verify_nuget_central(args.nuget_reader.resolve())))
    if args.composer_phar:
        readers.append(('composer', lambda: verify_composer(args.composer_phar.resolve())))
    if args.maven_home:
        readers.append(('maven', lambda: verify_maven(args.maven_home.resolve())))
    if args.rattler:
        readers.append(('rattler', verify_rattler))
    if args.debian:
        readers.extend([('dpkg-status', verify_dpkg_status), ('deb-archives', verify_deb_archives)])
    if args.rpm_python:
        readers.append(('rpm', lambda: verify_rpm(args.rpm_python.absolute())))
    if args.pnpm:
        readers.append(('pnpm', verify_pnpm))
    if args.yarn_berry:
        readers.append(('yarn-berry', verify_yarn_berry))
    if args.yarn_classic:
        readers.append(('yarn-classic', verify_yarn_classic))
    for name, reader in readers:
        rows = list(reader())
        if not rows:
            raise ValueError(f'No {name} cases checked')
        if args.details:
            for row in rows:
                print(json.dumps({'reader': name, **row}))
            omitted = {k for row in rows for k in row['outside_reader_scope']}
            if omitted:
                print(json.dumps({'reader': name, 'limits': {k: LIMITS[k] for k in sorted(omitted)}}))
        else:
            print(f'{name}: {len(rows)} contracts')
