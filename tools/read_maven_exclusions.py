"""Read literal Maven management candidates backed by local fixture POMs."""
import re
import xml.etree.ElementTree as ET


NS = '{http://maven.apache.org/POM/4.0.0}'


def single(parent, name):
    elements = parent.findall(NS + name)
    if len(elements) > 1:
        raise ValueError(f'ambiguous Maven field {name}')
    return elements[0] if elements else None


def value(parent, name):
    element = single(parent, name)
    if element is None:
        return ''
    if element.attrib or len(element):
        raise ValueError(f'expected literal Maven field {name}')
    return (element.text or '').strip()


def coordinate(element, *, inherited=None):
    group, artifact, version = (value(element, key) for key in ('groupId', 'artifactId', 'version'))
    if inherited is not None:
        group = group or value(inherited, 'groupId')
        version = version or value(inherited, 'version')
    if (not re.fullmatch(r'[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*', group)
            or not re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_.-]*', artifact)
            or not re.fullmatch(r'[0-9][A-Za-z0-9_.+-]*', version)):
        raise ValueError('expected a literal Maven group, artifact and version')
    return f'{group}:{artifact}', version


def read_pom(path):
    if not path.is_file() or path.resolve() != path:
        raise ValueError(f'{path}: unavailable local Maven POM')
    pom = ET.parse(path).getroot()
    if pom.tag != NS + 'project' or single(pom, 'profiles') is not None:
        raise ValueError(f'{path}: unsupported Maven POM')
    return pom


def managed(pom):
    management = single(pom, 'dependencyManagement')
    dependencies = single(management, 'dependencies') if management is not None else None
    imports, candidates = set(), set()
    declared = set()
    for dependency in dependencies if dependencies is not None else ():
        if dependency.tag != NS + 'dependency' or single(dependency, 'classifier') is not None:
            raise ValueError('unsupported Maven management declaration')
        entry = coordinate(dependency)
        kind, scope = value(dependency, 'type'), value(dependency, 'scope')
        key = entry[0], kind or 'jar'
        if key in declared:
            raise ValueError(f'duplicate Maven management declaration for {entry[0]}')
        declared.add(key)
        if kind == 'pom' and scope == 'import':
            imports.add(entry)
        elif kind in {'', 'jar'} and scope != 'import':
            candidates.add(entry)
        else:
            raise ValueError(f'unsupported Maven management type or scope for {entry[0]}')
    return imports, candidates


def local_model(path, identity):
    pom = read_pom(path)
    if coordinate(pom) != identity:
        raise ValueError(f'{path}: local Maven POM identity does not match {identity}')
    if value(pom, 'packaging') != 'pom' or single(pom, 'parent') is not None:
        raise ValueError(f'{path}: expected a standalone local Maven model')
    imports, candidates = managed(pom)
    if imports:
        raise ValueError(f'{path}: nested Maven BOM imports are outside the local fixture scope')
    return candidates | {identity}


def maven_local_exclusions(pom_path, coordinates):
    pom_path = pom_path.resolve()
    pom = read_pom(pom_path)
    imports, candidates = managed(pom)
    parent = single(pom, 'parent')
    if parent is not None:
        app = pom_path.parent
        if imports or (app.parent.name, app.name) != ('input', 'app') or value(parent, 'relativePath') != '../pom.xml':
            raise ValueError(f'{pom_path}: expected the relative fixture parent')
        candidates.update(local_model(app.parent / 'pom.xml', coordinate(parent)))
    elif imports:
        repositories = single(pom, 'repositories')
        local = repositories.findall(NS + 'repository') if repositories is not None else []
        if len(local) != 1 or (value(local[0], 'id'), value(local[0], 'url')) != (
            'fixture', 'file://${project.basedir}/repo',
        ):
            raise ValueError(f'{pom_path}: expected the local fixture BOM repository')
        repo = pom_path.parent / 'repo'
        for identity in sorted(imports):
            name, version = identity
            group, artifact = name.split(':')
            bom_path = repo.joinpath(*group.split('.'), artifact, version, f'{artifact}-{version}.pom')
            candidates.update(local_model(bom_path, identity))
    else:
        raise ValueError(f'{pom_path}: expected a local Maven parent or BOM import')

    # Effective direct declarations are supplied by the Maven ModelBuilder.
    return candidates - coordinates
