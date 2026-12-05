"""NuGet factor/input consistency and one object-order metamorphic pair."""
import itertools,json,shutil,tempfile,unittest
from pathlib import Path
import xml.etree.ElementTree as E
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text())
class NugetInteractions(unittest.TestCase):
    def check_case(self,home,rid=False):
        row=read(home/'evidence/conditions.json');filename='packages.lock.json' if row['format']=='lock' else 'project.assets.json'
        doc=read(home/'input'/filename);targets=doc['dependencies' if row['format']=='lock' else 'targets']
        names=['net8.0'] if row['targets']=='single' else ['net8.0','net9.0']
        if rid:names=['net8.0','net8.0/linux-x64']
        self.assertEqual(set(targets),set(names));coords=set();edges=set();roots=set()
        for i,target in enumerate(names):
            version='2.0.0' if row['targets']=='dual-split' and i==1 else '1.0.0'
            packages={};project=[]
            for key,entry in targets[target].items():
                if row['format']=='lock':name,v=key,entry.get('resolved');isproject=entry['type']=='Project'
                else:name,v=key.rsplit('/',1);isproject=entry['type']=='project'
                if isproject:project.append((name,entry));continue
                self.assertEqual(v,'5.0.0' if name=='Benchmark.Tools' else version)
                packages[name.lower()]=(v,entry);coords.add((name.lower(),v))
            self.assertEqual(bool(project),row['project']=='present')
            self.assertEqual('benchmark.right' in packages,row['graph']=='diamond')
            for name,(v,entry) in packages.items():
                for child in entry.get('dependencies',{}):edges.add(((name,v),(child.lower(),packages[child.lower()][0])))
            roots.add((('benchmark.core',version),target))
            if project:
                self.assertEqual(project[0][0],'Benchmark.Bridge');self.assertEqual(project[0][1]['dependencies'],{'Benchmark.Tools':'5.0.0'})
                roots.add((('benchmark.tools','5.0.0'),target))
            if row['format']=='assets':
                group=doc['projectFileDependencyGroups'][target.split('/')[0]]
                self.assertIn('Benchmark.Core >= '+version,group)
                self.assertEqual('Benchmark.Bridge >= 0.1.0' in group,bool(project))
        config=E.parse(home/'input/NuGet.Config').getroot()
        self.assertEqual(len(config.findall('packageSources/add')),1 if row['feeds']=='single' else 2)
        self.assertEqual(config.find('packageSourceMapping') is not None,row['feeds']=='mapped')
        app=E.parse(home/'input/app.csproj').getroot()
        self.assertEqual(bool(app.findall('.//ProjectReference')),row['project']=='present')
        pop=read(home/'expected.json')['populations'][0];ids={p['id']:(p['name'],p['version']) for p in pop['packages']}
        self.assertEqual(set(ids.values()),coords)
        self.assertEqual({(ids[e['from']],ids[e['to']]) for e in pop['dependencies']},edges)
        self.assertEqual({(ids[e['to']],e['name']) for e in pop['root_dependencies']},roots)
        self.assertEqual({e['scope'] for e in pop['root_dependencies']},{'nuget'})
        self.assertTrue(all(p['declared_origins']==[] for p in pop['packages']))
    def test_factor_pairs_match_input_graphs(self):
        axes={'format':['lock','assets'],'targets':['single','dual-shared','dual-split'],'project':['absent','present'],'graph':['chain','diamond'],'feeds':['single','mapped']}
        names=list(axes);wanted={(a,x,b,y) for a,b in itertools.combinations(names,2) for x in axes[a] for y in axes[b]};got=set()
        for home in sorted((ROOT/'cases').glob('nuget-interactions-*-contract')):
            row=read(home/'evidence/conditions.json');self.assertEqual(set(row),set(axes))
            for k,v in row.items():self.assertIn(v,axes[k])
            got.update((a,row[a],b,row[b]) for a,b in itertools.combinations(names,2));self.check_case(home)
        self.assertEqual(len(wanted),48);self.assertEqual(got,wanted)
    def test_factor_claim_without_matching_input_fails(self):
        with tempfile.TemporaryDirectory() as td:
            home=Path(td)/'case';shutil.copytree(ROOT/'cases/nuget-interactions-01-contract',home)
            path=home/'evidence/conditions.json';row=read(path);row['project']='present';path.write_text(json.dumps(row))
            with self.assertRaises(AssertionError):self.check_case(home)
    def test_assets_reordering_and_rid_fallback(self):
        a=ROOT/'cases/nuget-interactions-04-contract';b=ROOT/'cases/nuget-assets-reordered-contract'
        self.assertEqual(read(a/'input/project.assets.json'),read(b/'input/project.assets.json'))
        self.assertEqual(read(a/'expected.json'),read(b/'expected.json'))
        self.assertNotEqual((a/'input/project.assets.json').read_bytes(),(b/'input/project.assets.json').read_bytes())
        self.check_case(b);self.check_case(ROOT/'cases/nuget-assets-rid-project-contract',rid=True)
