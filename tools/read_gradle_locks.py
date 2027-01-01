"""Read the configuration-scoped records of standalone Gradle lock targets."""

import re


_UNIFIED = ('gradle.lockfile', 'buildscript-gradle.lockfile')
_MODULE = re.compile(r'([\w.-]+):([\w.-]+):([\w.+-]+)', re.ASCII)
_CONFIGURATION = re.compile(r'[\w.-]+', re.ASCII)


def _coordinate(value, path):
    module = _MODULE.fullmatch(value)
    if not module:
        raise ValueError(f'{path}: unsupported Gradle coordinate {value!r}')
    group, artifact, version = module.groups()
    return f'{group}:{artifact}', version


def _unified_records(path):
    rows, empty = {}, set()
    for line in path.read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        module, separator, names = line.partition('=')
        configurations = set(names.split(',')) if names else set()
        if not separator or any(not _CONFIGURATION.fullmatch(name) for name in configurations):
            raise ValueError(f'{path}: invalid Gradle configuration list')
        if module == 'empty':
            empty.update(configurations)
            continue
        coord = _coordinate(module, path)
        if coord in rows or not configurations:
            raise ValueError(f'{path}: invalid or duplicate module record')
        rows[coord] = configurations
    populated = set().union(*rows.values())
    if empty & populated:
        raise ValueError(f'{path}: invalid empty configurations')
    return rows, empty | populated


def gradle_lock_graph(home):
    inputs = home / 'input'
    legacy = set(inputs.rglob('gradle/dependency-locks/*.lockfile'))
    unified = {path for name in _UNIFIED for path in inputs.rglob(name)} - legacy
    if {path for path in inputs.rglob('*') if path.is_file()} - (legacy | unified):
        raise ValueError(f'{home.name}: expected a standalone Gradle lock target')

    claimed, records = {}, {}
    for path in sorted(unified):
        records[path.relative_to(home).as_posix()], claimed[path] = _unified_records(path)
    for path in sorted(legacy):
        config = path.stem
        name = 'gradle.lockfile'
        if config.startswith('buildscript-'):
            name = 'buildscript-gradle.lockfile'
            config = config.removeprefix('buildscript-')
        if not _CONFIGURATION.fullmatch(config):
            raise ValueError(f'{path}: invalid legacy Gradle configuration')
        # An explicit empty configuration also owns its lock state.
        if config not in claimed.get(path.parents[2] / name, ()):
            records[path.relative_to(home).as_posix()] = {
                _coordinate(line, path): {config} for line in path.read_text().splitlines()
                if line.strip() and not line.lstrip().startswith('#')
            }
    if not legacy and not any(claimed.values()):
        raise ValueError(f'{home.name}: no Gradle configuration lock state')

    # Both supported formats encode module membership only. These sets concern
    # explicit data in the submitted locks, irrespective of Gradle's resolved graph.
    return records, set(), set()
