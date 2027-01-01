"""Check the raw NuGet lock structures that can establish package origins."""

import json
from urllib.parse import urlsplit


def _unique_fields(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError('duplicate NuGet JSON member')
    return value


def _object(value, path, *, required=(), optional=()):
    if not isinstance(value, dict):
        raise ValueError(f'{path}: expected a NuGet JSON object')
    required, optional = set(required), set(optional)
    if required - value.keys() or value.keys() - required - optional:
        raise ValueError(f'{path}: unsupported NuGet fields {sorted(value)}')
    return value


def _map(value, path):
    if not isinstance(value, dict) or any(not key.strip() for key in value):
        raise ValueError(f'{path}: expected a NuGet JSON map')
    return value


def _text(value, path):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{path}: expected NuGet metadata text')


def _local_path(value, path):
    _text(value, path)
    if ':' in value or value.startswith(('//', '\\\\')):
        raise ValueError(f'{path}: expected a local NuGet metadata path')


def _text_map(value, path):
    for item in _map(value, path).values():
        _text(item, path)


def _packages_lock(doc, path):
    _object(doc, path, required=('version', 'dependencies'))
    if type(doc['version']) is not int or doc['version'] not in {1, 2}:
        raise ValueError(f'{path}: unsupported packages lock version')
    for packages in _map(doc['dependencies'], path).values():
        for name, row in _map(packages, path).items():
            label = f'{path}: {name}'
            fields = _object(row, label, required=('type',),
                             optional=('requested', 'resolved', 'contentHash', 'dependencies'))
            if fields['type'] not in ('Direct', 'Transitive', 'Project'):
                raise ValueError(f'{label}: unsupported packages lock type')
            if 'dependencies' in fields:
                _text_map(fields['dependencies'], label)
            for key in fields.keys() & {'requested', 'resolved', 'contentHash'}:
                _text(fields[key], label)


def _asset_libraries(libraries, path):
    for identity, row in _map(libraries, path).items():
        label = f'{path}: {identity}'
        fields = _object(row, label, required=('type',), optional=('path', 'sha512', 'files', 'msbuildProject'))
        if fields['type'] not in ('package', 'project'):
            raise ValueError(f'{label}: unsupported assets library type')
        if 'path' in fields:
            _local_path(fields['path'], label)
        if 'msbuildProject' in fields:
            _local_path(fields['msbuildProject'], label)
        if 'sha512' in fields:
            _text(fields['sha512'], label)
        if 'files' in fields:
            if not isinstance(fields['files'], list):
                raise ValueError(f'{label}: expected a NuGet files list')
            for name in fields['files']:
                _local_path(name, label)


def _asset_project(value, path):
    project = _object(value, path, required=('version', 'frameworks'), optional=('restore',))
    _text(project['version'], path)
    restore = _object(project.get('restore', {}), path, optional=('sources',))
    # Feed entries describe restore candidates only. They contain no package binding.
    for source, record in _map(restore.get('sources', {}), path).items():
        url = urlsplit(source)
        if url.scheme not in {'http', 'https'} or not url.hostname:
            raise ValueError(f'{path}: unsupported NuGet restore source')
        _object(record, path)
    for framework in _map(project['frameworks'], path).values():
        _object(framework, path, optional=('dependencies',))
        for row in _map(framework.get('dependencies', {}), path).values():
            _object(row, path, required=('target', 'version'))
            _text(row['target'], path)
            _text(row['version'], path)


def _assets_file(doc, path):
    _object(doc, path, required=('version', 'targets', 'libraries', 'projectFileDependencyGroups',
                                 'packageFolders', 'project'))
    if type(doc['version']) is not int or doc['version'] != 3:
        raise ValueError(f'{path}: unsupported NuGet assets version')
    _asset_libraries(doc['libraries'], path)
    _asset_project(doc['project'], path)
    for folder, row in _map(doc['packageFolders'], path).items():
        _local_path(folder, path)
        _object(row, path)
    for group in _map(doc['projectFileDependencyGroups'], path).values():
        if not isinstance(group, list):
            raise ValueError(f'{path}: expected a NuGet dependency group list')
        for specification in group:
            _text(specification, path)
    for target in _map(doc['targets'], path).values():
        for identity, row in _map(target, path).items():
            label = f'{path}: {identity}'
            fields = _object(row, label, required=('type',), optional=('dependencies', 'compile', 'runtime'))
            if fields['type'] not in ('project', 'package'):
                raise ValueError(f'{label}: unsupported assets target type')
            if 'dependencies' in fields:
                _text_map(fields['dependencies'], label)
            for key in fields.keys() & {'compile', 'runtime'}:
                for asset, data in _map(fields[key], label).items():
                    _local_path(asset, label)
                    _object(data, label)


def nuget_lock_origins(path):
    """Prove absence of package origin records in the supported restore metadata."""
    doc = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=_unique_fields)
    if path.name == 'packages.lock.json':
        _packages_lock(doc, path)
    elif path.name == 'project.assets.json':
        _assets_file(doc, path)
    else:
        raise ValueError(f'{path}: unsupported NuGet restore metadata')
    return set()
