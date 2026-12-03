"""Reject false coverage credits; do not invoke producers or target programs."""
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('coverage_validator', ROOT/'tools/validate.py')
corpus = importlib.util.module_from_spec(spec)
spec.loader.exec_module(corpus)


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        cid = 'npm-alias-lock-contract'
        shutil.copytree(ROOT/'cases'/cid, self.root/'cases'/cid)
        source = json.loads((ROOT/'catalog.json').read_text())
        self.write('catalog.json', {**source, 'cases': [c for c in source['cases'] if c['id'] == cid]})
        plan = json.loads((ROOT/'coverage-plan.json').read_text())
        family = next(f for f in plan['families'] if f['id'] == 'npm')
        family['case_ids'] = [cid]
        # Keep the required dimension inventory, with only local references.
        for row in family['requirements']:
            row['assertions'] = []
            row['state'] = 'gap'
            row['gap_kind'] = 'missing_assertion'
        self.plan = {**plan, 'families': [family]}
        self.base = family['requirements'][0]
        self.base.update(state='asserted', assertions=[self.ref('coordinates')])
        self.base.pop('gap_kind')
        self.save()

    def ref(self, check, case='npm-alias-lock-contract', pop='resolved-declarations'):
        return {'case_id': case, 'population_id': pop, 'check': check}

    def write(self, name, data):
        (self.root/name).write_text(json.dumps(data))

    def save(self):
        self.write('coverage-plan.json', self.plan)

    def validate(self):
        self.save()
        return corpus.validate_coverage_plan(self.root)

    def test_existing_baseline_does_not_close_inventory(self):
        result = self.validate()
        self.assertFalse(result['corpus_requirements_closed'])
        self.assertEqual(result['states']['asserted'], 1)

    def test_asserted_requires_an_actual_case_and_population(self):
        for ref in [self.ref('coordinates', case='missing'), self.ref('coordinates', pop='missing')]:
            with self.subTest(ref=ref):
                self.base['assertions'] = [ref]
                with self.assertRaises(corpus.InvalidCorpus):
                    self.validate()

    def test_input_url_alone_does_not_prove_an_origin_assertion(self):
        self.base['assertions'] = [self.ref('origins')]
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'lacks requested expectation'):
            self.validate()

    def test_empty_origins_do_not_count_as_positive_origins(self):
        cid = 'nuget-lock-origins-edges-contract'
        shutil.rmtree(self.root/'cases')
        shutil.copytree(ROOT/'cases'/cid, self.root/'cases'/cid)
        catalog = json.loads((ROOT/'catalog.json').read_text())
        self.write('catalog.json', {**catalog, 'cases': [c for c in catalog['cases'] if c['id'] == cid]})
        self.plan['families'][0]['case_ids'] = [cid]
        self.base['assertions'] = [self.ref('no-origin', case=cid, pop='fixture-records')]
        self.assertEqual(self.validate()['states']['asserted'], 1)
        self.base['assertions'][0]['check'] = 'origins'
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'lacks requested expectation'):
            self.validate()

    def test_empty_edge_expectation_does_not_count_as_graph_coverage(self):
        self.base['assertions'] = [self.ref('edges')]
        path = 'cases/npm-alias-lock-contract/expected.json'
        expected = json.loads((self.root/path).read_text())
        expected['populations'][0]['dependencies'] = []
        self.write(path, expected)
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'lacks requested expectation'):
            self.validate()

    def test_known_versions_do_not_supply_an_unknown_version_negative(self):
        self.base['assertions'] = [self.ref('unknown-version')]
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'lacks requested expectation'):
            self.validate()
        path = 'cases/npm-alias-lock-contract/expected.json'
        expected = json.loads((self.root/path).read_text())
        expected['populations'][0]['packages'][0].update(version=None, version_status='unknown')
        self.write(path, expected)
        self.assertEqual(self.validate()['states']['asserted'], 1)

    def test_interaction_requires_multiple_checks_in_same_population(self):
        row = next(r for r in self.plan['families'][0]['requirements'] if r['dimension'] == 'interaction')
        row.update(state='asserted', assertions=[self.ref('coordinates')])
        row.pop('gap_kind')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'interaction coverage'):
            self.validate()

    def test_separate_single_axis_cases_do_not_prove_an_interaction(self):
        cid = 'npm-v3-declared-origins-contract'
        shutil.copytree(ROOT/'cases'/cid, self.root/'cases'/cid)
        catalog = json.loads((ROOT/'catalog.json').read_text())
        self.write('catalog.json', {**catalog, 'cases': [c for c in catalog['cases']
                   if c['id'] in {cid, 'npm-alias-lock-contract'}]})
        self.plan['families'][0]['case_ids'].append(cid)
        row = next(r for r in self.plan['families'][0]['requirements'] if r['dimension'] == 'interaction')
        row.update(state='asserted', assertions=[self.ref('coordinates'),
                   self.ref('edges', case=cid, pop='fixture-records')])
        row.pop('gap_kind')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'interaction coverage'):
            self.validate()

    def test_unassigned_authored_case_is_rejected(self):
        cid = 'npm-v3-declared-origins-contract'
        shutil.copytree(ROOT/'cases'/cid, self.root/'cases'/cid)
        catalog = json.loads((ROOT/'catalog.json').read_text())
        self.write('catalog.json', {**catalog, 'cases': [c for c in catalog['cases'] if c['id'] in {cid, 'npm-alias-lock-contract'}]})
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'missing from coverage inventory'):
            self.validate()

    def test_unknown_dimension_or_missing_na_reason_is_rejected(self):
        self.base.update(state='not_applicable', assertions=[], rationale='')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'coverage schema'):
            self.validate()

    def test_missing_coverage_plan_is_rejected_when_required(self):
        (self.root/'coverage-plan.json').unlink()
        with self.assertRaises(corpus.InvalidCorpus):
            corpus.validate(self.root, require_coverage=True)

    def test_complete_review_alone_does_not_close_gaps(self):
        self.plan['scope']['inventory_review'] = 'complete'
        self.assertFalse(self.validate()['corpus_requirements_closed'])


if __name__ == '__main__':
    unittest.main()
