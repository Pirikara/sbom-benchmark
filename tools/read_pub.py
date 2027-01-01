"""Project the authored Pub lock layouts without resolving dependencies."""
from pathlib import PurePosixPath
import re
from urllib.parse import urlsplit

import yaml


def explicit_url(value, path):
    if not isinstance(value, str) or any(char.isspace() for char in value):
        raise ValueError(f'{path}: invalid Pub source URL')
    url = urlsplit(value)
    if (url.scheme not in ('https', 'http') or not url.hostname or url.username is not None
            or url.query or url.fragment):
        raise ValueError(f'{path}: unsupported Pub source URL')
    return value


def pub_graph(path):
    lock = yaml.safe_load(path.read_text())
    if not isinstance(lock, dict) or not isinstance(lock.get('packages'), dict):
        raise ValueError(f'{path}: expected a Pub package table')

    coordinates, origins = set(), set()
    for name, entry in lock['packages'].items():
        if (not isinstance(name, str) or not name or not isinstance(entry, dict)
                or not isinstance(entry.get('version'), str) or not entry['version']):
            raise ValueError(f'{path}: invalid Pub locked identity')
        coordinate = name, entry['version']
        coordinates.add(coordinate)
        source, description = entry.get('source'), entry.get('description')

        # Legacy hosted locks record a package name without a repository URL.
        if source == 'hosted' and description == name:
            continue
        if not isinstance(description, dict):
            raise ValueError(f'{path}: unsupported Pub description for {name}')

        if source == 'hosted':
            if description.get('name') != name or description.keys() - {'name', 'url', 'sha256'}:
                raise ValueError(f'{path}: unsupported hosted description for {name}')
            origins.add((coordinate, ('declared_registry', explicit_url(description.get('url'), path), None)))
        elif source == 'git':
            revision, subdirectory = description.get('resolved-ref'), description.get('path', '.')
            if (description.keys() - {'url', 'ref', 'resolved-ref', 'path'}
                    or not isinstance(revision, str) or not re.fullmatch(r'(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})', revision)
                    or not isinstance(subdirectory, str)):
                raise ValueError(f'{path}: unsupported Git description for {name}')
            relative = PurePosixPath(subdirectory)
            if (relative.is_absolute() or '..' in relative.parts or str(relative) != subdirectory
                    or re.search(r'[\\:?#\x00\r\n]', subdirectory)):
                raise ValueError(f'{path}: unsupported Git subdirectory for {name}')
            origin = ('vcs', explicit_url(description.get('url'), path), revision)
            origins.add((coordinate, origin if subdirectory == '.' else (*origin, subdirectory)))
        elif (source != 'path' or description.keys() - {'path', 'relative'}
              or not isinstance(description.get('path'), str) or not description['path']):
            raise ValueError(f'{path}: unsupported Pub source for {name}')

    # Direct/transitive labels and SDK constraints do not identify package edges.
    return coordinates, set(), origins
