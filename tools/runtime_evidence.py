"""Locate a recorded literal in the supported static runtime declaration formats."""
import re
import tomllib
import xml.etree.ElementTree as ET

import yaml


def resolve(document, pointer):
    """Return the selected value and decoded final key, preserving empty keys."""
    if not re.fullmatch(r'(?:/(?:[^~]|~[01])*)+', pointer):
        raise ValueError('invalid JSON pointer')
    value = document
    for part in pointer.split('/')[1:]:
        key = part.replace('~1', '/').replace('~0', '~')
        if isinstance(value, list):
            if not re.fullmatch('0|[1-9][0-9]*', key):
                raise ValueError('invalid array index')
            value = value[int(key)]
        elif isinstance(value, dict):
            value = value[key]
        else:
            raise ValueError('pointer descends through a scalar')
    return value, key


def _maven_value(text, selector):
    # Only the plugin/execution paths in the runtime contract. No Maven evaluation.
    pom = ET.fromstring(text)
    for element in pom.iter():
        element.tag = element.tag.split('}')[-1]
    element = pom
    parts = iter(selector[1:].split('/'))
    for tag in parts:
        if not re.fullmatch(r'[a-zA-Z][\w.-]*', tag):
            raise ValueError('invalid Maven element')
        element = element.find(tag)
        if element is None:
            raise ValueError('missing Maven element')
        if tag in {'plugins', 'executions'}:
            index = next(parts, '')
            element, _ = resolve(element.findall(tag[:-1]), '/' + index)
    value = element.text or ''
    prop = re.fullmatch(r'\$\{([\w.-]+)\}', value)
    if prop:
        value = pom.findtext('properties/' + prop[1])
    return value


def _capture(pattern, line):
    match = re.fullmatch(pattern, line)
    if not match:
        raise ValueError('unexpected declaration syntax')
    return match[1]


def _go_directives(text):
    directives = {}
    for line in text.splitlines():
        fields = line.partition('//')[0].split()
        if not fields or fields[0] not in {'go', 'toolchain'}:
            continue
        key = fields[0]
        if key in directives:
            raise ValueError(f'duplicate {key} directive')
        if len(fields) != 2:
            raise ValueError(f'invalid {key} directive')
        directives[key] = fields[1]
    return directives


def _field(path, selector, name, load_json):
    filename = path.name
    if path.suffix == '.json' or filename in {'.fvmrc', 'Pipfile.lock', 'composer.lock', 'devbox.lock', 'renv.lock'}:
        document = load_json(path)
    else:
        text = path.read_text(encoding='utf-8')
        if filename == 'pom.xml':
            return _maven_value(text, selector)
        if filename in {'go.mod', 'go.work'}:
            document = _go_directives(text)
            if selector == '/toolchain':
                return _capture(r'go(.+)', document['toolchain'])
        elif path.suffix == '.gemspec':
            versions = re.findall(r"""^\s*\w+\.required_ruby_version\s*=\s*['"]([^'"]+)['"]\s*$""", text, re.M)
            if len(versions) != 1:
                raise ValueError('expected a literal Ruby requirement')
            document = {'required_ruby_version': versions[0]}
        elif path.suffix in {'.yml', '.yaml'} or filename == 'pubspec.lock':
            document = yaml.safe_load(text)
        elif path.suffix == '.toml' or filename in {'Pipfile', '.prototools', 'mise.lock', 'pdm.lock', 'poetry.lock', 'uv.lock'}:
            document = tomllib.loads(text)
        else:
            raise ValueError('unsupported runtime declaration format')

    value, key = resolve(document, selector)
    if not isinstance(value, str):
        raise ValueError('expected a literal string field')
    if filename == 'pnpm-lock.yaml':
        return _capture(r'runtime:(.+)', value)
    if filename == 'devbox.json':
        return _capture(re.escape(name) + r'@(.+)', value)
    if filename == 'stack.yaml' and key == 'compiler':
        return _capture(r'ghc-(.+)', value)
    if path.suffix in {'.yml', '.yaml'} and key == 'uses':
        return _capture(r'dtolnay/rust-toolchain@(.+)', value)
    return value


# Each expression captures just the version, so unrelated text cannot supply it.
_LINE_PATTERNS = {
    '.sdkmanrc': r'java=(\S+)',
    '.npmrc': r'use-node-version="([^"]+)"',
    'gradle-daemon-jvm.properties': r'toolchainVersion=(\S+)',
    'Package.swift': r'// swift-tools-version:\s*(\S+)',
    'release': r'METEOR@(\S+)',
    'ProjectVersion.txt': r'm_EditorVersion:\s*(\S+)',
    'runtime.txt': r'python-(\S+)',
}
_VERSION_ALIASES = {
    '.nvmrc': 'node', '.n-node-version': 'node', '.golang-version': 'go',
    '.jdk-version': 'java', '.luaversion': 'lua', '.exenv-version': 'elixir',
}


def _line_values(path, index, name):
    lines = path.read_text(encoding='utf-8').splitlines()
    line = lines[index].strip()
    if path.name in _LINE_PATTERNS:
        return [_capture(_LINE_PATTERNS[path.name], line)]
    if path.name == '.tool-versions':
        tool, *values = line.split()
        return values if name == {'nodejs': 'node'}.get(tool, tool) else []
    if path.name == 'setup.cfg' and line.startswith('python_requires'):
        values = [_capture(r'python_requires\s*=\s*(.*)', line)]
        for following in lines[index+1:]:
            if not following.startswith((' ', '\t')):
                break
            values.append(following.strip())
        return [' '.join(v for v in values if v)]
    if path.suffix == '.py' and line == '# /// script':
        end = lines.index('# ///', index+1)
        block = lines[index+1:end]
        if not all(row == '#' or row.startswith('# ') for row in block):
            raise ValueError('invalid script metadata')
        return [tomllib.loads('\n'.join(row[2:] for row in block))['requires-python']]
    if path.name in {'Gemfile', 'Gemfile.lock'}:
        pattern = (r"ruby '([^']+)', engine: '([^']+)', engine_version: '([^']+)'"
                   if path.name == 'Gemfile' else r'ruby (\S+) \((\S+) ([^ )]+)\)')
        match = re.fullmatch(pattern, line)
        if match:
            return [{'ruby': match[1], match[2]: match[3]}[name]]
    if path.name == f'.{name}-version' or _VERSION_ALIASES.get(path.name) == name:
        return [line]
    raise ValueError('unsupported line declaration')


def verify(path, record, load_json):
    selector, name = record['selector'], record['name']
    try:
        if selector == 'filename':
            values = [_capture(r'\.python3-(.+)\.pkg', path.name)]
        elif selector.startswith('line:'):
            values = _line_values(path, int(selector[5:])-1, name)
        else:
            values = [_field(path, selector, name, load_json)]
        if record['value'] not in values:
            raise ValueError(f"expected {record['value']!r}, found {values!r}")
    except (IndexError, KeyError, TypeError, ValueError, ET.ParseError, yaml.YAMLError) as exc:
        raise ValueError(f"{record['input']} {selector}: runtime evidence mismatch ({exc})") from exc
