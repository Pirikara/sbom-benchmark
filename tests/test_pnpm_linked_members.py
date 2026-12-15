"""Cross-check pnpm's link paths against the authored manifests."""
import json
from pathlib import Path
import unittest

import yaml


class LinkedMembers(unittest.TestCase):
    def test_manifest_graph(self):
        home = Path(__file__).resolve().parents[1] / 'cases/pnpm-linked-members-contract'
        root = home / 'input'
        importers = yaml.safe_load((root / 'pnpm-lock.yaml').read_text())['importers']
        self.assertEqual(set(importers), {'.', 'packages/core', 'packages/leaf', 'packages/unused'})
        manifests = {p: json.loads((root / p / 'package.json').read_text()) for p in importers}
        actual = set()
        for src, project in manifests.items():
            deps = importers[src].get('dependencies', {})
            self.assertEqual(project.get('dependencies', {}), {k: v['specifier'] for k, v in deps.items()})
            for ref in deps.values():
                self.assertTrue(ref['version'].startswith('link:'))
                dst = (root / src / ref['version'][5:]).resolve().relative_to(root).as_posix()
                self.assertIn(dst, importers)
                actual.add((src, dst))
        self.assertEqual(actual, {('.', 'packages/core'), ('packages/core', 'packages/leaf')})
        pop, = json.loads((home / 'expected.json').read_text())['populations']
        ids = {item['id']: (item['name'], item['version']) for item in pop['packages']}
        coords = {p: (m['name'], m.get('version')) for p, m in manifests.items()}
        self.assertEqual(set(ids.values()), {coords[dst] for _, dst in actual})
        self.assertEqual({ids[r['to']] for r in pop['root_dependencies']}, {coords['packages/core']})
        self.assertEqual({(ids[e['from']], ids[e['to']]) for e in pop['dependencies']},
                         {(coords['packages/core'], coords['packages/leaf'])})
        self.assertTrue(all(p['declared_origins'] == [] for p in pop['packages']))
