import copy
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('corpus', Path(__file__).resolve().parents[1]/'tools/validate.py')
corpus = importlib.util.module_from_spec(spec)
spec.loader.exec_module(corpus)
ROOT = Path(__file__).resolve().parents[1]


class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)/'corpus'
        self.root.mkdir()
        source = ROOT/'cases/npm-alias-lock-contract'
        self.home = self.root/'cases'/source.name
        shutil.copytree(source, self.home)
        self.write_catalog()

    def read(self, path):
        return json.loads(path.read_text())

    def write(self, path, data):
        path.write_text(json.dumps(data, indent=2)+'\n')

    def write_catalog(self):
        case = self.home/'case.json'
        self.write(self.root/'catalog.json', {'schema_version':1, 'cases':[{'id':self.home.name, 'path':str(case.relative_to(self.root)), 'sha256':corpus.digest(case)}]})

    def change_case(self, action):
        path = self.home/'case.json'
        d = self.read(path)
        action(d)
        self.write(path, d)
        self.write_catalog()

    def change_expected(self, action):
        path = self.home/'expected.json'
        d = self.read(path)
        action(d)
        self.write(path, d)
        self.change_case(lambda c: c['expectations'].update(sha256=corpus.digest(path)))

    def test_repository_corpus(self):
        result = corpus.validate(ROOT)
        self.assertEqual(result['cases'], len(self.read(ROOT/'catalog.json')['cases']))
        self.assertGreater(result['coordinate_expectations'], 0)

    def test_valid_isolated_case(self):
        self.assertEqual(corpus.validate(self.root)['coordinate_expectations'], 2)

    def test_changed_fixture_bytes_fail(self):
        path = self.home/'input/package.json'
        path.write_text(path.read_text()+' ')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'hash mismatch'):
            corpus.validate(self.root)

    def test_path_traversal_fails(self):
        self.change_case(lambda c: c['expectations'].update(path='../elsewhere.json'))
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'unsafe path'):
            corpus.validate(self.root)

    def test_symlink_input_fails(self):
        path = self.home/'input/package.json'
        original = path.read_bytes()
        path.unlink()
        outside = self.root/'outside.json'
        outside.write_bytes(original)
        path.symlink_to(outside)
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'symlink'):
            corpus.validate(self.root)

    def test_duplicate_coordinates_fail(self):
        def change(d):
            other = copy.deepcopy(d['populations'][0]['packages'][0])
            other['id'] = 'another-id'
            d['populations'][0]['packages'].append(other)
        self.change_expected(change)
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'duplicate expected'):
            corpus.validate(self.root)

    def test_dangling_edge_fails(self):
        self.change_expected(lambda d: d['populations'][0]['dependencies'][0].update(to='absent'))
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'dangling dependency'):
            corpus.validate(self.root)

    def test_precision_on_open_population_fails(self):
        self.change_expected(lambda d: d['populations'][0].update(closed_world=False))
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'precision on an open'):
            corpus.validate(self.root)

    def test_unregistered_file_fails(self):
        (self.home/'accidental-output.json').write_text('{}')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'unregistered case files'):
            corpus.validate(self.root)

    def test_duplicate_json_keys_fail(self):
        (self.root/'catalog.json').write_text('{"schema_version":1,"schema_version":1,"cases":[]}')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'duplicate JSON key'):
            corpus.validate(self.root)

    def test_unregistered_case_fails(self):
        (self.root/'cases/unregistered').mkdir()
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'unregistered case directory'):
            corpus.validate(self.root)

    def test_mutable_image_fails(self):
        source = ROOT/'cases/alpine-3.23-arm64'
        shutil.rmtree(self.home)
        self.home = self.root/'cases'/source.name
        shutil.copytree(source, self.home)
        self.change_case(lambda c: c['target'].update(reference='alpine:latest'))
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'mutable image'):
            corpus.validate(self.root)

    def test_unknown_expectation_field_fails(self):
        self.change_expected(lambda d: d['populations'][0].update(scanner_results=[]))
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'unknown fields'):
            corpus.validate(self.root)

    def test_array_catalog_fails(self):
        (self.root/'catalog.json').write_text('[]')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'expected JSON object'):
            corpus.validate(self.root)

    def test_wrong_config_digest_fails(self):
        source = ROOT/'cases/alpine-3.23-arm64'
        shutil.rmtree(self.home)
        self.home = self.root/'cases'/source.name
        shutil.copytree(source, self.home)
        self.change_case(lambda c: c['target'].update(config_digest='sha256:'+'0'*64))
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'image config mismatch'):
            corpus.validate(self.root)

    def test_contradictory_negative_fails(self):
        def change(d):
            pop = d['populations'][0]
            pop['metrics'].append('forbidden_packages')
            pop['forbidden_packages'] = [{'name':pop['packages'][0]['name'],'version':pop['packages'][0]['version']}]
        self.change_expected(change)
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'contradictory negative'):
            corpus.validate(self.root)


if __name__ == '__main__':
    unittest.main()
