import json
from pathlib import Path
import tomllib
import unittest

import yaml


CASES = Path(__file__).resolve().parents[1] / 'cases'


def expected(case):
    return json.loads((CASES / case / 'expected.json').read_text())['runtime_requirements']


class RuntimeInputs(unittest.TestCase):
    def test_go_directives_have_different_meanings(self):
        case = 'go-pseudo-version-contract'
        fields = dict(line.split(maxsplit=1) for line in (CASES / case / 'input/go.mod').read_text().splitlines() if line)
        self.assertEqual({(r['selector'], r['relation'], r['value']) for r in expected(case)},
                         {('/go', 'minimum', fields['go']), ('/toolchain', 'suggested', fields['toolchain'].removeprefix('go'))})

    def test_mise_selection_and_lock_are_separate(self):
        case = 'runtime-mise-asdf-contract'
        with (CASES / case / 'input/mise.toml').open('rb') as f:
            selection = tomllib.load(f)['tools']['node']
        with (CASES / case / 'input/mise.lock').open('rb') as f:
            locked = tomllib.load(f)['tools']['node'][0]
        self.assertEqual(locked['backend'], 'core:node')
        self.assertEqual({(r['input'], r['value'], r['relation']) for r in expected(case) if r['scope'] == '.'},
                         {('input/mise.toml', selection, 'selection'), ('input/mise.lock', locked['version'], 'resolved')})

    def test_runtime_requests_and_non_runtime_package(self):
        case = 'runtime-pnpm-runtime-protocol-contract'
        home = CASES / case
        lock = yaml.safe_load((home / 'input/pnpm-lock.yaml').read_text())
        requests = json.loads((home / 'input/package.json').read_text())['devEngines']['runtime']
        rows = expected(case)
        self.assertEqual({(r['name'],r['value']) for r in rows if r['relation']=='compatibility'},
                         {(r['name'],r['version']) for r in requests})
        resolved = set()
        for name, item in lock['importers']['.']['devDependencies'].items():
            self.assertTrue(item['version'].startswith('runtime:'))
            self.assertIn(name+'@'+item['version'],lock['packages'])
            resolved.add((name,item['version'].removeprefix('runtime:')))
        self.assertEqual({(r['name'],r['value']) for r in rows if r['relation']=='resolved'},resolved)
        normal = lock['importers']['packages/legacy']['dependencies']['node']['version']
        package = json.loads((home/'expected.json').read_text())['populations'][0]['packages'][0]
        self.assertEqual((package['name'],package['version']),('node',normal))

    def test_single_tool_files_retain_disjoint_scopes(self):
        for home in CASES.glob('runtime-version-files-*-contract'):
            refs = expected(home.name)
            self.assertEqual({r['input'] for r in refs}, {str(p.relative_to(home)) for p in (home/'input').rglob('*') if p.is_file()})
            for r in refs:
                self.assertEqual(((home/r['input']).read_text().strip(),r['relation'],r['scope'],r['selector']),
                                 (r['value'],'selection',str(Path(r['input']).parent.relative_to('input')),'line:1'))
