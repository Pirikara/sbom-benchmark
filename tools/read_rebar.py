"""Read the limited Erlang term layouts used by the authored Rebar locks."""
from pathlib import PurePosixPath
import re
from urllib.parse import urlsplit


_TOKEN = re.compile(
    r'(?P<gap>\s+|%[^\n]*)|(?P<binary><<\s*"[^"\\\x00-\x1f]*"\s*>>)'
    r'|(?P<string>"[^"\\\x00-\x1f]*")|(?P<number>[0-9]+)'
    r'|(?P<atom>pkg_hash_ext|pkg_hash|pkg|git_subdir|git|ref)\b|[{}\[\],.]|(?P<unsupported>.)',
)


def _terms(path):
    tokens = iter(match for match in _TOKEN.finditer(path.read_text()) if match.lastgroup != 'gap')

    def value(token, depth=0):
        if token is None or depth > 6:
            raise ValueError(f'{path}: incomplete or deeply nested Rebar term')
        kind, literal = token.lastgroup, token.group()
        if kind == 'binary':
            return literal.split('"')[1].encode()
        if kind == 'string':
            return literal
        if kind == 'number':
            return int(literal)
        if kind == 'atom':
            return literal
        if literal not in ('{', '['):
            raise ValueError(f'{path}: unsupported Rebar token {literal!r}')

        end = '}' if literal == '{' else ']'
        items = []
        current = next(tokens, None)
        if current is not None and current.group() == end:
            return () if end == '}' else items
        while True:
            items.append(value(current, depth + 1))
            separator = next(tokens, None)
            if separator is not None and separator.group() == end:
                return tuple(items) if end == '}' else items
            if separator is None or separator.group() != ',':
                raise ValueError(f'{path}: expected a delimiter in Rebar term')
            current = next(tokens, None)

    terms = []
    for token in tokens:
        terms.append(value(token))
        period = next(tokens, None)
        if period is None or period.group() != '.':
            raise ValueError(f'{path}: expected a period after Rebar term')
    return terms


def rebar_graph(path):
    terms = _terms(path)
    if (not terms or len(terms) > 2 or not isinstance(terms[0], tuple) or len(terms[0]) != 2
            or terms[0][0] not in ('"1.1.0"', '"1.2.0"') or not isinstance(terms[0][1], list)):
        raise ValueError(f'{path}: unsupported Rebar lock format')
    fmt, records = terms[0]
    if len(terms) == 2:
        attributes = terms[1]
        if (not isinstance(attributes, list) or any(
                not isinstance(attr, tuple) or len(attr) != 2 or attr[0] not in ('pkg_hash', 'pkg_hash_ext')
                or not isinstance(attr[1], list) or any(
                    not isinstance(row, tuple) or len(row) != 2 or not all(isinstance(part, bytes) for part in row)
                    for row in attr[1])
                for attr in attributes)):
            raise ValueError(f'{path}: unsupported Rebar lock attributes')

    coordinates, origins, names = set(), set(), set()
    for record in records:
        match record:
            case (bytes() as alias, tuple() as source, int()):
                if not alias or alias in names:
                    raise ValueError(f'{path}: empty or duplicate Rebar application alias')
                names.add(alias)
            case _:
                raise ValueError(f'{path}: unsupported Rebar lock record')
        match source:
            case ('pkg', bytes() as name, bytes() as version) if name and version:
                coordinates.add((name.decode(), version.decode()))
            case ('git' | 'git_subdir', str() as url, ('ref', str() as revision), *parts):
                if ((source[0] == 'git' and parts) or
                        (source[0] == 'git_subdir' and (fmt != '"1.2.0"' or len(parts) != 1))
                        or not url.startswith('"') or not revision.startswith('"')):
                    raise ValueError(f'{path}: unsupported Rebar Git lock')
                url, revision = url[1:-1], revision[1:-1]
                parsed = urlsplit(url)
                if (parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username is not None
                        or '?' in url or '#' in url or any(c.isspace() for c in url)
                        or not re.fullmatch(r'[0-9a-fA-F]{40}', revision)):
                    raise ValueError(f'{path}: unsupported Rebar Git URL or commit')
                origin = ('vcs', url, revision)
                if parts:
                    subdirectory, = parts
                    if not isinstance(subdirectory, str) or not subdirectory.startswith('"'):
                        raise ValueError(f'{path}: expected a Rebar Git subdirectory string')
                    subdirectory = subdirectory[1:-1]
                    relative = PurePosixPath(subdirectory)
                    if (subdirectory == '.' or relative.is_absolute() or '..' in relative.parts
                            or str(relative) != subdirectory or re.search(r'[\\:?#]', subdirectory)):
                        raise ValueError(f'{path}: unsupported Rebar Git subdirectory')
                    origin = (*origin, subdirectory)
                coordinate = alias.decode(), None
                coordinates.add(coordinate)
                origins.add((coordinate, origin))
            case _:
                raise ValueError(f'{path}: unsupported Rebar lock source')

    # Lock depth gives no parent identity.
    return coordinates, set(), origins
