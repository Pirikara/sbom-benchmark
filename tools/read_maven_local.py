"""Read the local declaration subset of the Maven interaction POMs."""
import re
import xml.etree.ElementTree as ET


_NS = '{http://maven.apache.org/POM/4.0.0}'
_PROPERTY = re.compile(r'\$\{([A-Za-z0-9_.-]+)\}')
_VERSION = re.compile(r'[0-9][A-Za-z0-9_.+-]*')
_IDENTIFIER = re.compile(r'[A-Za-z0-9_.-]+')
_SCOPES = {'compile', 'runtime', 'test', 'provided'}


def _fields(node, parent, allowed=None):
    if node.tag != _NS + parent or node.attrib or (node.text or '').strip():
        raise ValueError(f'unsupported Maven {parent} element')
    fields = {}
    for child in node:
        name = child.tag.removeprefix(_NS)
        if (child.tag != _NS + name or (allowed is not None and name not in allowed)
                or name in fields or (child.tail or '').strip()):
            raise ValueError(f'ambiguous or unsupported Maven {parent} field {child.tag}')
        fields[name] = child
    return fields


def _text(fields, name, default=''):
    field = fields.get(name)
    if field is None:
        return default
    if len(field) or field.attrib:
        raise ValueError(f'expected a literal Maven {name} field')
    return (field.text or '').strip()


def _version(text, properties):
    seen = set()
    while match := _PROPERTY.fullmatch(text):
        key = match[1]
        if key in seen:
            raise ValueError(f'cyclic Maven version property {key}')
        seen.add(key)
        text = properties.get(key, '')
    if not text:
        return None
    if not _VERSION.fullmatch(text):
        raise ValueError(f'unsupported Maven version declaration {text!r}')
    return text


def _declarations(node, properties):
    if node is None:
        return []
    if node.tag != _NS + 'dependencies' or node.attrib or (node.text or '').strip():
        raise ValueError('unsupported Maven dependencies element')
    declarations, names = [], set()
    for dependency in node:
        fields = _fields(dependency, 'dependency', {'groupId', 'artifactId', 'version', 'type', 'scope'})
        group, artifact = _text(fields, 'groupId'), _text(fields, 'artifactId')
        if not _IDENTIFIER.fullmatch(group) or not _IDENTIFIER.fullmatch(artifact):
            raise ValueError('expected literal Maven dependency identifiers')
        name = f'{group}:{artifact}'
        if name in names or (dependency.tail or '').strip():
            raise ValueError(f'duplicate or ambiguous Maven dependency {name}')
        names.add(name)
        kind, scope = _text(fields, 'type', 'jar'), _text(fields, 'scope', None)
        if (kind, scope) != ('pom', 'import') and (kind != 'jar' or scope not in _SCOPES | {None}):
            raise ValueError(f'unsupported Maven dependency type or scope for {name}')
        pin = _text(fields, 'version')
        version = _version(pin, properties) if 'version' in fields else None
        if 'version' in fields and not pin:
            raise ValueError(f'empty Maven version declaration for {name}')
        declarations.append((name, kind, scope, version, 'version' in fields))
    return declarations


def maven_local_declarations(path):
    """Return (requires_external_model, local direct coordinate/scope rows)."""
    project = _fields(ET.parse(path).getroot(), 'project', {
        'modelVersion', 'parent', 'groupId', 'artifactId', 'version',
        'properties', 'dependencyManagement', 'dependencies',
    })
    if _text(project, 'modelVersion') != '4.0.0':
        raise ValueError(f'{path}: unsupported Maven model version')

    incomplete = 'parent' in project
    if incomplete:
        parent = _fields(project['parent'], 'parent', {'groupId', 'artifactId', 'version', 'relativePath'})
        if _text(parent, 'relativePath', None) != '' or not all(
                _IDENTIFIER.fullmatch(_text(parent, field)) for field in ('groupId', 'artifactId', 'version')):
            raise ValueError(f'{path}: expected an external Maven parent with an empty relativePath')

    properties = {}
    if 'properties' in project:
        entries = _fields(project['properties'], 'properties')
        properties = {name: _text(entries, name) for name in entries}
    management = {}
    if 'dependencyManagement' in project:
        fields = _fields(project['dependencyManagement'], 'dependencyManagement', {'dependencies'})
        for name, kind, scope, version, _ in _declarations(fields.get('dependencies'), properties):
            if (kind, scope) == ('pom', 'import'):
                if version is None:
                    raise ValueError(f'{path}: expected a concrete Maven BOM import version')
                incomplete = True
            else:
                management[name] = version, scope

    scopes = set()
    for name, kind, scope, version, has_version in _declarations(project.get('dependencies'), properties):
        if kind != 'jar':
            raise ValueError(f'{path}: unsupported direct Maven dependency type for {name}')
        managed_version, managed_scope = management.get(name, (None, None))
        coordinates = name, version if has_version else managed_version
        scopes.add((coordinates, 'maven', scope or managed_scope or 'compile'))
    return incomplete, scopes
