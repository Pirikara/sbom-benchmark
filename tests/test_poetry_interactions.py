"""Verify Poetry scope/source claims from metadata, without an SBOM producer."""
import json
from pathlib import Path
import shutil
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text())


class PoetryInteractions(unittest.TestCase):
    def check_case(self, home):
        row = read(home/'evidence/conditions.json')
        manifest = tomllib.loads((home/'input/pyproject.toml').read_text())
        lock = tomllib.loads((home/'input/poetry.lock').read_text())
        self.assertEqual(lock['metadata']['lock-version'], '2.1')
        packages = lock['package']
        self.assertEqual({p['name'] for p in packages}, {'benchmark-core','benchmark-leaf'})
        self.assertTrue(all(p['optional'] == (row['scope'] == 'extra') for p in packages))
        self.assertTrue(all(p['groups'] == (['dev'] if row['scope'] == 'group' else ['main']) for p in packages))
        core = next(p for p in packages if p['name'] == 'benchmark-core')
        self.assertEqual(core['dependencies'], {'benchmark-leaf':'==4.5.6'})
        git = row['source'] == 'git'
        self.assertEqual(core['source']['type'], 'git' if git else 'legacy')
        if row['manifest'] == 'modern':
            project = manifest['project']
            if row['scope'] == 'base':
                declarations = project['dependencies']
            elif row['scope'] == 'extra':
                declarations = project['optional-dependencies']['feature']
                self.assertNotIn('dependencies',project)
            else:
                declarations = manifest['dependency-groups']['dev']
                self.assertNotIn('dependencies',project)
            self.assertEqual(len(declarations),1)
            self.assertTrue(declarations[0].startswith('benchmark-core'))
            self.assertEqual('git+' in declarations[0],git)
        else:
            poetry = manifest['tool']['poetry']
            declarations = poetry['group']['dev']['dependencies'] if row['scope'] == 'group' else poetry['dependencies']
            spec = declarations['benchmark-core']
            self.assertEqual(isinstance(spec,dict) and 'git' in spec,git)
            if row['scope'] == 'extra':
                self.assertTrue(spec['optional'])
                self.assertEqual(poetry['extras'], {'feature':['benchmark-core']})
        population = read(home/'expected.json')['populations'][0]
        expected = {p['id']:p for p in population['packages']}
        self.assertEqual({(p['name'],p['version']) for p in packages},
                         {(p['name'],p['version']) for p in expected.values()})
        roots = population['root_dependencies']
        self.assertEqual(roots,[{'to':'core','scope':row['scope'],
                                'name':{'base':'','extra':'feature','group':'dev'}[row['scope']]}])
        self.assertEqual(population['dependencies'],[{'from':'core','to':'leaf','relationship':'depends_on'}])
        for record in population['source_records']:
            self.assertEqual(record['input'],'input/poetry.lock')
            package = packages[int(record['pointer'].split('/')[-1])]
            self.assertEqual((expected[record['package']]['name'],expected[record['package']]['version']),
                             (package['name'],package['version']))
            source = package['source']
            origin = {'kind':'vcs' if source['type'] == 'git' else 'declared_registry','url':source['url']}
            if source['type'] == 'git':
                origin['revision'] = source['resolved_reference']
            self.assertEqual(record['declared_origins'],[origin])
            self.assertEqual(expected[record['package']]['declared_origins'],[origin])

    def test_complete_assignments_match_manifest_lock_and_expectations(self):
        homes = sorted((ROOT/'cases').glob('poetry-interactions-*-contract'))
        self.assertEqual(len(homes),12)
        for home in homes:
            with self.subTest(case=home.name):
                self.check_case(home)

    def test_root_scope_loss_fails_even_with_unchanged_coordinates(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)/'case'
            shutil.copytree(ROOT/'cases/poetry-interactions-07-contract',home)
            path = home/'expected.json'
            expected = read(path)
            expected['populations'][0]['root_dependencies'][0].update(scope='base',name='')
            path.write_text(json.dumps(expected))
            with self.assertRaises(AssertionError):
                self.check_case(home)

    def test_factor_labels_must_match_the_manifest_dialect(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)/'case'
            shutil.copytree(ROOT/'cases/poetry-interactions-09-contract',home)
            path = home/'evidence/conditions.json'
            row = read(path)
            row['manifest'] = 'classic'
            path.write_text(json.dumps(row))
            with self.assertRaises((AssertionError,KeyError)):
                self.check_case(home)
