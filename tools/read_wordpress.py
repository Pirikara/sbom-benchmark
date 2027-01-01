"""Read plugin inventory and dependency slugs from a supplied WordPress tree."""
import re


PLUGIN_HEADER = re.compile(
    rb'^(?:[ \t]*<\?(?:php)?)?[ \t/*#@]*(Plugin Name|Version|Requires Plugins):([^\n]*)',
    re.IGNORECASE | re.MULTILINE,
)
PLUGIN_SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')


def plugin_headers(path):
    # WordPress reads at most the first 8 KiB and recognizes one field per line.
    with path.open('rb') as stream:
        prefix = stream.read(8192).replace(b'\r', b'\n')
    headers = {}
    for key, value in PLUGIN_HEADER.findall(prefix):
        value = re.split(rb'\*/|\?>', value, maxsplit=1)[0].strip()
        headers.setdefault(key.lower(), value.decode('utf-8'))
    return headers


def wordpress_graph(path):
    root = path/'wp-content/plugins'
    if root.resolve() != path.resolve()/'wp-content/plugins':
        raise ValueError(f'{root}: expected a local plugin directory')

    directories = [root]
    directories.extend(entry for entry in root.iterdir()
                       if not entry.name.startswith('.') and not entry.is_symlink() and entry.is_dir())
    coordinates, requirements = {}, {}
    for directory in directories:
        for plugin in directory.glob('*.php'):
            if plugin.name.startswith('.') or plugin.is_symlink() or not plugin.is_file():
                continue
            headers = plugin_headers(plugin)
            name = headers.get(b'plugin name')
            if not name:
                continue
            slug = plugin.stem if directory == root else directory.name
            if plugin == root/'hello.php':
                slug = 'hello-dolly'
            if slug in coordinates:
                raise ValueError(f'{plugin}: more than one plugin for slug {slug!r}')
            coordinates[slug] = name, headers.get(b'version') or None
            required = (item.strip() for item in headers.get(b'requires plugins', '').split(','))
            requirements[slug] = {item for item in required if PLUGIN_SLUG.fullmatch(item)}

    edges = set()
    for slug, required in requirements.items():
        for dependency in required:
            if dependency not in coordinates:
                raise ValueError(f'{root}: {slug!r} requires missing plugin {dependency!r}')
            edges.add((coordinates[slug], coordinates[dependency]))
    return set(coordinates.values()), edges, set()
