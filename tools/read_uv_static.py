"""Project package declarations from lock-only uv metadata."""

import tomllib
from urllib.parse import urlsplit

from packaging.utils import canonicalize_name
from packaging.version import Version


def uv_static_origin(path, source):
    if not isinstance(source, dict) or len(source) != 1:
        raise ValueError(f'{path}: expected one uv package source')
    kind, url = next(iter(source.items()))
    if kind not in {'registry', 'url'} or not isinstance(url, str):
        raise ValueError(f'{path}: unsupported uv package source kind {kind!r}')
    locator = urlsplit(url)
    if locator.scheme not in {'http', 'https'} or not locator.hostname or locator.fragment:
        raise ValueError(f'{path}: unsupported uv package URL')
    return ('declared_registry' if kind == 'registry' else 'download_url'), url, None


def uv_static_version(path, version):
    if not isinstance(version, str):
        raise ValueError(f'{path}: expected a uv package version string')
    Version(version)
    return version


def uv_static_name(path, record):
    name = record.get('name')
    if not isinstance(name, str):
        raise ValueError(f'{path}: expected a uv package name')
    return canonicalize_name(name, validate=True)


def uv_static_graph(path):
    with path.open('rb') as stream:
        lock = tomllib.load(stream)
    if (type(lock.get('version')) is not int or lock['version'] != 1
            or not lock.keys() <= {'version', 'revision', 'requires-python',
                                   'resolution-markers', 'package'}
            or not isinstance(lock.get('package'), list)):
        raise ValueError(f'{path}: unsupported lock-only uv format')

    packages, packages_by_name = {}, {}
    for record in lock['package']:
        if (not isinstance(record, dict)
                or not record.keys() <= {'name', 'version', 'source', 'dependencies',
                                         'resolution-markers', 'sdist', 'wheels'}):
            raise ValueError(f'{path}: unsupported uv package record')
        name = uv_static_name(path, record)
        coordinate = name, uv_static_version(path, record.get('version'))
        origin = uv_static_origin(path, record.get('source'))
        key = coordinate, origin
        if key in packages:
            raise ValueError(f'{path}: duplicate uv package record {coordinate}')
        dependencies = record.get('dependencies', [])
        if not isinstance(dependencies, list):
            raise ValueError(f'{path}: expected a uv dependency list for {coordinate}')
        packages[key] = dependencies
        packages_by_name.setdefault(name, set()).add(key)

    edges = set()
    for (coordinate, _), dependencies in packages.items():
        for dependency in dependencies:
            if (not isinstance(dependency, dict)
                    or not dependency.keys() <= {'name', 'version', 'source', 'marker', 'extra'}):
                raise ValueError(f'{path}: unsupported uv dependency from {coordinate}')
            name = uv_static_name(path, dependency)
            candidates = packages_by_name.get(name, set())
            # uv requires both selectors when the name appears more than once,
            # including forks whose markers are disjoint.
            if len(candidates) > 1 and not {'version', 'source'} <= dependency.keys():
                raise ValueError(f'{path}: ambiguous uv dependency {name!r} from {coordinate}')
            if 'version' in dependency:
                version = uv_static_version(path, dependency['version'])
                candidates = {key for key in candidates if key[0][1] == version}
            if 'source' in dependency:
                origin = uv_static_origin(path, dependency['source'])
                candidates = {key for key in candidates if key[1] == origin}
            if len(candidates) != 1:
                raise ValueError(f'{path}: expected one locked target of {name!r} from {coordinate}')
            (target, _), = candidates
            edges.add((coordinate, target))
    return {coordinate for coordinate, _ in packages}, edges, set(packages)
