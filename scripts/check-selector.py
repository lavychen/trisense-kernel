#!/usr/bin/env python3
"""Exercise supported and rejected targets using real installed/unpacked Headers."""
import argparse
from pathlib import Path
from source_selector import select

parser = argparse.ArgumentParser()
parser.add_argument('--supported', action='append', default=[])
parser.add_argument('--unsupported', action='append', default=[])
args = parser.parse_args()
for kdir in args.supported:
    b = select(kdir)
    print(f"SELECTOR_ACCEPT=PASS {b['kernel_release']} => {b['id']}")
    try:
        select(kdir, b['kernel_release'] + '-mismatch')
    except ValueError as error:
        print('SELECTOR_RELEASE_MISMATCH=PASS ' + str(error))
    else:
        raise SystemExit('FAIL: accepted a mismatched DKMS release')
for kdir in args.unsupported:
    try:
        select(kdir)
    except ValueError as error:
        print('SELECTOR_REJECT=PASS ' + str(error))
    else:
        raise SystemExit('FAIL: accepted an unlisted real kernel')
