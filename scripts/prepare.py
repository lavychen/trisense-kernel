#!/usr/bin/env python3
"""Verify pristine snapshots, then brand the selected disposable build tree."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from source_selector import ROOT, catalog, select

# The original K03 snapshot remains at its original path, byte for byte.
UPSTREAM = ROOT / 'kernel/upstream'


def check_sources(baseline=None):
    results = {}
    for b in ([baseline] if baseline else catalog()):
        upstream = ROOT / b['upstream']
        expected = dict((name, digest) for digest, name in
                        (line.split('  ', 1) for line in (ROOT / b['manifest']).read_text().splitlines()))
        actual = {str(p.relative_to(upstream)): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in upstream.rglob('*') if p.is_file()}
        if actual != expected:
            raise ValueError(f"pristine source differs from {b['manifest']}")
        results.update({b['id'] + '/' + name: digest for name, digest in expected.items()})
    return results


def stage(destination, baseline=None):
    b = baseline or next(b for b in catalog() if b['id'] == 'noble-155')
    upstream = ROOT / b['upstream']
    shutil.copytree(upstream / 'drivers/net/wireguard', destination)
    header = destination / 'include/uapi/linux/wireguard.h'
    header.parent.mkdir(parents=True)
    shutil.copy2(upstream / 'include/uapi/linux/wireguard.h', header)
    subprocess.run(['patch', '--batch', '--fuzz=0', '--no-backup-if-mismatch', '-p1', '-i', str(ROOT / b['patch'])],
                   cwd=destination, check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--kdir', required=True)
    parser.add_argument('--kernel')
    args = parser.parse_args()
    try:
        baseline = select(args.kdir, args.kernel)
        check_sources(baseline)
        target = ROOT / 'build/module'
        shutil.rmtree(target, ignore_errors=True)
        stage(target, baseline)
        (target / 'SOURCE_SELECTION.json').write_text(json.dumps(baseline, indent=2) + '\n')
        print('SOURCE_SELECTOR=PASS ' + json.dumps(baseline, sort_keys=True))
    except (OSError, ValueError) as error:
        raise SystemExit('SOURCE_SELECTOR=UNSUPPORTED: ' + str(error))
