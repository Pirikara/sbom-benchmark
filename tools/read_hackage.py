"""Read package pins from Cabal freeze files and Stack Hackage lock entries."""
import re

import yaml


PACKAGE_NAME = r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*"
VERSION = r"[0-9]+(?:\.[0-9]+)*"
CABAL_PIN = re.compile(rf"(?:any\.)?({PACKAGE_NAME})\s*==\s*({VERSION})")
CABAL_FLAGS = re.compile(rf"(?:any\.)?{PACKAGE_NAME}(?:\s+[+-][A-Za-z0-9_-]+)+")
STACK_LOCATION = re.compile(rf"({PACKAGE_NAME})-({VERSION})@sha256:[0-9a-fA-F]{{64}},[0-9]+")


def cabal_coordinates(path):
    fields = {}
    field = None
    for line in path.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("--"):
            continue
        if line[0].isspace():
            if field is None:
                raise ValueError(f"{path}: unexpected Cabal continuation")
            fields[field].append(line.strip())
            continue
        field, separator, value = line.partition(":")
        if not separator or field not in {"active-repositories", "constraints", "index-state"} or field in fields:
            raise ValueError(f"{path}: unsupported Cabal freeze field {field!r}")
        fields[field] = [value.strip()]

    if "constraints" not in fields:
        raise ValueError(f"{path}: missing Cabal freeze constraints")
    coordinates = set()
    for constraint in " ".join(fields["constraints"]).split(","):
        term = constraint.strip()
        pin = CABAL_PIN.fullmatch(term)
        if pin:
            coordinates.add(pin.groups())
        elif not CABAL_FLAGS.fullmatch(term):
            raise ValueError(f"{path}: unsupported Cabal constraint {term!r}")
    return coordinates


def stack_coordinates(path):
    document = yaml.safe_load(path.read_text())
    if (not isinstance(document, dict) or document.keys() - {"packages", "snapshots"}
            or not isinstance(document.get("packages"), list)):
        raise ValueError(f"{path}: unsupported Stack lock shape")

    coordinates = set()
    for entry in document["packages"]:
        completed = entry.get("completed") if isinstance(entry, dict) else None
        if not isinstance(completed, dict) or completed.keys() - {"hackage", "pantry-tree"}:
            raise ValueError(f"{path}: expected a completed Hackage package location")
        location = completed.get("hackage")
        pin = STACK_LOCATION.fullmatch(location) if isinstance(location, str) else None
        if not pin:
            raise ValueError(f"{path}: unsupported completed Hackage location {location!r}")
        coordinates.add(pin.groups())
    return coordinates


def hackage_graph(path):
    if path.name == "cabal.project.freeze":
        coordinates = cabal_coordinates(path)
    elif path.name == "stack.yaml.lock":
        coordinates = stack_coordinates(path)
    else:
        raise ValueError(f"{path}: unsupported Hackage input")
    # These formats supply pins without recording package edges or origin URLs.
    return coordinates, set(), set()
