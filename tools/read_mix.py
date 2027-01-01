"""Read the literal Hex and Git tuple layouts used in authored Mix locks."""
import re
from typing import NamedTuple


TOKEN = re.compile(r'\s*(%\{|:[A-Za-z_][A-Za-z0-9_]*|"[^"\\\r\n]*"|[A-Za-z_][A-Za-z0-9_]*|[{}\[\]:,])')


class Package(NamedTuple):
    coordinate: tuple[str, str | None]
    repository: str | None
    dependencies: list
    origin: tuple | None


class MixLock:
    def __init__(self, text):
        self.text = text
        self.offset = 0
        self.advance()

    def advance(self):
        match = TOKEN.match(self.text, self.offset)
        if match is None:
            if self.text[self.offset:].strip():
                raise ValueError(f'unsupported Mix token at offset {self.offset}')
            self.token = None
        else:
            self.token = match[1]
            self.offset = match.end()

    def take(self, expected=None):
        token = self.token
        if token is None or (expected is not None and token != expected):
            raise ValueError(f'expected {expected or "a Mix token"}, got {token!r}')
        self.advance()
        return token

    def string(self):
        token = self.take()
        if not token.startswith('"') or token == '""' or '#{' in token:
            raise ValueError(f'expected a nonempty literal Mix string, got {token!r}')
        return token[1:-1]

    def atom(self):
        token = self.take()
        if not token.startswith(':') or token == ':':
            raise ValueError(f'expected a Mix atom, got {token!r}')
        return token[1:]

    def boolean(self):
        token = self.take()
        if token not in {'true', 'false'}:
            raise ValueError(f'expected a Mix boolean, got {token!r}')
        return token == 'true'

    def items(self, closing, read_item):
        items = []
        while self.token != closing:
            items.append(read_item())
            if self.token != closing:
                self.take(',')
        self.take(closing)
        return items

    def options(self, readers):
        self.take('[')

        def option():
            key = self.take()
            if key not in readers:
                raise ValueError(f'unsupported Mix option {key!r}')
            self.take(':')
            return key, readers[key]()

        pairs = self.items(']', option)
        options = dict(pairs)
        if len(options) != len(pairs):
            raise ValueError('duplicate Mix option')
        return options

    def dependency(self):
        self.take('{')
        app = self.atom()
        self.take(',')
        self.string()  # Constraints do not select a different lock entry.
        self.take(',')
        options = self.options({'hex': self.atom, 'repo': self.string, 'optional': self.boolean})
        self.take('}')
        return app, options

    def package(self):
        app = self.string()
        self.take(':')
        self.take('{')
        kind = self.atom()
        self.take(',')
        if kind == 'hex':
            name = self.atom()
            self.take(',')
            version = self.string()
            self.take(',')
            self.string()  # Inner checksum.
            self.take(',')
            self.take('[')
            self.items(']', self.atom)  # Build managers.
            self.take(',')
            self.take('[')
            dependencies = self.items(']', self.dependency)
            self.take(',')
            repository = self.string()
            self.take(',')
            if self.token == 'nil':
                self.take('nil')
            else:
                self.string()  # Outer checksum.
            package = Package((name, version), repository, dependencies, None)
        elif kind == 'git':
            url = self.string()
            self.take(',')
            revision = self.string()
            self.take(',')
            options = self.options({'branch': self.string, 'subdir': self.string})
            origin = ('vcs', url, revision)
            if 'subdir' in options:
                origin += (options['subdir'],)
            package = Package((app, None), None, [], origin)
        else:
            raise ValueError(f'unsupported Mix lock record :{kind}')
        self.take('}')
        return app, package

    def packages(self):
        self.take('%{')
        pairs = self.items('}', self.package)
        packages = dict(pairs)
        if len(packages) != len(pairs) or self.token is not None:
            raise ValueError('duplicate Mix application or trailing lock data')
        return packages


def mix_graph(path):
    packages = MixLock(path.read_text()).packages()
    coordinates = {package.coordinate for package in packages.values()}
    origins = {(package.coordinate, package.origin) for package in packages.values() if package.origin is not None}
    edges = set()
    for package in packages.values():
        for app, options in package.dependencies:
            target = packages.get(app)
            if target is None and options.get('optional'):
                continue
            if target is None:
                raise ValueError(f'{path}: missing Mix dependency {app}')
            if target.coordinate[0] != options.get('hex', app) or (
                'repo' in options and target.repository != options['repo']
            ):
                raise ValueError(f'{path}: inconsistent Mix dependency {app}')
            edges.add((package.coordinate, target.coordinate))
    return coordinates, edges, origins
