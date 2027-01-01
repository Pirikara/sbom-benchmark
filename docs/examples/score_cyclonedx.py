"""Illustrate corpus scoring on a few CycloneDX outputs without dependencies."""

import argparse
import json
from pathlib import Path
import re
from urllib.parse import unquote


CASES = Path(__file__).resolve().parents[2] / 'cases'
LOCKFILES = {
    'npm-empty-lock-contract': 'package-lock.json',
    'npm-readme-baseline-contract': 'package-lock.json',
    'npm-readme-noise-contract': 'package-lock.json',
    'npm-shrinkwrap-contract': 'npm-shrinkwrap.json',
    'npm-shrinkwrap-precedence-contract': 'npm-shrinkwrap.json',
    'pnpm-bridge-peer-v1-contract': 'pnpm-lock.yaml',
    'pnpm-bridge-peer-v2-contract': 'pnpm-lock.yaml',
    'debian-bookworm-arm64': None,
}
PURL = re.compile(r'pkg:([^/@?#]+)/([^@?#]+)(?:@([^@?#]+))?(?:\?[^#]+)?(?:#.+)?')


def read(path):
    value = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(value, dict):
        raise ValueError(f'{path} must contain a JSON object')
    return value


def objects(value):
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError('expected a JSON array of objects')
    return value


def components(rows):
    for row in objects(rows):
        yield row
        yield from components(row.get('components', []))


def coordinate(package):
    return package['name'], package['version']


def project_root(home, lockfile):
    if lockfile is None or lockfile.endswith('.yaml'):
        return None
    manifest = home / 'input/package.json'
    if manifest.is_file():
        return coordinate(read(manifest))
    return coordinate(read(home / 'input' / lockfile)['packages'][''])


def normalize(document, ecosystem, lockfile, root):
    if document.get('bomFormat') != 'CycloneDX' or not isinstance(document.get('specVersion'), str):
        raise ValueError('expected a CycloneDX JSON document')

    subject = document.get('metadata', {}).get('component')
    refs, packages, unclassified, incomplete = {}, set(), [], []
    graph_addressable = True
    rows = list(components(document.get('components', [])))
    if subject is not None:
        rows.extend(components([subject]))
    for row in rows:
        name, ref = row['name'], row.get('bom-ref')
        if ref is not None:
            if not isinstance(ref, str) or not ref or ref in refs:
                raise ValueError(f'invalid or duplicate bom-ref {ref!r}')
            refs[ref] = None
        if row is subject or row['type'] in {'file', 'operating-system', 'container'}:
            continue

        locator = PURL.fullmatch(row.get('purl') or '')
        if locator is None:
            # A tool may represent the lockfile as an application component.
            is_lockfile = (ecosystem == 'npm' and row['type'] == 'application'
                           and name in {lockfile, 'package-lock.json'} and not row.get('version'))
            if not is_lockfile:
                unclassified.append(ref or name)
            continue
        kind, path, version = locator.groups()
        if kind == 'generic':
            unclassified.append(ref or name)
            continue
        if kind != ecosystem:
            continue
        if ecosystem == 'deb':
            # The PURL namespace names the distribution. Keep the Debian epoch.
            path = path.rsplit('/', 1)[-1]
        identity = unquote(path), unquote(version) if version else row.get('version')
        if identity == root:
            continue
        if not all(isinstance(field, str) and field for field in identity):
            incomplete.append(ref or name)
            continue
        packages.add(identity)
        if ref is None:
            graph_addressable = False
        else:
            refs[ref] = identity

    edges = None
    if 'dependencies' in document:
        edges = set()
        for dependency in objects(document['dependencies']):
            source = refs[dependency['ref']]
            targets = dependency.get('dependsOn', [])
            if not isinstance(targets, list):
                raise ValueError('dependsOn must be an array')
            for ref in targets:
                target = refs[ref]
                if source is not None and target is not None:
                    edges.add((source, target))
    return packages, edges if graph_addressable else None, sorted(unclassified), sorted(incomplete)


def rate(matched, denominator, uncertain):
    status = 'incomplete' if uncertain else 'undefined'
    if denominator and not uncertain:
        status = 'pass' if matched == denominator else 'mismatch'
    return {'matched': matched, 'denominator': denominator,
            'value': matched / denominator if denominator else None, 'status': status}


def exact(expected, actual, uncertain):
    missing, extra = expected - actual, actual - expected
    status = 'incomplete' if uncertain else 'pass'
    if missing or extra:
        status = 'mismatch'
    return {'missing': sorted(missing), 'extra': sorted(extra), 'status': status}


def score(population, normalized):
    packages, edges, unclassified, incomplete = normalized
    ids = {package['id']: coordinate(package) for package in population['packages']}
    expected = set(ids.values())
    matched = len(packages & expected)
    uncertain = bool(unclassified or incomplete)
    metrics = {}
    for metric in population['metrics']:
        result = {'status': 'unsupported'}
        if metric == 'coordinate_recall':
            result = rate(matched, len(expected), uncertain)
            result['missing'] = sorted(expected - packages)
        elif metric == 'coordinate_precision' and population['closed_world']:
            result = rate(matched, len(packages), uncertain)
            result['extra'] = sorted(packages - expected)
        elif metric == 'empty_inventory':
            result = exact(set(), packages, uncertain)
        elif metric == 'forbidden_packages':
            forbidden = {coordinate(package) for package in population['forbidden_packages']}
            result = exact(set(), packages & forbidden, uncertain)
        elif metric == 'dependency_edges' and edges is not None:
            expected_edges = {(ids[edge['from']], ids[edge['to']])
                              for edge in population['dependencies']}
            result = exact(expected_edges, edges, uncertain)
        metrics[metric] = result

    return {'metrics': metrics, 'normalized_coordinates': sorted(packages),
            'normalized_edges': None if edges is None else sorted(edges),
            'unclassified': unclassified, 'incomplete_identities': incomplete}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=LOCKFILES)
    parser.add_argument('sbom', nargs='?', type=Path)
    parser.add_argument('--scan-status', choices=('preparation_failed', 'timeout', 'unsupported_input', 'scan_failed'))
    args = parser.parse_args()
    if (args.sbom is None) == (args.scan_status is None):
        parser.error('provide either an SBOM path or --scan-status')

    home = CASES / args.case
    lockfile = LOCKFILES[args.case]
    expected = read(home / 'expected.json')
    population, = expected['populations']
    report = {'case': args.case, 'population': population['id'],
              'other_case_assertions': sorted(expected.keys() - {'schema_version', 'populations'})}
    if args.scan_status:
        report['scan_status'] = args.scan_status
    else:
        root = project_root(home, lockfile)
        try:
            document = read(args.sbom)
            normalized = normalize(document, population['ecosystem'], lockfile, root)
            report.update(scan_status='completed', **score(population, normalized))
        except FileNotFoundError as error:
            report.update(scan_status='missing_output', error=str(error))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            report.update(scan_status='invalid_output', error=str(error))

    print(json.dumps(report, indent=2))
    statuses = {result['status'] for result in report.get('metrics', {}).values()}
    if 'mismatch' in statuses:
        return 1
    return 0 if statuses == {'pass'} else 2


if __name__ == '__main__':
    raise SystemExit(main())
