"""Verify authored Maven factor claims against input declarations, not scanners."""
import itertools,json,shutil,tempfile,unittest
from pathlib import Path
import xml.etree.ElementTree as E
ROOT=Path(__file__).resolve().parents[1]
N={'m':'http://maven.apache.org/POM/4.0.0'}
def read(p):return json.loads(p.read_text())
def text(p,name):return p.findtext('m:'+name,default='',namespaces=N)
def entries(p,where):return [{e.tag.split('}')[-1]:e.text or '' for e in d} for d in p.findall(where,N)]
class MavenInteractions(unittest.TestCase):
    def check_case(self,home):
        row=read(home/'evidence/conditions.json');poms=sorted((home/'input').rglob('pom.xml'))
        self.assertEqual(len(poms),1 if row['layout']=='single' else 2)
        actual=set();roots=set()
        for i,path in enumerate(poms):
            pom=E.parse(path).getroot();parent=pom.find('m:parent',N)
            self.assertEqual(parent is not None,row['parent']=='external')
            if parent is not None:
                self.assertEqual(text(parent,'groupId'),'org.benchmark')
                self.assertEqual(text(parent,'version'),'0.1.0')
                self.assertIsNotNone(parent.find('m:relativePath',N));self.assertEqual(text(parent,'relativePath'),'')
                self.assertEqual(text(pom,'groupId'),'');self.assertEqual(text(pom,'version'),'')
            props={c.tag.split('}')[-1]:c.text for c in pom.find('m:properties',N)}
            deps=entries(pom,'m:dependencies/m:dependency');managed=entries(pom,'m:dependencyManagement/m:dependencies/m:dependency')
            core=next(d for d in deps if d['artifactId']=='benchmark-core')
            tools=next(d for d in deps if d['artifactId']=='benchmark-tools')
            self.assertEqual(core.get('scope','compile'),row['scope'])
            version='${version.alias}' if row['properties']=='chained' else props['library.version']
            self.assertEqual(props['version.alias'],'${library.version}')
            self.assertEqual(tools['version'],'${tools.alias}' if row['properties']=='chained' else props['tools.version'])
            if row['version']=='explicit':self.assertEqual(core['version'],version)
            else:
                self.assertNotIn('version',core)
                if row['version']=='managed':
                    d=next(x for x in managed if x['artifactId']=='benchmark-core');self.assertEqual(d['version'],version)
                else:
                    d=next(x for x in managed if x['artifactId']=='external-bom');self.assertEqual((d['type'],d['scope'],d['version']),('pom','import',version))
            cv=None if row['version']=='imported' else props['library.version']
            actual.update({('org.benchmark:benchmark-core',cv),('org.benchmark:benchmark-tools',props['tools.version'])})
            roots.update({(('org.benchmark:benchmark-core',cv),'maven',row['scope']), (('org.benchmark:benchmark-tools',props['tools.version']),'maven','compile')})
        pop=read(home/'expected.json')['populations'][0];ids={p['id']:(p['name'],p['version']) for p in pop['packages']}
        self.assertEqual(set(ids.values()),actual)
        self.assertEqual({(ids[e['to']],e['scope'],e['name']) for e in pop['root_dependencies']},roots)
        self.assertEqual(pop['dependencies'],[])
        self.assertTrue(all(p['declared_origins']==[] for p in pop['packages']))
    def test_factor_pairs_and_actual_inputs(self):
        axes={'version':['explicit','managed','imported'],'properties':['literal','chained'],'scope':['compile','runtime','test'],'layout':['single','nested'],'parent':['none','external']}
        names=list(axes);want={(a,x,b,y) for a,b in itertools.combinations(names,2) for x in axes[a] for y in axes[b]};got=set()
        for home in sorted((ROOT/'cases').glob('maven-interactions-*-contract')):
            row=read(home/'evidence/conditions.json');self.assertEqual(set(row),set(axes))
            for k,v in row.items():self.assertIn(v,axes[k])
            got.update((a,row[a],b,row[b]) for a,b in itertools.combinations(names,2));self.check_case(home)
        self.assertEqual(len(want),57);self.assertEqual(got,want)
    def test_factor_claim_without_matching_input_fails(self):
        with tempfile.TemporaryDirectory() as td:
            home=Path(td)/'case';shutil.copytree(ROOT/'cases/maven-interactions-01-contract',home)
            p=home/'evidence/conditions.json';row=read(p);row['scope']='test';p.write_text(json.dumps(row))
            with self.assertRaises(AssertionError):self.check_case(home)
    def test_managed_defaults_and_reordering_contract_match(self):
        homes=[ROOT/'cases'/f'maven-managed-{s}-contract' for s in ['precedence','reordered']]
        parsed=[]
        for home in homes:
            p=E.parse(home/'input/pom.xml').getroot()
            parsed.append({key:sorted(entries(p,path),key=lambda d:json.dumps(d,sort_keys=True)) for key,path in [('deps','m:dependencies/m:dependency'),('managed','m:dependencyManagement/m:dependencies/m:dependency')]})
            pop=read(home/'expected.json')['populations'][0];ids={p['id']:(p['name'],p['version']) for p in pop['packages']}
            self.assertEqual({(ids[e['to']],e['name']) for e in pop['root_dependencies']},
                             {(('org.benchmark:benchmark-core','3.0.0'),'runtime'),(('org.benchmark:benchmark-tools','2.0.0'),'test'),(('org.benchmark:benchmark-classified','1.2.3'),'compile')})
        self.assertEqual(parsed[0],parsed[1]);self.assertEqual(read(homes[0]/'expected.json'),read(homes[1]/'expected.json'))
        self.assertNotEqual((homes[0]/'input/pom.xml').read_bytes(),(homes[1]/'input/pom.xml').read_bytes())
