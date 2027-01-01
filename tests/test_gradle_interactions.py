"""Validate Gradle input claims independently of producer output."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from tools.read_gradle_locks import gradle_lock_graph
from tools.verify_native import check_gradle

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text())


def gradle_locks(home):
    locks, _, _ = gradle_lock_graph(home)
    return locks


class GradleInteractions(unittest.TestCase):
    def check_case(self, home):
        row = read(home/'evidence/conditions.json')
        actual = gradle_locks(home)
        prefixes = ['input/'] if row['layout'] == 'single' else ['input/', 'input/tools/cli/']
        kinds = ['project','buildscript'] if row['context'] == 'both' else [row['context']]
        filenames = {'project':'gradle.lockfile', 'buildscript':'buildscript-gradle.lockfile'}
        self.assertEqual(set(actual), {prefix+filenames[k] for prefix in prefixes for k in kinds})
        for source, records in actual.items():
            configurations = {'benchmarkTools','classpath'} if source.endswith('buildscript-gradle.lockfile') else {'compileClasspath','runtimeClasspath'}
            versions = {v for (n,v) in records if n.endswith(':benchmark-leaf')}
            self.assertEqual(versions, {'1.4.0'} if row['versions'] == 'shared' else {'1.4.0','2.1.0'})
            self.assertEqual(set().union(*records.values()), configurations)
            core = records['invalid.example:benchmark-core','1.2.3']
            self.assertEqual(core, {sorted(configurations)[1]} if '/tools/cli/' in source else configurations)
        self.assertEqual(check_gradle(home)['checked'], [
            'configuration_memberships', 'coordinates', 'declared_origins', 'dependency_edges',
        ])
        population = read(home/'expected.json')['populations'][0]
        self.assertEqual(population['dependencies'], [])
        self.assertTrue(all(p['declared_origins'] == [] for p in population['packages']))

    def test_all_assignments_match_inputs_and_memberships(self):
        homes = sorted((ROOT/'cases').glob('gradle-interactions-*-contract'))
        self.assertEqual(len(homes), 12)
        for home in homes:
            with self.subTest(case=home.name):
                self.check_case(home)

    def test_project_wide_configuration_union_loses_the_file_boundary(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)/'case'
            shutil.copytree(ROOT/'cases/gradle-interactions-03-contract',home)
            path = home/'expected.json'
            expected = read(path)
            entry = next(m for m in expected['populations'][0]['configuration_memberships']
                         if '/tools/cli/' in m['input'] and m['package'] == 'p1')
            entry['configurations'] = ['compileClasspath','runtimeClasspath']
            path.write_text(json.dumps(expected))
            with self.assertRaisesRegex(ValueError, 'configuration_memberships'):
                self.check_case(home)

    def test_factor_label_without_matching_input_fails(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)/'case'
            shutil.copytree(ROOT/'cases/gradle-interactions-01-contract',home)
            path = home/'evidence/conditions.json'
            row = read(path)
            row['context'] = 'both'
            path.write_text(json.dumps(row))
            with self.assertRaises(AssertionError):
                self.check_case(home)

    def test_order_and_line_endings_do_not_change_semantics(self):
        ordered = ROOT/'cases/gradle-ordered-contract'
        reordered = ROOT/'cases/gradle-reordered-contract'
        self.assertNotEqual((ordered/'input/gradle.lockfile').read_bytes(),
                            (reordered/'input/gradle.lockfile').read_bytes())
        self.assertEqual(gradle_locks(ordered), gradle_locks(reordered))
        self.assertEqual(read(ordered/'expected.json'),read(reordered/'expected.json'))
        self.assertIn(('invalid.example:benchmark-core','1.0.0-rc.1'),gradle_locks(ordered)['input/gradle.lockfile'])

    def test_locked_empty_configuration_is_an_explicit_empty_inventory(self):
        home = ROOT/'cases/gradle-empty-configurations-contract'
        self.assertEqual(gradle_locks(home), {'input/gradle.lockfile':{}})
        population = read(home/'expected.json')['populations'][0]
        self.assertEqual(population['packages'], [])
        self.assertEqual(population['metrics'], ['empty_inventory'])
        with tempfile.TemporaryDirectory() as td:
            case = Path(td)
            (case/'input').mkdir()
            (case/'input/gradle.lockfile').write_text('empty=\n')
            with self.assertRaisesRegex(ValueError, 'no Gradle configuration lock state'):
                gradle_locks(case)


class GradleMigration(unittest.TestCase):
    def test_effective_configuration_memberships(self):
        for slug in ('legacy-configurations', 'partial-migration', 'migrated-empty', 'annotation-processor-legacy'):
            with self.subTest(case=slug):
                home = ROOT / 'cases' / f'gradle-{slug}-contract'
                checked = check_gradle(home)['checked']
                expected = ['empty_inventory'] if slug == 'migrated-empty' else [
                    'configuration_memberships', 'coordinates', 'declared_origins', 'dependency_edges']
                self.assertEqual(checked, expected)

    def test_removing_explicit_empty_annotation_processor_restores_one_legacy_pin(self):
        control = ROOT / 'cases/gradle-partial-migration-contract'
        changed = ROOT / 'cases/gradle-annotation-processor-legacy-contract'
        legacy = 'input/gradle/dependency-locks/annotationProcessor.lockfile'
        left, right = [set(file.relative_to(home) for file in (home/'input').rglob('*.lockfile'))
                       for home in (control, changed)]
        self.assertEqual(left, right)
        self.assertIn(Path(legacy), left)
        for file in left:
            original = (control/file).read_bytes()
            if file == Path('input/gradle.lockfile'):
                self.assertEqual(original.count(b'empty=annotationProcessor,classpath'), 1)
                original = original.replace(b'empty=annotationProcessor,classpath', b'empty=classpath')
            self.assertEqual((changed/file).read_bytes(), original)

        before, after = map(gradle_locks, (control, changed))
        self.assertNotIn(legacy, before)
        self.assertEqual(after.pop(legacy), {('invalid.example:benchmark-retired', '1.0'): {'annotationProcessor'}})
        self.assertEqual(before, after)
