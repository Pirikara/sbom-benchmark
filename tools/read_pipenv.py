"""Read the authored Pipfile.lock records without evaluating markers."""
import json
from urllib.parse import urlsplit

from packaging.utils import canonicalize_name
from packaging.version import Version


def _http_url(value, path):
    if not isinstance(value, str) or any(char.isspace() for char in value):
        raise ValueError(f'{path}: invalid Pipenv source URL')
    url = urlsplit(value)
    if (url.scheme not in ('http', 'https') or not url.hostname
            or url.username is not None or '?' in value or '#' in value):
        raise ValueError(f'{path}: unsupported Pipenv source URL')
    return value


def pipenv_graph(path):
    lock = json.loads(path.read_text())
    if not isinstance(lock, dict) or lock.keys() - {'_meta', 'default', 'develop'}:
        raise ValueError(f'{path}: unsupported Pipenv lock sections')
    metadata = lock.get('_meta')
    if not isinstance(metadata, dict) or metadata.get('pipfile-spec') != 6:
        raise ValueError(f'{path}: expected a Pipenv spec 6 lock')

    sources = {}
    for source in metadata.get('sources', []):
        name = source['name']
        if not isinstance(name, str) or not name or name in sources:
            raise ValueError(f'{path}: invalid or duplicate Pipenv index name')
        sources[name] = source['url']

    coordinates, origins = set(), set()
    for group in ('default', 'develop'):
        entries = lock.get(group)
        if not isinstance(entries, dict):
            raise ValueError(f'{path}: expected a Pipenv {group} package table')
        for name, entry in entries.items():
            if (not isinstance(entry, dict) or entry.keys() - {
                    'version', 'hashes', 'markers', 'extras', 'index', 'git', 'ref', 'file'}):
                raise ValueError(f'{path}: unsupported Pipenv locked entry for {name}')
            if len(entry.keys() & {'git', 'file', 'index'}) > 1 or ('ref' in entry and 'git' not in entry):
                raise ValueError(f'{path}: ambiguous Pipenv source for {name}')
            pin = entry.get('version')
            if 'version' not in entry and ('git' in entry or 'file' in entry):
                version = None
            elif isinstance(pin, str) and pin.startswith('=='):
                version = pin[2:]
                Version(version)
            else:
                raise ValueError(f'{path}: expected an exact Pipenv pin for {name}')

            coordinate = canonicalize_name(name, validate=True), version
            coordinates.add(coordinate)
            if 'git' in entry:
                url, ref = entry['git'], entry.get('ref')
                if not isinstance(url, str) or (ref is not None and (not isinstance(ref, str) or not ref)):
                    raise ValueError(f'{path}: invalid Pipenv Git source for {name}')
                origins.add((coordinate, ('vcs', _http_url(url.removeprefix('git+'), path), ref)))
            elif 'file' in entry:
                origins.add((coordinate, ('download_url', _http_url(entry['file'], path), None)))
            elif 'index' in entry:
                index = entry['index']
                if not isinstance(index, str) or index not in sources:
                    raise ValueError(f'{path}: unknown Pipenv index for {name}')
                origins.add((coordinate, ('declared_registry', _http_url(sources[index], path), None)))

    return coordinates, set(), origins
