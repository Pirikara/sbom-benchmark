"""Project literal PDM lock records and their uniquely matching dependencies."""
import tomllib

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version


def pdm_origin(record):
    if 'git' in record:
        if 'url' in record or not record['git'] or not record.get('revision'):
            raise ValueError(f'unsupported Git origin for {record["name"]}')
        origin = ('vcs', record['git'], record['revision'])
        return (*origin, record['subdirectory']) if record.get('subdirectory') else origin
    if 'url' in record:
        if not record['url'] or record.get('subdirectory'):
            raise ValueError(f'unsupported archive origin for {record["name"]}')
        return 'download_url', record['url'], None
    return None


def pdm_graph(path):
    with path.open('rb') as stream:
        lock = tomllib.load(stream)
    if lock.get('metadata', {}).get('lock_version') != '4.5.0':
        raise ValueError(f'{path}: unsupported PDM lock version')

    packages, origins = {}, set()
    for record in lock['package']:
        name = canonicalize_name(record['name'], validate=True)
        version = record['version']
        Version(version)
        coordinate = name, version
        if coordinate in packages:
            raise ValueError(f'{path}: repeated PDM coordinate {coordinate}')
        packages[coordinate] = record.get('dependencies', [])
        origin = pdm_origin(record)
        if origin is not None:
            origins.add((coordinate, origin))

    edges = set()
    for coordinate, dependencies in packages.items():
        for declaration in dependencies:
            dependency = Requirement(declaration)
            if dependency.url or dependency.marker or dependency.extras:
                raise ValueError(f'{path}: unsupported PDM dependency {declaration!r}')
            name = canonicalize_name(dependency.name)
            matches = [target for target in packages
                       if target[0] == name and dependency.specifier.contains(target[1], prereleases=True)]
            if len(matches) != 1:
                raise ValueError(f'{path}: expected one locked target for {declaration!r} from {coordinate}')
            edges.add((coordinate, matches[0]))
    return set(packages), edges, origins
