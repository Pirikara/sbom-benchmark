import hashlib
import json
from pathlib import Path
import unittest

CASES = Path(__file__).resolve().parents[1] / 'cases'


class TargetTypes(unittest.TestCase):
    def test_wolfi_expected_coordinates_match_the_observed_database(self):
        home = CASES / 'wolfi-python-arm64'
        rows = (home / 'evidence/apk.tsv').read_text().splitlines()
        expected = json.loads((home / 'expected.json').read_text())['populations'][0]
        self.assertCountEqual([tuple(row.split('\t')) for row in rows],
                              [(p['name'], p['version']) for p in expected['packages']])

    def test_rendered_workload_identity_and_image(self):
        home = CASES / 'kubernetes-rendered-list-contract'
        rows = json.loads((home / 'expected.json').read_text())['workload_images']
        objects = json.loads((home / 'input/rendered.json').read_text())['items']
        image = 'localhost:5000/benchmark/empty@sha256:' + hashlib.sha256(
            (home / 'evidence/manifest.json').read_bytes()).hexdigest()
        actual = []
        for obj in objects:
            if obj['kind'] == 'ConfigMap':
                continue
            spec = obj['spec'] if obj['kind'] == 'Pod' else obj['spec']['jobTemplate']['spec']['template']['spec']
            for role in ('initContainers', 'containers'):
                for container in spec.get(role, []):
                    self.assertEqual(container['image'], image)
                    actual.append(dict(api_version=obj['apiVersion'], kind=obj['kind'],
                                       namespace=obj['metadata'].get('namespace', ''),
                                       workload=obj['metadata']['name'], role=role,
                                       container=container['name'], image=container['image']))
        self.assertCountEqual(actual, rows)
