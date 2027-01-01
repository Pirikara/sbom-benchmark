"""Bound the evidence supplied by native Go root-manifest declarations."""

import re

_MODULE = re.compile(r"[A-Za-z0-9.-]+\.[A-Za-z0-9.-]+(?:/[A-Za-z0-9._~-]+)+")
_VERSION = re.compile(r"v[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?(?:\+incompatible)?")
_LOCAL = re.compile(r"\./[A-Za-z0-9_-][A-Za-z0-9._-]*(?:/[A-Za-z0-9_-][A-Za-z0-9._-]*)*")


def _module(name):
    return (
        isinstance(name, str)
        and _MODULE.fullmatch(name)
        and not {".", ".."}.intersection(name.split("/"))
    )


def _version(version):
    return isinstance(version, str) and _VERSION.fullmatch(version)


def _replacement(entry):
    old, new = entry["Old"], entry["New"]
    return (
        _module(old["Path"])
        and ("Version" not in old or _version(old["Version"]))
        and (
            (_module(new["Path"]) and _version(new["Version"]))
            if "Version" in new else _LOCAL.fullmatch(new["Path"])
        )
    )


def go_declarations(input_root, documents, workspace=None):
    """Return external requirements and their directly declared root scopes.

    Documents and workspace are native `go mod edit -json` and
    `go work edit -json` records. Root manifests own no versioned external
    packages and cannot establish package edges or origin URLs.
    """
    work = input_root / "go.work"
    if work.is_file() != (workspace is not None) or not documents:
        raise ValueError(f"{input_root}: missing Go project or workspace declarations")
    if workspace is not None:
        members = [use["DiskPath"] for use in workspace.get("Use") or []]
        if (
            workspace.keys() - {"Go", "Toolchain", "Use", "Replace"}
            or workspace.get("Replace") is not None
            or any(not _LOCAL.fullmatch(member) for member in members)
            or len(set(members)) != len(members)
            or documents.keys() != {input_root / member / "go.mod" for member in members}
        ):
            raise ValueError(f"{work}: unsupported workspace or mismatch in declared members")

    allowed = set(documents) | {path.with_name("go.sum") for path in documents} | {work}
    vendor = input_root / "vendor"
    for path in input_root.rglob("*"):
        if not path.is_file() or path in allowed:
            continue
        if path.is_relative_to(vendor) and (path == vendor / "modules.txt" or path.suffix == ".go"):
            continue
        raise ValueError(f"{input_root}: unsupported file for Go root declarations: {path.name}")

    coordinates, scopes, roots = set(), set(), set()
    # Earlier Go versions serialize unused optional declarations as null.
    optional_null = {"Retract", "Tool", "Ignore"}
    supported = {"Module", "Go", "Toolchain", "Require", "Exclude", "Replace"} | optional_null
    for file, document in documents.items():
        if document.keys() - supported or any(document.get(name) is not None for name in optional_null):
            raise ValueError(f"{file}: unsupported Go declaration fields")
        root = (document.get("Module") or {}).get("Path")
        if not _module(root) or root in roots:
            raise ValueError(f"{file}: invalid or duplicate Go project module path")
        roots.add(root)
        if any(not _replacement(replacement) for replacement in document.get("Replace") or []):
            raise ValueError(f"{file}: unsupported Go replacement declaration")
        requirements = set()
        for req in document.get("Require") or []:
            name, version = req["Path"], req["Version"]
            if not _module(name) or not _version(version) or name in requirements:
                raise ValueError(f"{file}: unsupported or duplicate Go requirement")
            requirements.add(name)
            coordinate = name, version
            coordinates.add(coordinate)
            if not req.get("Indirect"):
                scopes.add((coordinate, "go", "direct"))
    if roots.intersection(name for name, _ in coordinates):
        raise ValueError(f"{input_root}: Go project modules also present in external requirements")
    return coordinates, scopes
