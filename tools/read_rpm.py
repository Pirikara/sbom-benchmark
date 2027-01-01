"""Read package headers and local capability edges with the system RPM bindings."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

import rpm


def coordinate(header):
    name, version, release = (header[key] for key in ('name', 'version', 'release'))
    if header.isSource() or not all((name, version, release)):
        raise ValueError('expected a binary RPM header with name, version and release')
    epoch = header['epochnum']
    evr = f'{version}-{release}'
    return name, f'{epoch}:{evr}' if epoch else evr


def package_graph(headers, *, installed):
    records = {coordinate(header): header for header in headers}
    if not records or len(records) != len(headers):
        raise ValueError('expected unique RPM package coordinates')
    if any(header['disturl'] or header['vcs'] for header in headers):
        raise ValueError('unsupported explicit RPM origin')
    provides = {coord: rpm.ds(header, rpm.RPMTAG_PROVIDENAME) for coord, header in records.items()}
    edges = set()
    for source, header in records.items():
        for requirement in rpm.ds(header, rpm.RPMTAG_REQUIRENAME):
            flags = requirement.Flags()
            if flags & rpm.RPMSENSE_RPMLIB:
                continue
            name = requirement.N()
            if requirement.IsRich() or name.startswith('/') or flags & rpm.RPMSENSE_MISSINGOK:
                raise ValueError(f'unsupported RPM requirement {name!r}')
            targets = {coord for coord, capabilities in provides.items()
                       if any(capability.Compare(requirement) for capability in capabilities)}
            if len(targets) > 1 or (installed and not targets):
                raise ValueError(f'expected one RPM provider for {requirement.DNEVR()}')
            edges.update((source, target) for target in targets)
    return {'coordinates': sorted(records), 'edges': sorted(edges)}


def read_graph(path):
    installed = path.name == 'rpmdb.sqlite'
    with tempfile.TemporaryDirectory() as tmp:
        # RPM may create SQLite sidecars. Keep all its database files in scratch.
        rpm.addMacro('_db_backend', 'sqlite')
        rpm.addMacro('_dbpath', tmp)
        if installed:
            shutil.copyfile(path, Path(tmp)/path.name)
        transaction = rpm.TransactionSet()
        if installed:
            headers = list(transaction.dbMatch())
        else:
            with path.open('rb') as file:
                header = transaction.hdrFromFdno(file)
            if header['filenames']:
                raise ValueError('expected a metadata-only RPM archive')
            headers = [header]
        return package_graph(headers, installed=installed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    print(json.dumps(read_graph(parser.parse_args().path)))
