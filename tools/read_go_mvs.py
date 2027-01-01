"""Read the closed selection and literal requirements of a captured Go module graph."""

import json
import re

_MODULE = re.compile(r"[A-Za-z0-9.-]+\.[A-Za-z0-9.-]+(?:/[A-Za-z0-9._~-]+)+")
_RELEASE = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
_GO_VERSION = r"[1-9][0-9]*\.(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*))?"
_GO_ENDPOINT = re.compile(rf"(?:go@|toolchain@go){_GO_VERSION}")
_SELECTION_FIELDS = {"Path", "Version", "Main", "Indirect", "GoVersion"}


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate Go selection field {key!r}")
        result[key] = value
    return result


def _records(path):
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_fields)
    if not isinstance(data, dict) or set(data) != {"modules"} or not isinstance(data["modules"], list):
        raise ValueError(f"{path}: expected a Go selection object with a modules array")
    return data["modules"]


def _module(name):
    return (
        isinstance(name, str)
        and _MODULE.fullmatch(name)
        and not any(part in {".", ".."} for part in name.split("/"))
    )


def _release(version):
    match = _RELEASE.fullmatch(version) if isinstance(version, str) else None
    if not match:
        raise ValueError(f"unsupported Go module release {version!r}")
    return tuple(map(int, match.groups()))


def _selection(path):
    roots = set()
    selected = {}
    direct = set()
    for row in _records(path):
        if not isinstance(row, dict) or row.keys() - _SELECTION_FIELDS or not _module(row.get("Path")):
            raise ValueError(f"{path}: unsupported Go selection record {row!r}")
        for flag in ("Main", "Indirect"):
            if flag in row and not isinstance(row[flag], bool):
                raise ValueError(f"{path}: expected a boolean {flag}")
        if "GoVersion" in row and (
            not isinstance(row["GoVersion"], str) or not re.fullmatch(_GO_VERSION, row["GoVersion"])
        ):
            raise ValueError(f"{path}: unsupported GoVersion")
        name = row["Path"]
        if name in selected or name in roots:
            raise ValueError(f"{path}: duplicate Go module selection {name!r}")
        if row.get("Main"):
            if "Version" in row or row.get("Indirect"):
                raise ValueError(f"{path}: versioned or indirect Go main module")
            roots.add(name)
        else:
            version = row.get("Version")
            _release(version)
            selected[name] = version
            if not row.get("Indirect"):
                direct.add((name, version))
    if len(roots) != 1 or not selected:
        raise ValueError(f"{path}: expected one Go main module and selected dependencies")
    return roots.pop(), selected, direct


def _endpoint(token, root):
    if token == root or _GO_ENDPOINT.fullmatch(token):
        return token, None
    name, separator, version = token.partition("@")
    if not separator or not _module(name) or name == root:
        raise ValueError(f"unsupported Go graph endpoint {token!r}")
    _release(version)
    return name, version


def _graph(path, root, selected):
    adjacency = {}
    for index, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        tokens = line.split()
        if len(tokens) != 2:
            raise ValueError(f"{path}:{index}: expected two Go requirement endpoints")
        source, target = (_endpoint(token, root) for token in tokens)
        if target == (root, None) or (source[1] is None and target[1] is not None and source[0] != root):
            raise ValueError(f"{path}:{index}: unsupported Go requirement endpoints")
        targets = adjacency.setdefault(source, set())
        if target in targets:
            raise ValueError(f"{path}:{index}: duplicate Go requirement")
        targets.add(target)

    reachable = set()
    pending = [(root, None)]
    while pending:
        endpoint = pending.pop()
        if endpoint not in reachable:
            reachable.add(endpoint)
            pending.extend(adjacency.get(endpoint, ()))
    if adjacency.keys() - reachable:
        raise ValueError(f"{path}: unreachable Go graph source")

    coordinates = set(selected.items())
    if not coordinates <= reachable:
        raise ValueError(f"{path}: Go selected modules missing from requirement graph")
    lower = set()
    for name, version in reachable - coordinates:
        if version is None:
            continue
        if name not in selected or _release(version) >= _release(selected[name]):
            raise ValueError(f"{path}: Go requirement conflicts with selection of {name}")
        lower.add((name, version))
    return adjacency, lower


def go_mvs_graph(inputs):
    """Return selected coordinates, exact-endpoint edges, direct scopes and lower requests."""
    root, selected, direct = _selection(inputs / "selected-modules.json")
    adjacency, lower = _graph(inputs / "module-graph.txt", root, selected)
    if not direct <= adjacency.get((root, None), set()):
        raise ValueError(f"{inputs}: direct Go modules differ from exact root requirements")
    coordinates = set(selected.items())
    edges = {(source, target) for source in coordinates for target in adjacency.get(source, ())
             if target in coordinates}
    scopes = {(coord, "go", "direct") for coord in direct}
    return coordinates, edges, scopes, lower
