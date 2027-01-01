"""Read literal dependency declarations from the authored Maven and sbt inputs."""
import json
import re
import xml.etree.ElementTree as ET

if __package__:
    from .read_maven_exclusions import coordinate, read_pom, single
else:
    from read_maven_exclusions import coordinate, read_pom, single


_MAVEN_NAMESPACE = '{http://maven.apache.org/POM/4.0.0}'
_VERSION = r'[0-9][A-Za-z0-9_.+-]*'
_POM_FIELDS = {
    'modelVersion', 'parent', 'groupId', 'artifactId', 'version', 'packaging', 'name', 'description', 'url',
    'properties', 'dependencies', 'dependencyManagement', 'repositories', 'pluginRepositories',
    'distributionManagement', 'scm',
}
_DEPENDENCY_FIELDS = {
    'groupId', 'artifactId', 'version', 'type', 'classifier', 'scope', 'systemPath', 'exclusions', 'optional',
}


def _check_fields(node, names, path):
    tags = {child.tag for child in node}
    if len(tags) != len(node) or tags - {_MAVEN_NAMESPACE + name for name in names}:
        raise ValueError(f'{path}: ambiguous or unsupported fields in {node.tag}')


def _pom_for_graph(path):
    pom = read_pom(path)
    _check_fields(pom, _POM_FIELDS, path)
    management = single(pom, 'dependencyManagement')
    if management is not None:
        _check_fields(management, {'dependencies'}, path)
    for model in (pom, management):
        if model is None:
            continue
        dependencies = single(model, 'dependencies')
        for dependency in dependencies if dependencies is not None else ():
            if dependency.tag != _MAVEN_NAMESPACE + 'dependency':
                raise ValueError(f'{path}: unsupported Maven dependency record {dependency.tag}')
            _check_fields(dependency, _DEPENDENCY_FIELDS, path)
    return pom


def maven_declared_graph(directory, project_targets):
    """Return package-to-package declarations and explicit origins in a POM-only target.

    project_targets maps supplied application POMs to the direct coordinates already
    read by the offline ModelBuilder or the static local-declaration reader.
    """
    project_targets = {path.resolve(): targets for path, targets in project_targets.items()}
    coordinates = set().union(*project_targets.values())
    edges, origins = set(), set()
    models = {}
    for path in sorted(directory.resolve().rglob('*')):
        if not path.is_file():
            continue
        if path.name != 'pom.xml' and path.suffix != '.pom':
            raise ValueError(f'{path}: expected a POM-only Maven target')
        models[path] = _pom_for_graph(path)
    if not models or project_targets.keys() - models.keys():
        raise ValueError(f'{directory}: missing Maven declaration models')

    for path, pom in models.items():
        owner = coordinate(pom, inherited=single(pom, 'parent'))
        if owner not in coordinates:
            continue
        if path in project_targets:
            edges.update((owner, target) for target in project_targets[path])
        elif single(pom, 'parent') is not None or single(pom, 'dependencies') is not None:
            raise ValueError(f'{path}: no dependency model for in-scope package {owner}')

        # Project repositories are candidates. For an in-scope artifact POM, leave
        # any publication or SCM declarations to a reader that can interpret them.
        if single(pom, 'distributionManagement') is not None or single(pom, 'scm') is not None:
            origins = None
    return edges, origins


def maven_requirements(path):
    pom = ET.parse(path).getroot()
    ns = _MAVEN_NAMESPACE
    if pom.tag != ns + 'project' or any(pom.find(ns + field) is not None for field in ('parent', 'properties')):
        raise ValueError(f'{path}: expected a standalone Maven requirements POM without property definitions')

    coordinates = set()
    for dependency in pom.findall(f'{ns}dependencies/{ns}dependency'):
        group, artifact, requirement = (
            dependency.findtext(ns + field, '').strip() for field in ('groupId', 'artifactId', 'version')
        )
        if not all(re.fullmatch(r'[A-Za-z0-9_.-]+', part) for part in (group, artifact)):
            raise ValueError(f'{path}: expected literal Maven dependency coordinates')
        if re.fullmatch(_VERSION, requirement):
            version = requirement
        elif re.fullmatch(rf'\[{_VERSION}\]', requirement):
            version = requirement[1:-1]
        elif (re.fullmatch(r'\$\{[A-Za-z0-9_.-]+\}', requirement)
              or re.fullmatch(rf'[\[(](?:{_VERSION})?,(?:{_VERSION})?[\])]', requirement)):
            version = None
        else:
            raise ValueError(f'{path}: unsupported Maven version requirement {requirement!r}')
        coordinates.add((f'{group}:{artifact}', version))
    return coordinates


def sbt_graph(path):
    lock = json.loads(path.read_text())
    if (not isinstance(lock, dict) or lock.keys() - {'lockVersion', 'timestamp', 'configurations', 'dependencies'}
            or type(lock.get('lockVersion')) is not int or lock['lockVersion'] != 1
            or not isinstance(lock.get('dependencies'), list)):
        raise ValueError(f'{path}: unsupported sbt lock layout')

    coordinates = set()
    for entry in lock['dependencies']:
        if (not isinstance(entry, dict)
                or entry.keys() - {'org', 'name', 'version', 'configurations', 'artifacts'}
                or not isinstance(entry.get('artifacts'), list)):
            raise ValueError(f'{path}: unsupported sbt dependency entry')
        group, artifact, version = (entry.get(field) for field in ('org', 'name', 'version'))
        if not all(isinstance(value, str) and value for value in (group, artifact, version)):
            raise ValueError(f'{path}: incomplete sbt dependency identity')
        if any(not isinstance(item, dict) or item.keys() - {'name', 'hash'} for item in entry['artifacts']):
            raise ValueError(f'{path}: unsupported sbt artifact entry')
        # Artifact classifiers and configurations are not separate modules.
        coordinates.add((f'{group}:{artifact}', version))

    # These records supply neither package relationships nor repository locators.
    return coordinates, set(), set()
