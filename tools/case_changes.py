"""Report changes to existing case IDs between two Git revisions for review."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def read(revision, path):
    return json.loads(subprocess.check_output(['git', 'show', f'{revision}:{path}'], cwd=ROOT))


def classify(before, after):
    changes = []
    if before['target'] != after['target']:
        changes.append('OCI target' if before['target']['kind'] == 'oci-image' else 'fixture input')
    if before['provenance'].get('observed_at') != after['provenance'].get('observed_at'):
        changes.append('observation time')
    if before['expectations'] != after['expectations']:
        changes.append('expectations')
    if before['evidence'] != after['evidence']:
        changes.append('evidence')
    return changes or ['descriptor']


def report(base, head):
    old, new = ({entry['id']: entry for entry in read(rev, 'catalog.json')['cases']}
                for rev in (base, head))
    print('Existing case changes (review input changes for new IDs and corrections for evidence)')
    for cid, entry in sorted(old.items()):
        if cid not in new:
            print(f'{cid}: removed')
        elif entry != new[cid]:
            changes = classify(read(base, entry['path']), read(head, new[cid]['path']))
            print(f"{cid}: {', '.join(changes)}")
    print(f'{len(new.keys() - old.keys())} new IDs')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base')
    parser.add_argument('head', nargs='?', default='HEAD')
    args = parser.parse_args()
    report(args.base, args.head)
