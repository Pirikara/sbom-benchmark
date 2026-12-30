"""Check literal NuGet declarations independently of consumers."""
import json
from pathlib import Path
from unittest import TestCase
from xml.etree import ElementTree as ET

CASES = Path(__file__).resolve().parents[1] / 'cases'


class NuGetDeclarations(TestCase):
    def test_conditional_versions_follow_the_framework(self):
        controls = []
        for variant, v8 in [('v1', '1.0.0'), ('v2', '2.0.0')]:
            case = CASES/f'nuget-conditional-net8-{variant}-contract'
            project = (case/'input/src/App.csproj').read_bytes()
            app = ET.fromstring(project)
            targets = app.findtext('PropertyGroup/TargetFrameworks').split(';')
            self.assertEqual(targets, ['net8.0', 'net9.0'])
            ref, = app.findall('ItemGroup/PackageReference')
            self.assertEqual(ref.attrib, {'Include': 'Benchmark.Core'})
            self.assertEqual(list(ref), [])
            central = ET.parse(case/'input/Directory.Packages.props')
            self.assertEqual(central.findtext('PropertyGroup/ManagePackageVersionsCentrally'), 'true')
            versions = central.findall('ItemGroup/PackageVersion')
            self.assertEqual(len(versions), 2)
            conditions = {f"'$(TargetFramework)' == '{target}'": target for target in targets}
            pins = {}
            for item in versions:
                self.assertEqual(item.get('Include'), ref.get('Include'))
                target = conditions[item.get('Condition')]
                spec = item.attrib.pop('Version')
                self.assertIn(spec, {'[1.0.0]', '[2.0.0]'})
                pins[target] = spec[1:-1]
            self.assertEqual(set(pins), set(targets))
            self.assertEqual(set(pins.values()), {'1.0.0', '2.0.0'})
            self.assertEqual(pins['net8.0'], v8)

            pop, = json.loads((case/'expected.json').read_text())['populations']
            self.assertEqual(pop['lifecycle'], 'declared')
            self.assertIn('root_dependencies', pop['metrics'])
            self.assertEqual(pop['dependencies'], [])
            self.assertTrue(all(p['declared_origins'] == [] for p in pop['packages']))
            packages = {p['id']: (p['name'], p['version']) for p in pop['packages']}
            name = ref.get('Include').lower()
            self.assertCountEqual(packages.values(), [(name, version) for version in pins.values()])
            roots = [(packages[r['to']], r['scope'], r['name']) for r in pop.pop('root_dependencies')]
            self.assertCountEqual(roots, [((name, v), 'nuget', t) for t, v in pins.items()])
            controls.append((project, ET.tostring(central.getroot()), pop))
        self.assertEqual(*controls)

    def test_single_framework_references(self):
        cases = sorted(CASES.glob('nuget-central-*-contract'))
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
