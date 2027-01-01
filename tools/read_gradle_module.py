"""Read declared dependencies from an authored Gradle 1.1 JVM library module."""

import json
import re

IDENTIFIER = re.compile(r"[A-Za-z0-9_.-]+")
LITERAL_VERSION = re.compile(r"[0-9][A-Za-z0-9_.-]*")
JVM_USAGES = {"java-api", "java-runtime"}


def _object(value, required, optional, label):
    if not isinstance(value, dict) or required - value.keys() or value.keys() - required - optional:
        raise ValueError(f"unsupported Gradle module {label}")
    return value


def _unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"duplicate Gradle module field {key!r}")
        fields[key] = value
    return fields


def _name(record):
    group, module = record["group"], record["module"]
    if any(not isinstance(part, str) or not IDENTIFIER.fullmatch(part) for part in (group, module)):
        raise ValueError("unsupported Gradle module coordinate")
    return f"{group}:{module}"


def _version(value):
    if not isinstance(value, str) or not LITERAL_VERSION.fullmatch(value):
        raise ValueError(f"unsupported Gradle module version {value!r}")
    return value


def _declarations(records):
    if not isinstance(records, list):
        raise ValueError("Gradle module declarations must be an array")
    for record in records:
        _object(record, {"group", "module", "version"}, {"reason"}, "declaration")
        version = _object(record["version"], set(), {"requires", "strictly"}, "version constraint")
        for value in version.values():
            _version(value)
        strict = version.get("strictly")
        if not version or (strict is not None and version.get("requires", strict) != strict):
            raise ValueError("unsupported Gradle module version constraint")
        # A bare requires selector is a minimum and supplies no exact version.
        yield _name(record), strict


def gradle_module_graph(path):
    """Return (coordinates, dependency edges, strict constraint-only coordinates)."""
    metadata = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_fields)
    _object(metadata, {"formatVersion", "component", "variants"}, {"createdBy"}, "metadata")
    if metadata["formatVersion"] != "1.1":
        raise ValueError("expected Gradle module metadata format 1.1")

    component = _object(metadata["component"], {"group", "module", "version"}, {"attributes"}, "component")
    publisher = _name(component), _version(component["version"])
    variants = metadata["variants"]
    if not isinstance(variants, list):
        raise ValueError("Gradle module variants must be an array")
    usages = set()
    variant_names = set()
    dependencies = set()
    constraints = set()
    for variant in variants:
        _object(variant, {"name", "attributes"}, {"dependencies", "dependencyConstraints", "files"}, "variant")
        attributes = variant["attributes"]
        usage = attributes.get("org.gradle.usage") if isinstance(attributes, dict) else None
        name = variant["name"]
        if (
            not isinstance(usage, str)
            or usage not in JVM_USAGES
            or usage in usages
            or attributes.get("org.gradle.category") != "library"
            or not isinstance(name, str)
            or not name
            or name in variant_names
        ):
            raise ValueError("expected unique Gradle JVM library API and runtime variants")
        usages.add(usage)
        variant_names.add(name)
        dependencies.update(_declarations(variant.get("dependencies", [])))
        constraints.update(_declarations(variant.get("dependencyConstraints", [])))
    if usages != JVM_USAGES:
        raise ValueError("expected both Gradle JVM library API and runtime variants")

    coordinates = {publisher, *dependencies}
    edges = {(publisher, dependency) for dependency in dependencies}
    coordinate_names = {name for name, _ in coordinates}
    forbidden = {(name, pin) for name, pin in constraints if pin is not None and name not in coordinate_names}
    return coordinates, edges, forbidden
