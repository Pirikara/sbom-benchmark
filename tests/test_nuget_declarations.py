"""Check the evidence in the four authored declarations independently of consumers."""
import json
from pathlib import Path
from unittest import TestCase
from xml.etree import ElementTree as ET


class NuGetDeclarations(TestCase):
    def test_reference_population(self):
        cases = sorted((Path(__file__).resolve().parents[1] / 'cases').glob('nuget-central-*-contract'))
        self.assertEqual(len(cases), 4)
        for case in cases:
            with self.subTest(case=case.name):
                root = case / 'input'
                project, = root.rglob('*.*proj')
                app = ET.parse(project)
                self.assertEqual(app.findtext('PropertyGroup/TargetFramework'), 'net8.0')
                props = next(p / 'Directory.Packages.props' for p in project.parents
                             if (p / 'Directory.Packages.props').is_file())
                self.assertTrue(props.is_relative_to(root))
                central = ET.parse(props)
                build = root / 'Directory.Build.props'
                properties = {}
                for tree in ([ET.parse(build)] if build.exists() else []) + [central, app]:
                    properties.update({e.tag: e.text for e in tree.findall('PropertyGroup/*')})
                enabled = properties['ManagePackageVersionsCentrally'] == 'true'
                versions = {v.get('Include').lower(): v.get('Version')
                            for v in central.findall('ItemGroup/PackageVersion')} if enabled else {}
                refs = app.findall('ItemGroup/PackageReference')
                if enabled:
                    refs += central.findall('ItemGroup/GlobalPackageReference')
                expected = {}
                for ref in refs:
                    name = ref.get('Include').lower()
                    spec = (ref.get('VersionOverride') or ref.get('Version') or
                            ref.findtext('Version') or versions[name])
                    for key, value in properties.items():
                        spec = spec.replace('$(' + key + ')', value)
                    self.assertNotIn('$', spec)
                    pinned = spec.startswith('[') and spec.endswith(']') and ',' not in spec
                    expected[name] = spec[1:-1] if pinned else None
                pop, = json.loads((case / 'expected.json').read_text())['populations']
                self.assertEqual(pop['lifecycle'], 'declared')
                self.assertEqual(expected, {p['name']: p['version'] for p in pop['packages']})
                self.assertEqual({(e['to'], e['name']) for e in pop['root_dependencies']},
                                 {(p['id'], 'net8.0') for p in pop['packages']})
                self.assertEqual(pop['dependencies'], [])
