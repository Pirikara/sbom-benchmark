"""Read static Python dependency declarations and their scopes from pyproject.toml."""
import tomllib

from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name

if __package__:
    from .read_requirements import direct_origin, requirement_coordinate
else:
    from read_requirements import direct_origin, requirement_coordinate


def named_lists(path, table):
    if not isinstance(table, dict):
        raise ValueError(f'{path}: expected a TOML table of dependency lists')
    normalized = {}
    for label, entries in table.items():
        name = canonicalize_name(label, validate=True)
        if name in normalized:
            raise ValueError(f'{path}: duplicate normalized dependency label {name!r}')
        if not isinstance(entries, list):
            raise ValueError(f'{path}: expected a dependency list for {label!r}')
        normalized[name] = entries
    return normalized


def group_declarations(path, table):
    groups = named_lists(path, table)
    active, expanded = set(), {}

    def expand(name):
        if name in active:
            raise ValueError(f'{path}: cyclic dependency group include {name!r}')
        if name in expanded:
            return expanded[name]
        if name not in groups:
            raise ValueError(f'{path}: unknown included dependency group {name!r}')

        active.add(name)
        declarations = set()
        for entry in groups[name]:
            if isinstance(entry, str):
                declarations.add(entry)
            elif (isinstance(entry, dict) and set(entry) == {'include-group'}
                  and isinstance(entry['include-group'], str)):
                declarations.update(expand(canonicalize_name(entry['include-group'], validate=True)))
            else:
                raise ValueError(f'{path}: unsupported entry in dependency group {name!r}')
        active.remove(name)
        # The corpus compares membership sets, independent of include multiplicity.
        expanded[name] = declarations
        return declarations

    return {name: expand(name) for name in groups}


def read_declaration(path, declaration):
    if not isinstance(declaration, str):
        raise ValueError(f'{path}: expected a string requirement declaration')
    try:
        requirement = Requirement(declaration)
    except InvalidRequirement as error:
        raise ValueError(f'{path}: invalid Python requirement declaration') from error

    return requirement_coordinate(requirement), requirement.url


def pyproject_graph(path):
    document = tomllib.loads(path.read_text(encoding='utf-8'))
    project, build = document.get('project', {}), document.get('build-system', {})
    if not isinstance(project, dict) or not isinstance(build, dict):
        raise ValueError(f'{path}: expected project and build-system tables')
    dynamic = project.get('dynamic', [])
    if not isinstance(dynamic, list) or any(field in dynamic for field in ('dependencies', 'optional-dependencies')):
        raise ValueError(f'{path}: expected static project dependency declarations')
    base, build_requires = project.get('dependencies', []), build.get('requires', [])
    if not isinstance(base, list) or not isinstance(build_requires, list):
        raise ValueError(f'{path}: expected arrays of dependency declarations')

    supplemental = named_lists(path, project.get('optional-dependencies', {}))
    groups = group_declarations(path, document.get('dependency-groups', {}))
    declarations = [('base', '', base)]
    declarations.extend(('extra', label, entries) for label, entries in supplemental.items())
    declarations.extend(('group', label, entries) for label, entries in groups.items())

    scopes, origins = set(), set()
    for scope, label, entries in declarations:
        for entry in entries:
            coordinate, url = read_declaration(path, entry)
            scopes.add((coordinate, scope, label))
            if url:
                origins.add((coordinate, direct_origin(url)))

    coordinates = {coordinate for coordinate, _, _ in scopes}
    names = {name for name, _ in coordinates}
    build_coordinates = {read_declaration(path, entry)[0] for entry in build_requires}
    forbidden = {(name, version) for name, version in build_coordinates
                 if version is not None and name not in names}
    return coordinates, scopes, origins, forbidden
