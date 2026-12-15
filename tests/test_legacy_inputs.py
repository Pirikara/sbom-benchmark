"""Verify the authored distributions independently of any SBOM adapter."""
from email.parser import BytesParser
import hashlib
import json
from pathlib import Path
import tomllib
import unittest
from zipfile import ZipFile

import yaml

CASES = Path(__file__).resolve().parents[1] / 'cases'


def read(case):
    pop, = json.loads((case / 'expected.json').read_text())['populations']
    return {p['id']: (p['name'], p['version']) for p in pop['packages']}, pop


class LegacyInputs(unittest.TestCase):
    def test_egg(self):
        home = CASES / 'python-egg-metadata-contract'
        archive, = (home / 'input').glob('*.egg')
        with ZipFile(archive) as z:
            self.assertEqual(set(z.namelist()), {'EGG-INFO/PKG-INFO', 'EGG-INFO/requires.txt'})
            headers = BytesParser().parsebytes(z.read('EGG-INFO/PKG-INFO'))
        coords, pop = read(home)
        self.assertEqual(list(coords.values()), [(headers['Name'], headers['Version'])])
        self.assertEqual(pop['packages'][0]['artifact_sha256'], hashlib.sha256(archive.read_bytes()).hexdigest())
        self.assertEqual(pop['dependencies'], [])

    def test_poetry(self):
        home = CASES / 'poetry-v1-metadata-contract'
        lock = tomllib.loads((home / 'input/poetry.lock').read_text())
        self.assertEqual(lock['metadata']['lock-version'], '1.0')
        coords, pop = read(home)
        self.assertEqual(set(coords.values()), {(r['name'], r['version']) for r in lock['package']})
        self.assertEqual(set(lock['metadata']['files']), {n for n, _ in coords.values()})
        self.assertEqual({(coords[r['from']], coords[r['to']]) for r in pop['dependencies']},
                         {((p['name'], p['version']), item) for p in lock['package']
                          for item in p.get('dependencies', {}).items()})

    def test_yarn_resolution(self):
        home = CASES / 'yarn-berry-root-override-contract'
        manifest = json.loads((home / 'input/package.json').read_text())
        lock = yaml.safe_load((home / 'input/yarn.lock').read_text())
        core, = manifest['dependencies'].items()
        leaf, = manifest['resolutions'].items()
        parent = lock['%s@npm:%s' % core]
        self.assertNotIn(leaf[0]+'@'+parent['dependencies'][leaf[0]], lock)
        self.assertEqual(lock['%s@npm:%s' % leaf]['version'], leaf[1])
        coords, pop = read(home)
        self.assertEqual(set(coords.values()), {core, leaf})
        self.assertEqual([(coords[r['from']], coords[r['to']]) for r in pop['dependencies']], [(core, leaf)])
