"""Read package versions from packages.config without inferring feed origins."""
import re
import xml.etree.ElementTree as ET


VERSION = r'[0-9]+(?:\.[0-9]+){2,3}(?:-[A-Za-z0-9.-]+)?(?:\+[A-Za-z0-9.-]+)?'
PACKAGE_ATTRIBUTES = {'id', 'version', 'targetFramework', 'allowedVersions', 'developmentDependency'}


def nuget_packages_config_graph(path):
    document = ET.parse(path).getroot()
    if document.tag != 'packages' or document.attrib:
        raise ValueError(f'{path}: expected a flat packages.config list')

    coordinates = set()
    for record in document:
        if record.tag != 'package' or len(record) or record.attrib.keys() - PACKAGE_ATTRIBUTES:
            raise ValueError(f'{path}: unsupported packages.config record')
        name, version = record.get('id', ''), record.get('version', '')
        if not re.fullmatch(r'[A-Za-z0-9_.-]+', name) or not re.fullmatch(VERSION, version):
            raise ValueError(f'{path}: expected a literal NuGet package ID and exact version')
        coordinates.add((name.lower(), version))

    # NuGet.Config lists eligible feeds. The flat package entries do not
    # associate any of those feeds with an individual package.
    return coordinates, set(), set()
