"""Read Shards v1/v2 lock metadata without resolving repositories."""
import re
from urllib.parse import urlsplit

import yaml


def shards_graph(path):
    # BaseLoader retains the exact text of version and revision scalars.
    lock = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
    if (not isinstance(lock, dict) or lock.keys() != {'version', 'shards'}
            or lock['version'] not in ('1.0', '2.0') or not isinstance(lock['shards'], dict)):
        raise ValueError(f'{path}: unsupported Shards lock shape')

    coordinates, origins = set(), set()
    for name, entry in lock['shards'].items():
        if (not name or not isinstance(entry, dict)
                or not all(isinstance(value, str) and value.strip() for value in entry.values())):
            raise ValueError(f'{path}: invalid Shards record for {name!r}')
        if entry.keys() == {'path', 'version'}:
            coordinates.add((name, entry['version']))
            continue

        if lock['version'] == '1.0' and entry.keys() == {'git', 'commit'}:
            version, revision = None, entry['commit']
        elif entry.keys() == {'git', 'version'}:
            version = entry['version']
            revision = None
            if '+git.commit.' in version:
                release, _, revision = version.partition('+git.commit.')
                if lock['version'] != '2.0' or not release:
                    raise ValueError(f'{path}: unsupported Shards Git version for {name}')
        else:
            raise ValueError(f'{path}: unsupported Shards source for {name}')

        url = entry['git']
        parsed = urlsplit(url)
        if parsed.scheme not in ('http', 'https', 'git', 'ssh') or not parsed.hostname:
            raise ValueError(f'{path}: expected a remote Git URL for {name}')
        if revision is not None and not re.fullmatch(r'[0-9a-fA-F]{40}', revision):
            raise ValueError(f'{path}: invalid Shards Git revision for {name}')

        coordinate = (name, version)
        coordinates.add(coordinate)
        origins.add((coordinate, ('vcs', url, revision)))

    # These lock formats serialize package pins with no dependency links.
    return coordinates, set(), origins
