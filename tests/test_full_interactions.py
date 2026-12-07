"""A removed/duplicated row must not silently reduce declared coverage."""
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('interactions', ROOT/'tools/validate_interactions.py')
interactions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(interactions)


class FullInteractions(unittest.TestCase):
    def test_all_bounded_assignments_are_present(self):
        result = interactions.validate(ROOT)
        self.assertEqual({k: v['assignments'] for k, v in result.items()},
                         {'npm': 48, 'uv': 36, 'maven': 72, 'nuget': 48, 'go': 72, 'cargo': 48, 'pnpm': 48, 'yarn-berry': 36, 'yarn-classic': 24, 'gradle': 12, 'poetry': 12, 'bun': 18, 'deno': 16, 'composer': 12, 'bundler': 12})
        self.assertEqual(sum(v['strengths']['3']['covered'] for v in result.values()), 930)

    def test_missing_duplicate_or_mislabeled_assignment_fails(self):
        models = json.loads((ROOT/'interaction-models.json').read_text())['models']
        for name, model in models.items():
            rows = [json.loads(p.read_text()) for p in sorted((ROOT/'cases').glob(
                name+'-interactions-*-contract/evidence/conditions.json'))]
            for changed, error in [(rows[1:], 'missing'), (rows+[rows[0]], 'duplicate'),
                                   (rows+[dict(rows[0], unexpected='value')], 'different axes')]:
                with self.subTest(model=name, error=error), self.assertRaisesRegex(ValueError, error):
                    interactions.measure(model['axes'], changed)

    def test_invalid_axis_and_values_fail(self):
        for axes in [{'a':['x','x'],'b':['y','z']}, {'a':['x'],'b':['y','z']}]:
            with self.assertRaises(ValueError):
                interactions.measure(axes, [])
