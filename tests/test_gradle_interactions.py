"""Validate Gradle input claims independently of producer output."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text())


def locks(home):
    result = {}
    for path in sorted((home/'input').rglob('*gradle.lockfile')):
        records = {}
        empty = set()
        for line in path.read_text().splitlines():
            if not line or line.startswith('#'):
                continue
            coordinate, names = line.split('=')
            configurations = set(names.split(',')) if names else set()
            if coordinate == 'empty':
                empty = configurations
                continue
            group, artifact, version = coordinate.split(':')
            identity = group+':'+artifact, version
            if identity in records or not configurations:
                raise AssertionError('invalid or duplicate module record')
            records[identity] = configurations
        if empty & set().union(*records.values()):
            raise AssertionError('a configuration is both populated and empty')
        result[str(path.relative_to(home))] = records
    return result


class GradleInteractions(unittest.TestCase):
    def check_case(self, home):
        row = read(home/'evidence/conditions.json')
        actual = locks(home)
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
        population = read(home/'expected.json')['populations'][0]
        ids = {p['id']:(p['name'],p['version']) for p in population['packages']}
        self.assertEqual(set(ids.values()), set().union(*(set(r) for r in actual.values())))
        expected = {(ids[m['package']],m['input']):set(m['configurations'])
                    for m in population['configuration_memberships']}
        self.assertEqual(expected, {(identity,source):names for source,records in actual.items()
                                    for identity,names in records.items()})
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
            with self.assertRaises(AssertionError):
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
        self.assertEqual(locks(ordered), locks(reordered))
        self.assertEqual(read(ordered/'expected.json'),read(reordered/'expected.json'))
        self.assertIn(('invalid.example:benchmark-core','1.0.0-rc.1'),locks(ordered)['input/gradle.lockfile'])

    def test_locked_empty_configuration_is_an_explicit_empty_inventory(self):
        home = ROOT/'cases/gradle-empty-configurations-contract'
        self.assertEqual(locks(home), {'input/gradle.lockfile':{}})
        population = read(home/'expected.json')['populations'][0]
        self.assertEqual(population['packages'], [])
        self.assertEqual(population['metrics'], ['empty_inventory'])


class GradleMigration(unittest.TestCase):
    def test_effective_configuration_memberships(self):
        for slug in ('legacy-configurations', 'partial-migration', 'migrated-empty'):
            with self.subTest(case=slug):
                home = ROOT / 'cases' / f'gradle-{slug}-contract'
                # A unified record owns a configuration even when its set is empty.
                owners = {}
                for lock in (home / 'input').rglob('*.lockfile'):
                    if lock.parent.name == 'dependency-locks':
                        continue
                    for row in lock.read_text().splitlines():
                        if not row or row.startswith('#'):
                            continue
                        key, names = row.split('=')
                        for config in filter(None, names.split(',')):
                            records = owners.setdefault((lock, config), set())
                            if key != 'empty':
                                records.add((key, lock))
                for lock in (home / 'input').rglob('gradle/dependency-locks/*.lockfile'):
                    build = lock.stem.startswith('buildscript-')
                    unified = lock.parents[2] / ('buildscript-gradle.lockfile' if build else 'gradle.lockfile')
                    config = lock.stem.removeprefix('buildscript-')
                    owners.setdefault((unified, config), {(line, lock) for line in lock.read_text().splitlines()
                                                         if line and not line.startswith('#')})
                actual = {(coordinate, lock.relative_to(home).as_posix(), config)
                          for (_, config), rows in owners.items() for coordinate, lock in rows}
                pop = read(home / 'expected.json')['populations'][0]
                packages = {p['id']: p['name'] + ':' + p['version'] for p in pop['packages']}
                self.assertEqual(set(packages.values()), {row[0] for row in actual})
                self.assertEqual(actual, {(packages[m['package']], m['input'], config)
                                          for m in pop.get('configuration_memberships', [])
                                          for config in m['configurations']})
