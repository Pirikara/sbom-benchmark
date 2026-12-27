"""Check authored answers with package-manager readers. Never install or run a fixture."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / 'cases'


def read(path):
    return json.loads(path.read_text())


def command(*args, **env):
    return subprocess.check_output(args, cwd=ROOT, text=True, timeout=60, env={**os.environ, **env})


def population(home, ecosystem):
    matches = [p for p in read(home / 'expected.json')['populations'] if p['ecosystem'] == ecosystem]
    if len(matches) != 1:
        raise ValueError(f'{home.name}: need a single {ecosystem} population')
    return matches[0]


def check(home, ecosystem, coordinates, *, direct, edges=None, replacements=None, scopes=None):
    pop = population(home, ecosystem)
    ids = {p['id']: (p['name'], p['version']) for p in pop['packages']}

    def compare(field, actual, expected):
        if actual != expected:
            raise ValueError(f'{home.name} {field}: reader-only {actual - expected}, answer-only {expected - actual}')

    compare('coordinates', coordinates, set(ids.values()))
    if edges is not None and 'dependency_edges' in pop['metrics']:
        compare('edges', edges, {(ids[e['from']], ids[e['to']]) for e in pop['dependencies']})
    if 'root_dependencies' in pop['metrics']:
        compare('root targets', direct, {ids[e['to']] for e in pop['root_dependencies']})
        if scopes is not None:
            compare('root scopes', scopes, {(ids[e['to']], e['name']) for e in pop['root_dependencies']})
    if replacements is not None and 'go_replacements' in pop['metrics']:
        compare('replacements', replacements,
                {(ids[r['package']], r['target'], r['version']) for r in pop['replacements']})


def verify_go():
    # Check literal requirements. Vendor contracts also assert agreement with go.mod.
    for home in sorted(CASES.glob('go-*-contract')):
        coordinates, direct, replacements = set(), set(), set()
        for file in (home / 'input').rglob('go.mod'):
            doc = json.loads(command('go', 'mod', 'edit', '-json', file,
                                     GOPROXY='off', GOWORK='off', GOTOOLCHAIN='local'))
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
        check(home, 'golang', coordinates, direct=direct, replacements=replacements)
        yield home


def verify_bundler():
    paths = sorted(CASES.glob('bundler-*/input/Gemfile.lock'))
    # LockfileParser uses the Gemfile location to interpret PATH entries.
    rows = json.loads(command('ruby', ROOT / 'tools/read_bundler.rb', *paths,
                              BUNDLE_GEMFILE=str(ROOT / 'Gemfile')))
    record_files = [file for file in paths if 'record_dependencies' in population(file.parents[1], 'gem')['metrics']]
    details = json.loads(command('ruby', ROOT / 'tools/read_bundler.rb', '--records', *record_files,
                                 BUNDLE_GEMFILE=str(ROOT / 'Gemfile')))
    for file in paths:
        metadata = rows[str(file)]
        if file in record_files:
            pop = population(file.parents[1], 'gem')
            records = details[str(file)]
            expected = {(e['from']['pointer'], e['to']['pointer']) for e in pop['record_dependencies']}
            if (set(records['records']) != {r['pointer'] for r in pop['source_records']} or
                    {tuple(e) for e in records['record_edges']} != expected):
                raise ValueError(f'{file.parents[1].name}: Bundler platform selections differ')
        coords = {tuple(p) for p in metadata['packages']}
        direct = {p for p in coords if p[0] in metadata['direct']}
        edges = {(tuple(a), tuple(b)) for a, b in metadata['edges']}
        check(file.parents[1], 'gem', coords, direct=direct, edges=edges)
        yield file.parents[1]


def verify_uv():
    uv = Path(sys.executable).parent / 'uv'
    # The script lock stands alone. Provide an empty metadata block so the
    # frozen reader gets every dependency exclusively from the copied lock.
    home = CASES / 'uv-script-manifest-contract'
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / 'daily.py'
        script.write_text('# /// script\n# dependencies = []\n# ///\n')
        script.with_suffix('.py.lock').write_bytes((home / 'input/daily.py.lock').read_bytes())
        tree = command(uv, 'tree', '--no-config', '--offline', '--frozen', '--universal',
                       '--no-python-downloads', '--color', 'never', '--script', script)
    direct, edges, coordinates = set(), set(), set()
    parent = None
    for line in tree.splitlines():
        match = re.fullmatch(r'([├└]── )?([\w-]+) v(\S+)', line)
        if not match or (match[1] and not parent):
            raise ValueError(f'{home.name}: unexpected script tree entry {line!r}')
        coord = match[2], match[3]
        coordinates.add(coord)
        if match[1]:
            edges.add((parent, coord))
        else:
            direct.add(coord)
            parent = coord
    check(home, 'pypi', coordinates, direct=direct, edges=edges)
    yield home

    for home in sorted(CASES.glob('uv-interactions-*-contract')):
        tree = command(uv, 'tree', '--no-config', '--offline', '--frozen', '--universal',
                       '--all-groups', '--no-python-downloads', '--color', 'never',
                       '--project', home / 'input', UV_PYTHON_DOWNLOADS='never')
        lines = tree.splitlines()
        if not lines or lines[0] != 'benchmark-app v0.1.0':
            raise ValueError(f'{home.name}: unexpected uv root {lines[:1]}')
        direct, edges, coordinates = set(), set(), set()
        parent = None
        for line in lines[1:]:
            match = re.fullmatch(r'([│ ]{4})?[├└]── ([\w-]+) v(\S+)(?: \((?:extra|group): [^()]+\))?', line)
            if not match:
                raise ValueError(f'{home.name}: unexpected uv tree entry {line!r}')
            indent, name, version = match.groups()
            coord = name, version
            coordinates.add(coord)
            if indent:
                if not parent:
                    raise ValueError(f'{home.name}: missing uv parent for {line!r}')
                edges.add((parent, coord))
            else:
                direct.add(coord)
                parent = coord
        check(home, 'pypi', coordinates, direct=direct, edges=edges)
        yield home


def verify_npm():
    files = {}
    for home in sorted(CASES.iterdir()):
        paths = [p for p in (home / 'input').rglob('*.json')
                 if p.name in {'npm-shrinkwrap.json', 'package-lock.json'}]
        if paths and any(p['ecosystem'] == 'npm' for p in read(home / 'expected.json')['populations']):
            files[home] = sorted(paths)
    npm = Path(command('npm', 'root', '-g').strip()) / 'npm'
    parsed = json.loads(command('node', ROOT / 'tools/read_npm.cjs', npm,
                                *(p for paths in files.values() for p in paths)))
    for home, paths in files.items():
        coords, edges, direct, scopes = set(), set(), set(), set()
        for path in paths:
            nodes = parsed[str(path)]
            targets = {dest['location'] for node in nodes for dest in node['dependencies']}
            packages = {n['location']: (n['name'], n['version'] or None) for n in nodes
                        if n['location'] and ('node_modules' in Path(n['location']).parts or n['location'] in targets)}
            coords.update(packages.values())
            for node in nodes:
                for edge in node['dependencies']:
                    target = edge['location']
                    if target in packages:
                        if node['location'] in packages:
                            edges.add((packages[node['location']], packages[target]))
                        elif not node['location']:
                            direct.add(packages[target])
                            scopes.add((packages[target], edge['type']))
        check(home, 'npm', coords, direct=direct, edges=edges, scopes=scopes)
        yield home


if __name__ == '__main__':
    for name, reader in [('go', verify_go), ('bundler', verify_bundler), ('npm', verify_npm), ('uv', verify_uv)]:
        cases = set(reader())
        if not cases:
            raise ValueError(f'No {name} cases checked')
        print(f'{name}: {len(cases)} contracts')
