"""Decode the recorded image inventories offline. Never execute observation commands."""
import json
import re


def _string(value):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f'invalid inventory field {value!r}')
    return value


def _object(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError('duplicate JSON field in inventory')
    return fields


def _json_pairs(ecosystem, output):
    rows = json.loads(output, object_pairs_hook=_object)
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError('expected a JSON array of records')
    for row in rows:
        if ecosystem == 'composer':
            root = _string(row['root']['name'])
            for name, package in row['versions'].items():
                if not isinstance(package, dict):
                    raise ValueError('invalid Composer package')
                if name == root or ('pretty_version' not in package and package.get('provided')):
                    continue
                version = _string(package['pretty_version'])
                yield _string(name), re.sub(r'^v(?=[0-9])', '', version)
        elif (ecosystem == 'npm' and row.get('location') == '' and row.get('pkgid') == 'lib@'
              and 'name' not in row and 'version' not in row):
            continue  # The global installation directory itself.
        else:
            name = _string(row['name'])
            if ecosystem == 'pypi':
                name = re.sub(r'[-_.]+', '-', name.lower())
            yield name, _string(row['version'])


def _text_pairs(ecosystem, output, apk_info):
    for number, line in enumerate(output.splitlines(), 1):
        if apk_info:
            # The recorded Alpine versions have a numeric start and optional release.
            match = re.fullmatch(r'(\S+)-([0-9][a-zA-Z0-9._+~]*(?:-r[0-9]+)?)', line)
            if not match:
                raise ValueError(f'unrecognized apk info line {number}')
            yield match.groups()
            continue
        fields = line.split('\t')
        if len(fields) != {'deb': 4, 'r': 3, 'apk': 2}[ecosystem]:
            raise ValueError(f'unexpected column count on line {number}')
        name, version = map(_string, fields[:2])
        if ecosystem == 'deb':
            status = fields[3]
            if not re.fullmatch(r'[uihrp][ncHUFWTi][ R]', status):
                raise ValueError(f'invalid dpkg status on line {number}')
            if status != 'ii ':
                continue
        yield name, version


# Identify each observation by its format and invocation, including interpreter scope.
_PYTHON = ['-c', 'import importlib.metadata as m,json; print(json.dumps([{"name":d.metadata["Name"],"version":d.version} for d in m.distributions()]))']
_METHODS = {
    'dpkg.tsv': ('deb', 'dpkg-query', ['-W', '-f=${Package}\t${Version}\t${Architecture}\t${db:Status-Abbrev}\n']),
    'apk.txt': ('apk', 'apk', ['--no-network', 'info', '-v']),
    'apk.tsv': ('apk', '/usr/bin/python', ['-I', '-c',
        r'import pathlib; records=pathlib.Path("/usr/lib/apk/db/installed").read_text().strip().split("\n\n"); '
        r'print("\n".join(sorted(next(x[2:] for x in r.splitlines() if x.startswith("P:"))+"\t"+next(x[2:] for x in r.splitlines() if x.startswith("V:")) for r in records)))']),
    'python.json': ('pypi', 'python', _PYTHON),
    'python-system.json': ('pypi', '/usr/bin/python3', _PYTHON),
    'python-venv.json': ('pypi', '/opt/venv/bin/python', _PYTHON),
    'npm.json': ('npm', 'npm', ['query', '--global', '*', '--json']),
    'gem.json': ('gem', 'ruby', ['-rrubygems', '-rjson', '-e',
        'puts JSON.pretty_generate(Gem::Specification.map { |s| {name:s.name,version:s.version.to_s,platform:s.platform.to_s,default_gem:s.default_gem?} })']),
    'r.tsv': ('r', 'Rscript', ['--vanilla', '-e',
        r'x <- installed.packages(); write.table(x[,c("Package","Version","LibPath")],row.names=FALSE,col.names=FALSE,quote=FALSE,sep="\t")']),
    'composer.json': ('composer', 'php', ['-r',
        r'Phar::loadPhar("/usr/bin/composer", "composer.phar"); require "phar://composer.phar/vendor/autoload.php"; '
        r'echo json_encode(Composer\InstalledVersions::getAllRawData(), JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES);']),
}


def verify(home, populations, methods):
    remaining = {'evidence/' + name for name in _METHODS} & methods.keys()
    for pop in populations:
        context = f"{home.name} {pop['id']} {pop['evidence']}"
        if len(pop['evidence']) != 1 or pop['evidence'][0] not in remaining:
            raise ValueError(f'{context}: expected one distinct inventory observation')
        path, = pop['evidence']
        remaining.remove(path)
        name = path.split('/')[-1]
        ecosystem, command, args = _METHODS[name]
        if name in {'python-system.json', 'python-venv.json'} and pop['id'] != name[:-5] + '-installed':
            raise ValueError(f'{context}: interpreter scope differs from evidence')
        if (pop['lifecycle'] != 'installed' or pop['ecosystem'] != ecosystem or
                methods[path] != {'entrypoint': command, 'arguments': args}):
            raise ValueError(f'{context}: inventory scope or observation command differs')
        try:
            output = (home / path).read_text(encoding='utf-8')
            pairs = (_json_pairs(ecosystem, output) if name.endswith('.json')
                     else _text_pairs(ecosystem, output, name == 'apk.txt'))
            observed = set(pairs)
        except (KeyError, AttributeError, TypeError, ValueError) as exc:
            raise ValueError(f'{context}: invalid inventory evidence ({exc})') from exc
        expected = {(p['name'], p['version']) for p in pop['packages']}
        if observed != expected:
            raise ValueError(f'{context}: evidence-only {sorted(observed - expected)!r}, '
                             f'expected-only {sorted(expected - observed, key=repr)!r}')
    if remaining:
        raise ValueError(f'{home.name}: unused inventory evidence {sorted(remaining)}')
