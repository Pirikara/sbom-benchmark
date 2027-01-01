"""Read installed npm manifest identities and explicit illustrative exclusions."""
import json
import re


NAME = r'(?:@[A-Za-z0-9_.-]+/)?[A-Za-z0-9_.-]+'
VERSION = r'[0-9]+(?:\.[0-9]+){2}(?:-[A-Za-z0-9.-]+)?(?:\+[A-Za-z0-9.-]+)?'
EXAMPLE = re.compile(rf'({NAME})@({VERSION}) is illustrative prose\.')


def npm_installed_graph(root):
    root = root.resolve()
    coordinates, readmes = set(), set()
    # Only package manifests in complete scoped or unscoped node_modules slots
    # belong to this authored project layout.
    for pattern in ('*/node_modules/[!@]*/package.json', '*/node_modules/@*/*/package.json'):
        for path in sorted(root.glob(pattern)):
            if path.resolve() != path or not path.is_file():
                raise ValueError(f'{path}: expected a regular npm manifest under {root}')
            manifest = json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(manifest, dict):
                raise ValueError(f'{path}: expected an npm manifest object')
            name, version = manifest.get('name'), manifest.get('version')
            if (not isinstance(name, str) or not isinstance(version, str)
                    or not re.fullmatch(NAME, name) or not re.fullmatch(VERSION, version)):
                raise ValueError(f'{path}: expected a literal npm name and version')
            coordinates.add((name, version))
            readmes.add(root / path.relative_to(root).parts[0] / 'README.txt')

    examples = set()
    for path in sorted(readmes):
        if not path.exists():
            continue
        if path.resolve() != path or not path.is_file():
            raise ValueError(f'{path}: expected a regular README under {root}')
        for line in path.read_text(encoding='utf-8').splitlines():
            match = EXAMPLE.fullmatch(line.strip())
            if match:
                examples.add(match.groups())
    return coordinates, examples - coordinates
