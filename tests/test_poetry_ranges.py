"""Check conditional and inconsistent lock targets with Python packaging."""
import json
from pathlib import Path
import tomllib
import unittest

from packaging.markers import Marker
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet


class PoetryRanges(unittest.TestCase):
    def test_range_targets(self):
        for suffix in ('forks', 'mismatch'):
            with self.subTest(suffix=suffix):
                home = Path(__file__).resolve().parents[1] / 'cases' / f'poetry-range-{suffix}-contract'
                project = tomllib.loads((home / 'input/pyproject.toml').read_text())['project']
                records = tomllib.loads((home / 'input/poetry.lock').read_text())['package']
                pop, = json.loads((home / 'expected.json').read_text())['populations']
                ids = {(p['name'], p['version']): p['id'] for p in pop['packages']}
                self.assertEqual(set(ids), {(r['name'], r['version']) for r in records})
                root, = map(Requirement, project['dependencies'])
                core, = [r for r in records if r['name'] == root.name and r['version'] in root.specifier]
                source = ids[core['name'], core['version']]
                self.assertEqual(pop['root_dependencies'], [{'to': source, 'scope': 'base', 'name': ''}])
                name, variants = next(iter(core['dependencies'].items()))
                if isinstance(variants, str):
                    variants = [{'version': variants}]
                edges = set()
                for version in ('3.11', '3.12'):
                    env = {'python_version': version}
                    variant, = [v for v in variants if 'markers' not in v or Marker(v['markers']).evaluate(env)]
                    allowed = SpecifierSet(variant['version'])
                    candidates = [r for r in records if r['name'] == name and r['version'] in allowed]
                    self.assertEqual(len(candidates), 1 if suffix == 'forks' else 0)
                    for candidate in candidates:
                        self.assertTrue(Marker(candidate['markers']).evaluate(env))
                        edges.add((source, ids[name, candidate['version']]))
                self.assertEqual(edges, {(e['from'], e['to']) for e in pop['dependencies']})
