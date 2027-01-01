"""Cross-check published case inventories against the catalog and scoped metrics."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import unittest

from tools.case_changes import classify

ROOT = Path(__file__).resolve().parents[1]


def table(section):
    rows = [line for line in section.splitlines() if line.startswith('|')]
    return [[cell.strip() for cell in row.strip('|').split('|')] for row in rows[2:]]


def case_id(link, filename):
    match = re.fullmatch(r'\[.+?\]\(\.\./cases/([^/]+)/' + re.escape(filename) + r'\)', link)
    if not match:
        raise ValueError(f'invalid case link {link}')
    return match[1]


class PublishedInventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.coverage = (ROOT/'docs/coverage.md').read_text()
        cls.cases = {}
        for entry in json.loads((ROOT/'catalog.json').read_text())['cases']:
            path = ROOT/entry['path']
            case = json.loads(path.read_text())
            data = json.loads((path.parent/case['expectations']['path']).read_text())
            cls.cases[entry['id']] = case, data

    def test_authored_package_index(self):
        expected = {cid: {m for p in data['populations'] for m in p['metrics']}
                    for cid, (case, data) in self.cases.items()
                    if case['category'] == 'authored-contract' and data['populations']}
        listed, families = {}, set()
        for family, _, metrics, link in table(self.coverage.split('## Scored fields by ecosystem')[0]):
            cid = case_id(link, 'case.json')
            self.assertNotIn(cid, listed)
            listed[cid] = set(metrics.split(', '))
            families.update(family.split(', '))
        self.assertEqual(listed, expected)
        authored = sum(case['category'] == 'authored-contract' for case, _ in self.cases.values())
        observed = sum(case['category'] == 'observed-image' for case, _ in self.cases.values())
        readme = (ROOT/'README.md').read_text()
        self.assertIn(f'These {authored} cases', self.coverage)
        self.assertIn(f'{authored} authored fixtures', readme)
        self.assertIn(f'{observed} observed OCI', readme)
        self.assertIn(f'{len(self.cases)} cases in total', readme)
        self.assertIn(f'{len(families)} input families', readme)

    def test_ecosystem_totals_include_open_and_empty_populations(self):
        metrics = ['coordinate_recall', 'dependency_edges', 'root_dependencies', 'declared_origins',
                   'recorded_origins', 'source_records', 'empty_inventory', 'go_replacements',
                   'record_dependencies', 'configuration_memberships', 'artifact_sha256']
        counts = defaultdict(Counter)
        for _, data in self.cases.values():
            for pop in data['populations']:
                counts[pop['ecosystem']].update(pop['metrics'])
        rows = table(self.coverage.split('## Scored fields by ecosystem')[1].split('## Deliberate gaps')[0])
        self.assertCountEqual([row[0] for row in rows], counts.keys())
        for eco, *values in rows:
            self.assertEqual(list(map(int, values)), [counts[eco][metric] for metric in metrics], eco)

    def test_observed_image_index(self):
        images = table(self.coverage.split('## Observed container images')[1])
        self.assertCountEqual(
            [(case_id(link, 'case.json'), platform) for link, platform, _ in images],
            [(cid, case['target']['platform']) for cid, (case, _) in self.cases.items()
             if case['category'] == 'observed-image'],
        )

    def test_runtime_tables(self):
        declarations, installed = self.coverage.split('## Installed runtime observations')
        rows = table(declarations.split('## Repository runtime declarations')[1])
        self.assertCountEqual(
            [(case_id(link, 'expected.json'), int(count), set(names.split(', '))) for link, count, names in rows],
            [(cid, len(records), {r['name'] for r in records} or {'Empty set'})
             for cid, (_, data) in self.cases.items() if (records := data.get('runtime_requirements')) is not None])
        rows = table(installed.split('### Deployment')[0])
        self.assertCountEqual([(case_id(link, 'expected.json'), version) for link, _, version in rows],
                              [(cid, r['version']) for cid, (_, data) in self.cases.items()
                               for r in data.get('installed_runtimes', [])])

    def test_case_change_report_distinguishes_corrections(self):
        case, _ = self.cases['jar-physical-containment-contract']
        correction = dict(case, expectations={'sha256': 'changed'})
        self.assertEqual(classify(case, correction), ['expectations'])
        target = dict(case['target'], files=[])
        self.assertEqual(classify(case, dict(correction, target=target)), ['fixture input', 'expectations'])
        image, _ = self.cases['alpine-3.23-arm64']
        self.assertEqual(classify(image, dict(image, target={}, provenance={})), ['OCI target', 'observation time'])
