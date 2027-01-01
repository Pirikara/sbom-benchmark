"""Independent package inventories for closed npm/pnpm lockfile populations."""

import json
import re
from urllib.parse import urlsplit

import yaml


_NAME = r"(?:@[a-z0-9][a-z0-9._-]*/)?[a-z0-9][a-z0-9._-]*"
_VERSION = r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?"
_COORDINATE = rf"{_NAME}@{_VERSION}"
_NAME_RE = re.compile(_NAME)
_VERSION_RE = re.compile(_VERSION)
_COORDINATE_RE = re.compile(rf"({_NAME})@({_VERSION})")
_PNPM_KEY_RE = re.compile(rf"({_COORDINATE})(?:\({_COORDINATE}\))*")
_NPM_LOCATION_RE = re.compile(rf"(?:node_modules/{_NAME}/)*node_modules/({_NAME})")
_DEPENDENCY_GROUPS = ("dependencies", "devDependencies", "optionalDependencies")


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if not isinstance(key, str) or key in result:
            raise ValueError(f"invalid or duplicate lockfile key {key!r}")
        result[key] = value
    return result


class _UniqueYamlLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        return _unique(self.construct_pairs(node, deep=deep))


def _table(value, label):
    if not isinstance(value, dict):
        raise ValueError(f"expected a lockfile mapping for {label}")
    return value


def _version(value):
    return isinstance(value, str) and _VERSION_RE.fullmatch(value)


def _name(value):
    return isinstance(value, str) and _NAME_RE.fullmatch(value)


def _remote(value):
    if not isinstance(value, str):
        return False
    locator = urlsplit(value)
    return locator.scheme in {"http", "https"} and locator.hostname is not None


def _pnpm_base(key):
    match = _PNPM_KEY_RE.fullmatch(key)
    if match is None:
        raise ValueError(f"unsupported pnpm package key {key!r}")
    return match[1]


def _pnpm_check_refs(record, keys, *, importer=False):
    for group in _DEPENDENCY_GROUPS:
        for alias, value in _table(record.get(group, {}), group).items():
            if importer:
                value = _table(value, alias).get("version")
            if not _name(alias) or not isinstance(value, str):
                raise ValueError(f"unsupported pnpm reference: {alias!r} = {value!r}")
            # Explicit alias targets already carry their true package name.
            key = value if _PNPM_KEY_RE.fullmatch(value) else f"{alias}@{value}"
            if key not in keys:
                raise ValueError(f"pnpm reference outside package inventory: {alias!r} = {value!r}")


def pnpm_lock_inventory(path):
    """Read combined v6 or paired v9 registry package records with exact identities."""
    lock = _table(yaml.load(path.read_text(), Loader=_UniqueYamlLoader), "pnpm lock")
    version = lock.get("lockfileVersion")
    allowed = {"lockfileVersion", "importers", "packages", "overrides"}
    if version == "9.0":
        allowed.add("snapshots")
    if version not in {"6.0", "9.0"} or lock.keys() - allowed:
        raise ValueError(f"{path}: unsupported pnpm lock format")

    packages = _table(lock.get("packages"), "packages")
    keys = {}
    if version == "6.0":
        for key, record in packages.items():
            if not key.startswith("/"):
                raise ValueError(f"{path}: expected a v6 slash-prefixed key, got {key!r}")
            _pnpm_base(key[1:])
            keys[key[1:]] = _table(record, key)
        bases = {_pnpm_base(key) for key in keys}
    else:
        keys = _table(lock.get("snapshots"), "snapshots")
        bases = {_pnpm_base(key) for key in keys}
        if bases != packages.keys():
            raise ValueError(f"{path}: pnpm packages and snapshot bases disagree")

    for key, value in packages.items():
        record = _table(value, key)
        if set(record) & {"name", "version", "id"}:
            raise ValueError(f"{path}: unexpected identity override for {key}")
        resolution = _table(record.get("resolution"), f"{key}.resolution")
        if resolution.keys() - {"integrity", "tarball"} or (
            "tarball" in resolution and not _remote(resolution["tarball"])
        ):
            raise ValueError(f"{path}: unsupported pnpm resolution for {key}")
        if version == "9.0" and set(record) & set(_DEPENDENCY_GROUPS):
            raise ValueError(f"{path}: pnpm v9 dependency references must be in snapshots")

    for key, value in keys.items():
        record = _table(value, key)
        if version == "9.0" and record.keys() - set(_DEPENDENCY_GROUPS):
            raise ValueError(f"{path}: unsupported pnpm snapshot fields for {key}")
        _pnpm_check_refs(record, keys)
    importers = _table(lock.get("importers"), "importers")
    if "." not in importers:
        raise ValueError(f"{path}: missing pnpm root importer")
    for key, importer in importers.items():
        _pnpm_check_refs(_table(importer, key), keys, importer=True)
    return {tuple(_COORDINATE_RE.fullmatch(base).groups()) for base in bases}


def npm_lock_inventory(path):
    """Read a v3 package inventory limited to regular node_modules records."""
    lock = _table(json.loads(path.read_text(), object_pairs_hook=_unique), "npm lock")
    if lock.get("lockfileVersion") != 3 or "dependencies" in lock:
        raise ValueError(f"{path}: expected npm lockfile v3 package records")
    packages = _table(lock.get("packages"), "packages")
    root = _table(packages.get(""), "root package")
    if "workspaces" in root or "link" in root:
        raise ValueError(f"{path}: unsupported npm workspace or root link")
    coordinates = set()
    for location, value in packages.items():
        if location == "":
            continue
        match = _NPM_LOCATION_RE.fullmatch(location)
        record = _table(value, location)
        name = record.get("name", match[1] if match else None)
        version = record.get("version")
        if (
            match is None
            or not _name(name)
            or not _version(version)
            or "link" in record
            or ("resolved" in record and not _remote(record["resolved"]))
        ):
            raise ValueError(f"{path}: unsupported npm package at {location!r}")
        coordinates.add((name, version))
    return coordinates
