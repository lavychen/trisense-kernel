#!/usr/bin/env python3
"""Exact, offline Ubuntu header-to-source selection. No host-release inference."""
import argparse
import gzip
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def catalog():
    return json.loads((ROOT / 'kernel/baselines.json').read_text())


def select(kdir, kernel=None):
    kdir = Path(kdir).resolve()
    release = re.search(r'^#define UTS_RELEASE "([^"]+)"$',
                        (kdir / 'include/generated/utsrelease.h').read_text(), re.M)
    if not release:
        raise ValueError('Headers have no UTS_RELEASE')
    release = release[1]
    if kernel and kernel != release:
        raise ValueError(f'DKMS target {kernel} differs from Headers {release}')
    if not re.fullmatch(r'(5\.15|6\.8|7\.0)\.0-[0-9]+-generic', release):
        raise ValueError(f'unsupported kernel series/flavor: {release}; only listed Ubuntu generic x86_64 targets')
    config = (kdir / 'include/generated/autoconf.h').read_text()
    for option in ('CONFIG_X86_64', 'CONFIG_64BIT', 'CONFIG_MODULES'):
        if not re.search(rf'^#define {option} 1$', config, re.M):
            raise ValueError(f'unsupported Headers configuration: {option} is required')
    signature = re.search(r'^#define CONFIG_VERSION_SIGNATURE "Ubuntu ([^ ]+)-generic [^"]+"$', config, re.M)
    if not signature:
        raise ValueError('Headers do not identify an official Ubuntu generic source version')
    matches = [b for b in catalog() if b['kernel_release'] == release and b['source_version'] == signature[1]]
    if len(matches) != 1:
        raise ValueError(f'unsupported Ubuntu ABI/source version: {release} ({signature[1]}); no verified snapshot; no nearest-ABI or native WireGuard fallback')
    baseline = matches[0]
    # Both installed and unpacked official Headers carry this package-origin record.
    doc = kdir.parents[1] / 'share/doc' / kdir.name / 'changelog.Debian.gz'
    with gzip.open(doc, 'rt') as stream:
        changelog = stream.readline().strip()
    expected = f"{baseline['source_package']} ({baseline['source_version']}) {baseline['ubuntu_series']};"
    if not changelog.startswith(expected):
        raise ValueError(f'Headers package origin mismatch: {changelog}; expected {expected}')
    for name in ('Module.symvers', 'Makefile', 'scripts/Makefile.build'):
        if not (kdir / name).is_file():
            raise ValueError(f'missing real target Headers file: {name}')
    return baseline


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kdir', required=True)
    parser.add_argument('--kernel', default=None)
    args = parser.parse_args()
    try:
        print(json.dumps(select(args.kdir, args.kernel), sort_keys=True))
    except (OSError, ValueError, KeyError) as error:
        print(f'SOURCE_SELECTOR=UNSUPPORTED: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
