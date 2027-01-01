"""Project literal Conan graph locks and candidate lists without resolving them."""
import json
import re


RECIPE_REFERENCE = re.compile(
    r'([A-Za-z0-9_.+-]+)/([A-Za-z0-9_.+-]+)'
    r'(?:@[A-Za-z0-9_.+-]+/[A-Za-z0-9_.+-]+)?'
    r'(?:#[A-Za-z0-9_.+-]+(?:%[0-9]+(?:\.[0-9]+)?)?)?'
)


def recipe_coordinate(reference):
    match = RECIPE_REFERENCE.fullmatch(reference) if isinstance(reference, str) else None
    if match is None:
        raise ValueError(f'unsupported Conan recipe reference {reference!r}')
    return match.groups()


def locked_graph(nodes):
    packages = {}
    for node_id, node in nodes.items():
        if 'ref' in node:
            packages[node_id] = recipe_coordinate(node['ref'])
        elif not node.get('path'):
            raise ValueError(f'Conan graph node {node_id} lacks a recipe reference or local path')

    edges = set()
    for node_id, node in nodes.items():
        requires = node.get('requires', [])
        if not isinstance(requires, list) or any(not isinstance(target, str) for target in requires):
            raise ValueError(f'expected a list of Conan graph node IDs for {node_id}')
        for target in requires:
            if target not in nodes:
                raise ValueError(f'unknown Conan graph node {target} required by {node_id}')
            if node_id in packages and target in packages:
                edges.add((packages[node_id], packages[target]))
    return set(packages.values()), edges


def conan_graph(path):
    lock = json.loads(path.read_text())
    if lock.get('version') == '0.4':
        coordinates, edges = locked_graph(lock['graph_lock']['nodes'])
        return coordinates, edges, set()
    if lock.get('version') != '0.5':
        raise ValueError(f'{path}: unsupported Conan lock version {lock.get("version")!r}')

    # These lists record candidate releases, without a dependency graph.
    coordinates = set()
    for section in ('requires', 'build_requires', 'python_requires'):
        candidates = lock.get(section, [])
        if not isinstance(candidates, list):
            raise ValueError(f'{path}: expected a Conan candidate list for {section}')
        coordinates.update(recipe_coordinate(reference) for reference in candidates)
    return coordinates, set(), set()
