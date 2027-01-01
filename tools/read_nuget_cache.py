"""Read recorded package identities and origins from a supplied NuGet cache."""
import json
import re
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET


PACKAGE_ID = re.compile(r'[a-z0-9_][a-z0-9_.-]*')
VERSION = re.compile(r'(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}(?:\.[1-9][0-9]*)?'
                     r'(?:-[a-z0-9-]+(?:\.[a-z0-9-]+)*)?')
NUSPEC_NAMESPACES = ('', '{http://schemas.microsoft.com/packaging/2013/05/nuspec.xsd}')


def unique_fields(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError('duplicate NuGet cache marker field')
    return record


def recorded_source(marker, metadata):
    if (not isinstance(metadata, dict) or type(metadata.get('version')) is not int
            or metadata['version'] not in {1, 2}
            or not isinstance(metadata.get('contentHash'), str) or not metadata['contentHash'].strip()):
        raise ValueError(f'{marker}: unsupported NuGet cache marker')
    if metadata['version'] == 1:
        if 'source' in metadata:
            raise ValueError(f'{marker}: NuGet cache metadata v1 must omit its source')
        return None

    source = metadata.get('source')
    if not isinstance(source, str) or re.search(r'[\s\x00-\x1f\x7f\\?#]|%(?![0-9a-fA-F]{2})', source):
        raise ValueError(f'{marker}: expected a clean HTTP(S) source')
    try:
        url = urlsplit(source)
        host, port = url.hostname, url.port
    except ValueError as exc:
        raise ValueError(f'{marker}: expected a clean HTTP(S) source') from exc
    if (url.scheme not in {'http', 'https'} or not host or port == 0 or '%' in url.netloc
            or url.username is not None or url.password is not None):
        raise ValueError(f'{marker}: expected a clean HTTP(S) source')
    return source


def check_nuspec(path, name, version):
    if path.resolve() != path or not path.is_file():
        raise ValueError(f'{path}: expected the extracted NuGet nuspec')
    document = ET.parse(path).getroot()
    namespace = next((ns for ns in NUSPEC_NAMESPACES if document.tag == ns + 'package'), None)
    if namespace is None:
        raise ValueError(f'{path}: unsupported NuGet nuspec root')
    metadata = document.findall(namespace + 'metadata')
    if len(metadata) != 1:
        raise ValueError(f'{path}: expected one NuGet metadata element')
    ids = metadata[0].findall(namespace + 'id')
    versions = metadata[0].findall(namespace + 'version')
    if (len(ids) != 1 or len(versions) != 1 or len(ids[0]) or len(versions[0])
            or (ids[0].text or '').strip().lower() != name
            or (versions[0].text or '').strip().lower() != version):
        raise ValueError(f'{path}: NuGet nuspec identity differs from the cache path')


def nuget_cache_graph(root):
    prefix = root.resolve() / '.nuget/packages'
    if prefix.resolve() != prefix or not prefix.is_dir():
        raise ValueError(f'{prefix}: expected a local NuGet cache prefix')
    coordinates, origins = set(), set()
    for marker in sorted(prefix.glob('*/*/.nupkg.metadata')):
        name, version, _ = marker.relative_to(prefix).parts
        if (not PACKAGE_ID.fullmatch(name) or not VERSION.fullmatch(version)
                or marker.resolve() != marker or not marker.is_file()):
            raise ValueError(f'{marker}: expected a normalized NuGet package cache path')
        check_nuspec(marker.with_name(f'{name}.nuspec'), name, version)
        metadata = json.loads(marker.read_text(encoding='utf-8'), object_pairs_hook=unique_fields)
        coordinate = name, version
        coordinates.add(coordinate)
        source = recorded_source(marker, metadata)
        if source is not None:
            origins.add((coordinate, ('declared_registry', source, None)))
    return coordinates, origins
