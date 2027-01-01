"""Decode authored metadata to check claims, without invoking producers/resolvers."""
import json
from pathlib import Path
import re
import shutil
import tempfile
import tomllib
import unittest

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text())


class GoCargoInteractions(unittest.TestCase):
    def check_go(self,home,vendor=False):
        row=read(home/'evidence/conditions.json');p=read(home/'expected.json')['populations'][0]
        mods=sorted((home/'input').rglob('go.mod'));self.assertEqual(len(mods),1 if row['layout']=='single' else 2)
        expected=set();roots=set();replacements=set()
        for mod in mods:
            text=mod.read_text();block=re.search(r'(?m)^require \(\n(.*?)\n\)',text,re.S)[1]
            entries=[line.strip().split() for line in block.splitlines() if line.strip()]
            self.assertEqual(len(entries),2)
            for entry in entries:
                name,version=entry[:2];expected.add((name,version))
                if entry[2:]!=['//','indirect']:roots.add(((name,version),'go','direct'))
                if name.endswith('benchmark-core'):
                    self.assertEqual(entry[2:]==['//','indirect'],row['scope']=='indirect')
            replacement=re.search(r'(?m)^replace (\S+) => (\S+)(?: (\S+))?$',text)
            self.assertEqual(replacement is not None,row['replacement']!='none')
            if replacement:
                original,target,version=replacement.groups();self.assertEqual((version is None),row['replacement']=='local')
                coordinate=next(c for c in expected if c[0]==original)
                replacements.add((coordinate,row['replacement'],target,version))
            self.assertEqual(bool(re.search(r'(?m)^exclude ',text)),row['exclude']=='unused')
            self.assertEqual(mod.with_name('go.sum').exists(),row['sum']=='extra')
            if row['sum']=='extra':
                sums=mod.with_name('go.sum').read_text().splitlines();self.assertEqual(len(sums),1)
                name,version,checksum=sums[0].split();self.assertNotIn((name,version),expected);self.assertTrue(checksum.startswith('h1:'))
            if vendor:
                lines=(mod.parent/'vendor/modules.txt').read_text().splitlines();headers=[]
                for line in lines:
                    if line.startswith('# ') and len(line.split())>=3 and line.split()[2].startswith('v'):
                        fields=line.split();headers.append((fields[1],fields[2]))
                        if fields[1].endswith('benchmark-core'):
                            self.assertEqual('=>' in fields,row['replacement']!='none')
                    elif line and not line.startswith('#'):
                        self.assertTrue((mod.parent/'vendor'/line/'package.go').is_file())
                self.assertEqual(set(headers),expected)
        self.assertEqual((home/'input/go.work').exists(),row['layout']=='workspace')
        if row['layout']=='workspace':
            work=(home/'input/go.work').read_text()
            for mod in mods:self.assertIn('./'+mod.parent.relative_to(home/'input').as_posix(),work)
        ids={x['id']:(x['name'],x['version']) for x in p['packages']}
        self.assertEqual(set(ids.values()),expected)
        self.assertEqual({(ids[x['to']],x['scope'],x['name']) for x in p['root_dependencies']},roots)
        self.assertEqual({(ids[x['package']],x['kind'],x['target'],x['version']) for x in p['replacements']},replacements)
        self.assertEqual(p['dependencies'],[])
        self.assertTrue(all(x['declared_origins']==[] for x in p['packages']))
        self.assertTrue(all((x['name'],x['version']) not in expected for x in p['forbidden_packages']))

    def check_cargo(self,home):
        row=read(home/'evidence/conditions.json');lock=tomllib.loads((home/'input/Cargo.lock').read_text())
        p=read(home/'expected.json')['populations'][0];ids={x['id']:(x['name'],x['version']) for x in p['packages']}
        root=tomllib.loads((home/'input/Cargo.toml').read_text())
        paths=[home/'input/Cargo.toml']
        if row['layout']=='workspace':
            self.assertNotIn('package',root);self.assertEqual(root['workspace']['resolver'],'2')
            self.assertEqual(len(root['workspace']['members']),2)
            paths=[home/'input'/member/'Cargo.toml' for member in root['workspace']['members']]
        else:self.assertNotIn('workspace',root)
        project_coords=set();declarations=set()
        for path in paths:
            m=tomllib.loads(path.read_text());project_coords.add((m['package']['name'],m['package']['version']))
            groups=[('normal',m.get('dependencies',{}))]+[('target='+name,group['dependencies']) for name,group in m.get('target',{}).items()]
            for scope,group in groups:
                for key,spec in group.items():
                    canonical=spec.get('package',key);version=spec['version'].removeprefix('=')
                    condition='optional' if spec.get('optional') else scope
                    declarations.add(((canonical,version),'cargo',condition))
                    if canonical=='benchmark-core':
                        self.assertEqual(key=='chosen_core',row['alias']=='renamed')
                        self.assertEqual(condition,{'normal':'normal','optional':'optional','target':'target=cfg(windows)'}[row['activation']])
                        self.assertEqual('git' in spec,row['source']=='git')
                        if row['activation']=='optional':self.assertEqual(m['features']['feature'],['dep:'+key])
        records=lock['package'];externals=[x for x in records if x.get('source')]
        self.assertEqual({(x['name'],x['version']) for x in records if not x.get('source')},project_coords)
        actual={(x['name'],x['version']) for x in externals};self.assertEqual(set(ids.values()),actual)
        self.assertEqual({x['version'] for x in externals if x['name']=='benchmark-leaf'}, {'1.0.0'} if row['versions']=='single' else {'1.0.0','2.0.0'})
        edges=set()
        for x in externals:
            for dep in x.get('dependencies',[]):
                name,version=dep.split();self.assertIn((name,version),actual)
                edges.add(((x['name'],x['version']),(name,version)))
        self.assertEqual({(ids[x['from']],ids[x['to']]) for x in p['dependencies']},edges)
        self.assertEqual({(ids[x['to']],x['scope'],x['name']) for x in p['root_dependencies']},declarations)
        config=tomllib.loads((home/'input/.cargo/config.toml').read_text());index=config['registries']['private']['index']
        for record in p['source_records']:
            entry=records[int(record['pointer'].rsplit('/',1)[1])];self.assertEqual(ids[record['package']],(entry['name'],entry['version']))
            if entry['source'].startswith('git+'):
                url,rev=entry['source'][4:].rsplit('#',1);origin={'kind':'vcs','url':url,'revision':rev}
            else:
                self.assertEqual(entry['source'],'registry+'+index);origin={'kind':'declared_registry','url':index}
            self.assertEqual(record['declared_origins'],[origin])

    def test_all_go_rows_and_vendor_inputs_match_claims(self):
        for home in (ROOT/'cases').glob('go-interactions-*-contract'):self.check_go(home)
        for home in (ROOT/'cases').glob('go-vendor-*-contract'):
            if (home/'evidence/conditions.json').is_file():
                self.check_go(home,True)

    def test_go_vendor_source_import_changes_only_the_edge(self):
        control = ROOT/'cases/go-vendor-none-contract'
        changed = ROOT/'cases/go-vendor-core-imports-leaf-contract'
        core = Path('vendor/modules.example.invalid/benchmark-core/package.go')
        files = {p.relative_to(control/'input') for p in (control/'input').rglob('*') if p.is_file()}
        self.assertEqual(files, {p.relative_to(changed/'input') for p in (changed/'input').rglob('*') if p.is_file()})
        for path in files:
            baseline = (control/'input'/path).read_bytes()
            if path == core:
                baseline += b'\nimport _ "modules.example.invalid/benchmark-leaf"\n'
            self.assertEqual((changed/'input'/path).read_bytes(), baseline)

        before, after = (read(home/'expected.json')['populations'][0] for home in (control, changed))
        self.assertEqual(before['dependencies'], [])
        self.assertEqual(after['dependencies'], [{'from': 'core', 'to': 'leaf', 'relationship': 'depends_on'}])
        self.assertEqual({k: v for k, v in before.items() if k not in {'dependencies', 'coverage', 'evidence'}},
                         {k: v for k, v in after.items() if k not in {'dependencies', 'coverage', 'evidence'}})

    def test_all_cargo_rows_match_claims(self):
        for home in (ROOT/'cases').glob('cargo-interactions-*-contract'):self.check_cargo(home)

    def test_changed_factor_or_replacement_answer_fails(self):
        for family,key,value,check in [('cargo','alias','renamed',self.check_cargo),('go','scope','indirect',self.check_go)]:
            with tempfile.TemporaryDirectory() as td:
                home=Path(td)/'case';shutil.copytree(ROOT/'cases'/f'{family}-interactions-01-contract',home)
                p=home/'evidence/conditions.json';r=read(p);r[key]=value;p.write_text(json.dumps(r))
                with self.assertRaises(AssertionError):check(home)
        with tempfile.TemporaryDirectory() as td:
            home=Path(td)/'case';shutil.copytree(ROOT/'cases/go-interactions-25-contract',home)
            p=home/'expected.json';r=read(p);r['populations'][0]['replacements'][0]['version']='v9.9.9';p.write_text(json.dumps(r))
            with self.assertRaises(AssertionError):self.check_go(home)
