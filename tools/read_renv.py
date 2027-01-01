"""Read explicitly recorded package identities and sources from an renv lock."""
import json


def literal(record, field):
    value = record.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'missing or invalid renv {field}')
    return value


def renv_graph(path):
    lock = json.loads(path.read_text())
    repositories = {}
    for repository in lock['R'].get('Repositories', []):
        name = literal(repository, 'Name')
        if name in repositories:
            raise ValueError(f'{path}: duplicate renv repository {name}')
        repositories[name] = literal(repository, 'URL')

    coordinates, origins = set(), set()
    for key, record in lock['Packages'].items():
        name, version = literal(record, 'Package'), literal(record, 'Version')
        if name != key:
            raise ValueError(f'{path}: renv key {key} differs from package name {name}')
        coordinate = name, version
        coordinates.add(coordinate)
        source = literal(record, 'Source')
        if source == 'Repository':
            repository = literal(record, 'Repository')
            if repository not in repositories:
                raise ValueError(f'{path}: unknown renv repository {repository} for {name}')
            origins.add((coordinate, ('declared_registry', repositories[repository], None)))
        elif source == 'Git' and record.get('RemoteType') == 'git':
            origins.add((coordinate, ('vcs', literal(record, 'RemoteUrl'), literal(record, 'RemoteSha'))))
        else:
            raise ValueError(f'{path}: unsupported renv source {source} for {name}')
    return coordinates, set(), origins
