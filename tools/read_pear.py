"""Read installed package records from a supplied PEAR registry tree."""
import re


RECORD_LIMIT = 8192
MAX_DEPTH = 32
VALUE_HEADER = re.compile(rb'([sa]):([0-9]{1,4}):')


def read_record(path):
    with path.open('rb') as stream:
        data = stream.read(RECORD_LIMIT + 1)
    if len(data) > RECORD_LIMIT:
        raise ValueError(f'{path}: oversized PEAR registry record')

    offset = 0

    def consume(token):
        nonlocal offset
        if not data.startswith(token, offset):
            raise ValueError(f'{path}: expected {token!r} at byte {offset}')
        offset += len(token)

    def value(depth):
        nonlocal offset
        if depth > MAX_DEPTH:
            raise ValueError(f'{path}: PEAR registry array nesting exceeds {MAX_DEPTH}')
        header = VALUE_HEADER.match(data, offset)
        if not header:
            raise ValueError(f'{path}: expected a PHP string or array at byte {offset}')
        kind, length = header[1], int(header[2])
        offset = header.end()
        if kind == b's':
            consume(b'"')
            start = offset
            offset += length
            consume(b'";')
            return data[start:start + length].decode('utf-8')

        consume(b'{')
        fields = {}
        for _ in range(length):
            key = value(depth + 1)
            if not isinstance(key, str) or key in fields:
                raise ValueError(f'{path}: expected a unique string array key')
            fields[key] = value(depth + 1)
        consume(b'}')
        return fields

    record = value(0)
    if offset != len(data) or not isinstance(record, dict):
        raise ValueError(f'{path}: expected exactly one serialized PEAR array')
    return record


def text_field(fields, key, path):
    content = fields.get(key) if isinstance(fields, dict) else None
    if not isinstance(content, str) or not content:
        raise ValueError(f'{path}: missing PEAR {key} string')
    return content


def required_package(record, path):
    dependencies = record.get('dependencies', {})
    required = dependencies.get('required', {}) if isinstance(dependencies, dict) else None
    if not isinstance(required, dict):
        raise ValueError(f'{path}: unsupported PEAR dependency map')
    return required.get('package')


def pear_graph(input_directory):
    root = input_directory.resolve()
    coordinates, rejected = set(), set()
    for registry in sorted(root.rglob('.registry')):
        if not registry.is_dir():
            continue
        for directory in (registry, *sorted(registry.glob('.channel.*'))):
            if not directory.is_dir():
                continue
            if not directory.resolve().is_relative_to(root):
                raise ValueError(f'{directory}: PEAR registry escapes the input directory')
            for path in sorted(directory.iterdir()):
                installed = path.suffix == '.reg'
                if path.name.startswith('.') or not (installed or path.name.endswith('.reg.bak')):
                    continue
                if not path.is_file() or not path.resolve().is_relative_to(root):
                    raise ValueError(f'{path}: expected a local PEAR registry file')
                record = read_record(path)
                name = text_field(record, 'name', path)
                channel = text_field(record, 'channel', path).lower()
                channel_dir = '.registry' if channel == 'pear.php.net' else '.channel.' + channel.replace('/', '_')
                if directory.name != channel_dir:
                    raise ValueError(f'{path}: PEAR channel disagrees with its registry directory')
                version = record.get('version')
                coordinate = (name, text_field(version, 'release', path))
                if installed:
                    coordinates.add(coordinate)
                    if 'api' in version:
                        rejected.add((name, text_field(version, 'api', path)))
                    package = required_package(record, path)
                    if package is not None:
                        rejected.add((text_field(package, 'name', path), text_field(package, 'min', path)))
                else:
                    rejected.add(coordinate)
    return coordinates, set(), set(), rejected - coordinates
