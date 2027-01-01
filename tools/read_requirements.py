"""Read named Python requirements and local constraint evidence without resolving them."""
from pathlib import PurePosixPath
import re
import shlex
from urllib.parse import parse_qs, unquote, urlsplit

from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name


INCLUDE = re.compile(r'(-r|--requirement|-c|--constraint)(?:[ \t]+|=)(.+)')
COMMENT = re.compile(r'(^|\s+)#.*$')
CONSTRAINT_OPTIONS = {'-c', '--constraint'}


def requirement_lines(path):
    pending = []
    for raw in path.read_text(encoding='utf-8').splitlines():
        if raw.endswith('\\') and not raw.lstrip().startswith('#'):
            pending.append(raw[:-1])
            continue
        line = COMMENT.sub('', ''.join(pending) + raw).strip()
        pending.clear()
        if line:
            yield line
    if pending:
        raise ValueError(f'{path}: unterminated requirement continuation')


def direct_origin(url):
    git = url.startswith('git+')
    locator = urlsplit(url.removeprefix('git+') if git else url)
    if locator.scheme not in {'http', 'https'} or not locator.hostname:
        raise ValueError('unsupported direct requirement URL')
    clean = locator._replace(netloc=locator.netloc.rsplit('@', 1)[-1], query='', fragment='')
    if not git:
        return 'download_url', clean.geturl(), None

    repository, separator, revision = locator.path.rpartition('@')
    if separator:
        if not repository or not revision:
            raise ValueError('incomplete Git repository or revision')
        clean = clean._replace(path=repository)
    origin = ('vcs', clean.geturl(), unquote(revision) if separator else None)

    paths = parse_qs(locator.fragment, keep_blank_values=True).get('subdirectory', [])
    if not paths or paths == ['.']:
        return origin
    relative = PurePosixPath(paths[0])
    if (len(paths) != 1 or relative.is_absolute() or '..' in relative.parts
            or str(relative) != paths[0] or re.search(r'[\\:?#\x00\r\n]', paths[0])):
        raise ValueError('unsupported Git subdirectory')
    return *origin, paths[0]


def requirement_coordinate(requirement):
    specifiers = list(requirement.specifier)
    version = None
    if len(specifiers) == 1 and specifiers[0].operator == '==' and '*' not in specifiers[0].version:
        version = specifiers[0].version
    return canonicalize_name(requirement.name), version


def requirements_graph(path):
    root = path.resolve()
    entrypoints = sorted(root.glob('*-requirements.txt'))
    if (root / 'requirements.txt').exists():
        entrypoints.insert(0, root / 'requirements.txt')
    if not entrypoints:
        raise ValueError(f'{path}: expected a named requirements entrypoint')

    coordinates, origins, constraints = set(), set(), set()
    active, visited = set(), set()

    def visit(file, *, constrained=False):
        source = file.resolve()
        if not source.is_relative_to(root) or not source.is_file():
            raise ValueError(f'{file}: expected a local requirements file under {root}')
        key = (source, constrained)
        if key in active:
            raise ValueError(f'{file}: cyclic requirements include')
        if key in visited:
            return
        active.add(key)
        for line in requirement_lines(source):
            include = INCLUDE.fullmatch(line)
            if include:
                arguments = shlex.split(include[2])
                if (len(arguments) != 1 or PurePosixPath(arguments[0]).is_absolute()
                        or re.search(r'[\\:\x00]', arguments[0])):
                    raise ValueError(f'{file}: unsupported requirements include')
                constraint_file = include[1] in CONSTRAINT_OPTIONS
                if constrained and not constraint_file:
                    raise ValueError(f'{file}: unsupported requirement include in a constraint file')
                visit(file.parent / arguments[0], constrained=constraint_file)
                continue

            try:
                requirement = Requirement(line)
            except InvalidRequirement as error:
                raise ValueError(f'{file}: unsupported requirement declaration') from error
            coordinate = requirement_coordinate(requirement)
            if constrained:
                if coordinate[1] is not None:
                    constraints.add(coordinate)
                continue
            coordinates.add(coordinate)
            if requirement.url:
                origins.add((coordinate, direct_origin(requirement.url)))
        active.remove(key)
        visited.add(key)

    for entrypoint in entrypoints:
        visit(entrypoint)
    # This named file is also exclusion evidence in a corpus case without a -c directive.
    if (root / 'constraints.txt').exists():
        visit(root / 'constraints.txt', constrained=True)

    names = {name for name, _ in coordinates}
    return coordinates, set(), origins, {constraint for constraint in constraints if constraint[0] not in names}
