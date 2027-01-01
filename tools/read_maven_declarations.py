"""Read literal dependency declarations from the authored Maven and sbt inputs."""
import json
import re
import xml.etree.ElementTree as ET


_MAVEN_NAMESPACE = '{http://maven.apache.org/POM/4.0.0}'
_VERSION = r'[0-9][A-Za-z0-9_.+-]*'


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
