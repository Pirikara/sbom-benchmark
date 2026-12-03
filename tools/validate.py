#!/usr/bin/env python3
"""Validate corpus data and provenance. Never run a scanner or target program."""
import argparse
from collections import Counter
import datetime
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import tomllib
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

import yaml
from jsonschema import Draft202012Validator, FormatChecker


class InvalidCorpus(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InvalidCorpus(message)


def keys(value, allowed, required=()):
    require(isinstance(value, dict), 'expected JSON object')
    require(set(value) <= set(allowed), 'unknown fields: '+str(sorted(set(value)-set(allowed))))
    require(set(required) <= set(value), 'missing required fields: '+str(sorted(set(required)-set(value))))


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def relative(root, value):
    require(isinstance(value, str) and value and '\\' not in value, 'invalid relative path')
    p = PurePosixPath(value)
    require(not p.is_absolute() and '..' not in p.parts and str(p) == value and value != '.', 'unsafe path: '+value)
    result = root.joinpath(*p.parts)
    require(not any(x.is_symlink() for x in [result, *result.parents] if x != root.parent), 'symlink in data path: '+value)
    require(result.resolve().is_relative_to(root.resolve()), 'path escapes data root: '+value)
    return result


def load(path):
    require(path.is_file() and path.stat().st_size <= 8 * 1024**2, 'missing or oversized JSON: '+str(path))
    def unique_pairs(pairs):
        result = {}
        for k, v in pairs:
            require(k not in result, 'duplicate JSON key: '+k)
            result[k] = v
        return result
    try:
        result = json.loads(path.read_text(), object_pairs_hook=unique_pairs)
        require(isinstance(result, dict), 'expected JSON object: '+str(path))
        return result
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise InvalidCorpus(str(error)) from error


def file_ref(root, ref):
    require(isinstance(ref, dict) and isinstance(ref.get('sha256'), str) and re.fullmatch(r'[0-9a-f]{64}', ref['sha256']), 'missing SHA-256')
    path = relative(root, ref.get('path'))
    require(path.is_file() and not path.is_symlink(), 'missing regular file: '+str(path))
    require(digest(path) == ref['sha256'], 'hash mismatch: '+str(path))
    return path


def text(value):
    return isinstance(value, str) and bool(value.strip()) and not any(ord(c) < 32 for c in value)


def validate_coverage_plan(root):
    """Check data references, never infer semantic completeness or run producers."""
    root = root.resolve()
    plan = load(root/'coverage-plan.json')
    schema = load(Path(__file__).resolve().parents[1]/'schema/coverage-plan.schema.json')
    Draft202012Validator.check_schema(schema)
    error = next(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(plan), None)
    require(error is None, 'coverage schema: '+str(error.message if error else ''))
    cases = {}
    for entry in load(root/'catalog.json')['cases']:
        path = relative(root, entry['path'])
        case = load(path)
        cases[case['id']] = (case, load(relative(path.parent, case['expectations']['path'])))
    families, assigned, requirement_ids = set(), set(), set()
    counts = Counter()
    corpus_open = 0
    def requirement(row, allowed_cases):
        nonlocal corpus_open
        require(row['id'] not in requirement_ids, 'duplicate coverage requirement')
        requirement_ids.add(row['id'])
        state, refs = row['state'], row['assertions']
        counts[state] += 1
        require((state == 'asserted') == bool(refs), 'coverage assertion/state disagreement')
        require((state == 'gap') == ('gap_kind' in row), 'coverage gap/state disagreement')
        if state in {'gap', 'unassessed'} and row.get('gap_kind') != 'consumer_side':
            corpus_open += 1
        populations = set()
        for ref in refs:
            cid, pid, check = ref['case_id'], ref['population_id'], ref['check']
            require(cid in allowed_cases and cid in cases, 'unknown or cross-family coverage case')
            case, expected = cases[cid]
            pop = next((p for p in expected['populations'] if p['id'] == pid), None)
            require(pop is not None, 'unknown coverage population')
            populations.add((cid, pid))
            metrics = set(pop['metrics'])
            if check == 'coordinates':
                valid = pop['closed_world'] and {'coordinate_recall','coordinate_precision'} <= metrics
            elif check == 'unknown-version':
                valid = pop['closed_world'] and {'coordinate_recall','coordinate_precision'} <= metrics and any(
                    p['version'] is None and p.get('version_status') == 'unknown' for p in pop['packages'])
            elif check == 'edges':
                valid = 'dependency_edges' in metrics and bool(pop.get('dependencies'))
            elif check in {'origins','no-origin'}:
                origins = [p.get('declared_origins') for p in pop['packages']]
                valid = 'declared_origins' in metrics and (
                    any(origins) if check == 'origins' else any(o == [] for o in origins))
            elif check == 'exclusions':
                valid = 'forbidden_packages' in metrics and bool(pop.get('forbidden_packages'))
            else:
                valid = 'declared_distribution_urls' in metrics and all(p.get('declared_distribution_url') for p in pop['packages'])
            require(valid, 'coverage claim lacks requested expectation: '+row['id'])
        if row['dimension'] == 'interaction' and state == 'asserted':
            require(len(populations) == 1 and len({r['check'] for r in refs}) >= 2,
                    'interaction coverage must assert multiple checks in one population')
    dimensions = {'baseline','variants','negative','dependency','origin','semantics','interaction'}
    for family in plan['families']:
        require(family['id'] not in families, 'duplicate coverage family')
        families.add(family['id'])
        ids = set(family['case_ids'])
        require(not ids & assigned and ids <= cases.keys(), 'invalid coverage case assignment')
        require(all(cases[cid][0]['category'] == 'authored-contract' for cid in ids), 'observed image assigned to authored family')
        assigned.update(ids)
        require(dimensions <= {r['dimension'] for r in family['requirements']}, 'missing coverage dimension')
        for row in family['requirements']:
            require(row['id'].startswith(family['id']+'.'), 'coverage requirement/family mismatch')
            requirement(row, ids)
    require(assigned == {cid for cid, (c, _) in cases.items() if c['category'] == 'authored-contract'},
            'authored case missing from coverage inventory')
    for row in plan['cross_cutting']:
        requirement(row, set(cases))
    return {'families': len(families), 'requirements': len(requirement_ids),
            'states': dict(counts), 'inventory_review': plan['scope']['inventory_review'],
            'corpus_requirements_closed': not corpus_open and plan['scope']['inventory_review'] == 'complete'}


def validate(root, *, require_coverage=False):
    root = root.resolve()
    schemas = {}
    for name in ['catalog','case','expected']:
        schema = load(Path(__file__).resolve().parents[1]/'schema'/(name+'.schema.json'))
        Draft202012Validator.check_schema(schema)
        schemas[name] = Draft202012Validator(schema, format_checker=FormatChecker())
    def structure(name, value):
        error = next(schemas[name].iter_errors(value), None)
        require(error is None, 'schema '+name+': '+str(error.message if error else ''))
    catalog = load(root/'catalog.json')
    structure('catalog', catalog)
    keys(catalog, {'schema_version','cases'})
    require(catalog.get('schema_version') == 1, 'unsupported catalog version')
    entries = catalog.get('cases')
    require(isinstance(entries, list) and entries, 'empty catalog')
    ids, paths = set(), set()
    summary = {'cases': 0, 'observed_images': 0, 'authored_contracts': 0, 'populations': 0, 'coordinate_expectations': 0, 'unknown_version_expectations': 0}
    for entry in entries:
        keys(entry, {'id','path','sha256'})
        cid = entry.get('id')
        require(text(cid) and re.fullmatch(r'[a-z0-9]+(?:[.-][a-z0-9]+)*', cid), 'invalid case id')
        require(cid not in ids, 'duplicate case id: '+cid)
        ids.add(cid)
        require(entry.get('path') == 'cases/'+cid+'/case.json', 'case id/path mismatch')
        path = file_ref(root, entry)
        paths.add(path)
        case = load(path)
        structure('case', case)
        keys(case, {'schema_version','id','title','category','target','expectations','provenance','evidence','limitations'})
        home = path.parent
        require(case.get('schema_version') == 1 and case.get('id') == cid, 'case identity/version mismatch')
        require(text(case.get('title')) and case.get('limitations'), 'missing title or limitations')
        registered = {'case.json'}
        expected_path = file_ref(home, case.get('expectations'))
        registered.add(str(expected_path.relative_to(home)))
        expected = load(expected_path)
        structure('expected', expected)
        keys(expected, {'schema_version','populations'})
        require(expected.get('schema_version') == 1, 'unsupported expectations version')
        refs = case.get('evidence')
        require(isinstance(refs, list) and refs, 'missing evidence')
        evidence_paths = set()
        for ref in refs:
            keys(ref, {'path','sha256','method','claim'})
            require(isinstance(ref.get('method'), (str, dict)), 'invalid evidence method')
            if isinstance(ref.get('method'), dict):
                keys(ref['method'], {'entrypoint','arguments'}, {'entrypoint','arguments'})
                require(text(ref['method']['entrypoint']) and isinstance(ref['method']['arguments'], list) and all(isinstance(a,str) for a in ref['method']['arguments']), 'invalid oracle command data')
            ep = file_ref(home, ref)
            name = str(ep.relative_to(home))
            require(name not in evidence_paths, 'duplicate evidence: '+name)
            require(ref.get('method') and text(ref.get('claim')), 'missing evidence method/claim')
            evidence_paths.add(name)
            registered.add(name)
        target, provenance = case.get('target', {}), case.get('provenance', {})
        require(isinstance(target,dict) and isinstance(provenance,dict), 'invalid target or provenance')
        if case.get('category') == 'observed-image':
            keys(target, {'kind','reference','platform','config_digest'})
            keys(provenance, {'observed_at','observed_reference','index_reference','oracle_network','oracle_image_read_only','oracle_memory_bytes','oracle_cpus','oracle_tooling'})
            require(target.get('kind') == 'oci-image', 'observed image needs OCI target')
            require(re.fullmatch(r'[^\s@]+@sha256:[0-9a-f]{64}', target.get('reference', '')), 'mutable image reference')
            require(re.fullmatch(r'linux/(amd64|arm64)', target.get('platform', '')), 'explicit image platform required')
            require(re.fullmatch(r'sha256:[0-9a-f]{64}', target.get('config_digest', '')), 'image config digest required')
            manifest = home/'evidence/image-manifest.json'
            require('evidence/image-manifest.json' in evidence_paths, 'missing manifest evidence')
            require('sha256:'+digest(manifest) == target['reference'].rsplit('@', 1)[1], 'image manifest digest mismatch')
            require(load(manifest).get('config', {}).get('digest') == target['config_digest'], 'image config mismatch')
            index = home/'evidence/image-reference.json'
            require('evidence/image-reference.json' in evidence_paths and provenance.get('index_reference','').endswith('@sha256:'+digest(index)), 'image index digest mismatch')
            index_data = load(index)
            if 'manifests' in index_data:
                require(any(m.get('digest') == target['reference'].rsplit('@',1)[1] and m.get('platform',{}).get('os','')+'/'+m.get('platform',{}).get('architecture','') == target['platform'] for m in index_data['manifests']), 'image platform/manifest mismatch')
            else:
                require(digest(index) == digest(manifest), 'image reference/manifest mismatch')
            try:
                observed = datetime.datetime.fromisoformat(provenance['observed_at'])
                require(observed.tzinfo is not None, 'observation timestamp needs timezone')
            except (KeyError, ValueError) as error:
                raise InvalidCorpus('invalid observation time') from error
            require(provenance.get('oracle_network') == 'none' and provenance.get('oracle_image_read_only') is True, 'missing observation boundary')
            summary['observed_images'] += 1
        else:
            keys(target, {'kind','directory','files','layout'})
            require(target.get('layout','project') in {'project','rootfs','installed-prefix'}, 'unknown fixture layout')
            keys(provenance, {'authored_by','basis','specifications'})
            require(case.get('category') == 'authored-contract' and target.get('kind') == 'files', 'unknown case category')
            require(text(provenance.get('authored_by')) and text(provenance.get('basis')), 'missing authored provenance')
            directory = relative(home, target.get('directory'))
            require(directory.is_dir(), 'missing fixture directory')
            require(len(target.get('files', [])) <= 16, 'authored fixture has too many files; minimize it')
            declared = set()
            input_bytes = 0
            for ref in target.get('files', []):
                fp = file_ref(home, ref)
                require(fp.stat().st_size <= 8192, 'authored fixture is not minimized: '+str(fp))
                input_bytes += fp.stat().st_size
                require(input_bytes <= 32768, 'authored fixture input exceeds 32 KiB; minimize it')
                require(fp.is_relative_to(directory), 'fixture file outside input directory')
                require(fp not in declared, 'duplicate fixture file')
                if fp.suffix == '.toml' or fp.name in {'Cargo.lock','uv.lock','poetry.lock'}:
                    try: tomllib.loads(fp.read_text())
                    except (ValueError,UnicodeError) as error: raise InvalidCorpus('invalid TOML fixture: '+str(fp)) from error
                elif fp.suffix == '.json' or fp.name in {'Pipfile.lock','bun.lock','deno.lock','renv.lock','Package.resolved'}:
                    load(fp)
                elif fp.suffix in {'.yaml','.yml'} or (fp.name == 'yarn.lock' and fp.read_text().lstrip().startswith('__metadata:')):
                    try:
                        docs = list(yaml.safe_load_all(fp.read_text()))
                        require(docs and all(isinstance(d,dict) for d in docs), 'invalid YAML document type: '+str(fp))
                    except yaml.YAMLError as error: raise InvalidCorpus('invalid YAML fixture: '+str(fp)) from error
                elif fp.suffix == '.xml':
                    try: ET.fromstring(fp.read_bytes())
                    except ET.ParseError as error: raise InvalidCorpus('invalid XML fixture: '+str(fp)) from error
                declared.add(fp)
                registered.add(str(fp.relative_to(home)))
            require(declared and declared == {f for f in directory.rglob('*') if f.is_file()}, 'fixture file inventory mismatch')
            summary['authored_contracts'] += 1
        populations = expected.get('populations')
        require(isinstance(populations, list) and populations, 'missing populations')
        population_ids = set()
        for pop in populations:
            keys(pop, {'id','ecosystem','lifecycle','identity_fields','comparison','closed_world','metrics','coverage','evidence','packages','dependencies','forbidden_packages'})
            pid = pop.get('id')
            require(text(pid) and pid not in population_ids, 'duplicate/invalid population id')
            population_ids.add(pid)
            require(pop.get('ecosystem') in {'apk', 'deb', 'pypi', 'npm', 'gem', 'composer', 'r', 'golang', 'cargo', 'nuget', 'swift', 'maven', 'conda', 'jsr'}, 'unknown ecosystem')
            require(pop.get('lifecycle') in {'installed', 'installed-metadata', 'resolved-declaration', 'declared', 'declared-project'}, 'unknown lifecycle')
            require(pop.get('identity_fields') == ['name', 'version'] and pop.get('comparison') == 'distinct-coordinates', 'undefined comparison')
            require(isinstance(pop.get('closed_world'), bool) and text(pop.get('coverage')), 'missing population boundary')
            metrics = pop.get('metrics', [])
            require(metrics and len(metrics) == len(set(metrics)) and set(metrics) <= {'coordinate_recall','coordinate_precision','dependency_edges','declared_distribution_urls','declared_origins','forbidden_packages'}, 'invalid metrics')
            require('coordinate_precision' not in metrics or pop['closed_world'], 'precision on an open population')
            require(case['category'] != 'observed-image' or not pop['closed_world'], 'observed populations are open in schema v1')
            require(pop.get('evidence') and set(pop['evidence']) <= evidence_paths, 'population evidence not registered')
            packages = pop.get('packages')
            require(isinstance(packages, list) and packages, 'empty expected packages')
            pkg_ids, coordinates = set(), set()
            for package in packages:
                keys(package, {'id','name','version','version_status','declared_distribution_url','declared_origins'})
                require(all(text(package.get(k)) for k in ['id','name']), 'invalid expected identity')
                require('version' in package and (text(package['version']) or (package['version'] is None and package.get('version_status') == 'unknown')), 'invalid expected version')
                require(package.get('version_status') is None or (package['version'] is None and package['version_status'] == 'unknown'), 'contradictory version status')
                if package['version'] is None: summary['unknown_version_expectations'] += 1
                pair = (package['name'], package['version'])
                require(package['id'] not in pkg_ids and pair not in coordinates, 'duplicate expected identity')
                pkg_ids.add(package['id']); coordinates.add(pair)
                if pop['ecosystem'] == 'pypi':
                    require(re.sub(r'[-_.]+', '-', package['name']).lower() == package['name'], 'noncanonical PyPI name')
                if pop['ecosystem'] == 'nuget':
                    require(package['name'].lower() == package['name'], 'noncanonical NuGet name')
                if 'declared_distribution_urls' in metrics:
                    require(re.fullmatch(r'https://[^\s]+', package.get('declared_distribution_url','')), 'missing declared URL')
                if 'declared_origins' in metrics:
                    require('declared_origins' in package, 'missing expected origins')
                if 'declared_origins' in package:
                    origins = package['declared_origins']
                    require(isinstance(origins, list) and len(origins) <= 32, 'invalid expected origins')
                    seen_origins = set()
                    for origin in origins:
                        keys(origin, {'kind','url','revision','subdirectory'}, {'kind','url'})
                        require(origin['kind'] in {'declared_registry','download_url','vcs'}, 'unknown origin kind')
                        require(text(origin['url']) and not re.search(r'\s', origin['url']), 'invalid origin URL')
                        try:
                            parsed = urlsplit(origin['url'])
                        except ValueError as error:
                            raise InvalidCorpus('invalid origin URL') from error
                        require(parsed.scheme in {'https','http','ssh','git'} and parsed.hostname and parsed.username is None and parsed.password is None and not parsed.query and not parsed.fragment, 'origin URL must be a clean explicit locator')
                        require(origin['kind'] == 'vcs' or parsed.scheme in {'http','https'}, 'unsupported distribution scheme')
                        for field in ['revision','subdirectory']:
                            if field in origin:
                                require(origin['kind'] == 'vcs' and text(origin[field]), 'invalid VCS origin field')
                        if 'revision' in origin:
                            require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]{0,127}', origin['revision']) and '..' not in origin['revision'], 'invalid VCS revision')
                        if 'subdirectory' in origin:
                            subdir = PurePosixPath(origin['subdirectory'])
                            require(not subdir.is_absolute() and '..' not in subdir.parts and str(subdir) == origin['subdirectory'] and str(subdir) != '.' and not re.search(r'[\\\x00\r\n]', origin['subdirectory']), 'invalid VCS subdirectory')
                        key = (origin['kind'], origin['url'], origin.get('revision',''), origin.get('subdirectory',''))
                        require(key not in seen_origins, 'duplicate expected origin')
                        seen_origins.add(key)
            for edge in pop.get('dependencies', []):
                keys(edge, {'from','to','relationship'})
                require(edge.get('from') in pkg_ids and edge.get('to') in pkg_ids and edge.get('relationship') == 'depends_on', 'dangling dependency edge')
            require('dependency_edges' not in metrics or 'dependencies' in pop, 'missing expected dependencies')
            for forbidden in pop.get('forbidden_packages', []):
                keys(forbidden, {'name','version'})
                require(text(forbidden.get('name')) and text(forbidden.get('version')), 'invalid negative assertion')
                require((forbidden['name'], forbidden['version']) not in coordinates, 'contradictory negative assertion')
            require('forbidden_packages' not in metrics or pop.get('forbidden_packages'), 'missing negative assertions')
            summary['populations'] += 1
            summary['coordinate_expectations'] += len(packages)
        actual = {str(f.relative_to(home)) for f in home.rglob('*') if f.is_file()}
        require(not any(f.is_symlink() for f in home.rglob('*')), 'symlink in case data')
        require(actual == registered, 'unregistered case files: '+str(sorted(actual ^ registered)))
        summary['cases'] += 1
    require(paths == set((root/'cases').glob('*/case.json')), 'unregistered case')
    require({p.name for p in (root/'cases').iterdir()} == ids, 'unregistered case directory')
    if require_coverage or (root/'coverage-plan.json').exists():
        summary['coverage_plan'] = validate_coverage_plan(root)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result = validate(args.root, require_coverage=True)
    except InvalidCorpus as error:
        parser.exit(1, 'Invalid corpus: '+str(error)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
