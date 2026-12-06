#!/usr/bin/env python3
"""Check the pinned source and apply the product patch to a disposable build tree."""
import hashlib
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / 'kernel/upstream'
PATCH = ROOT / 'kernel/patches/0001-trisense-identity-and-external-build.patch'


def check_sources():
    expected = {}
    for line in (ROOT / 'kernel/SOURCES.sha256').read_text().splitlines():
        digest, name = line.split('  ', 1)
        expected[name] = digest
    actual = {str(p.relative_to(UPSTREAM)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in UPSTREAM.rglob('*') if p.is_file()}
    if actual != expected:
        raise SystemExit('FAIL: pristine source differs from kernel/SOURCES.sha256')
    return expected


def stage(destination):
    shutil.copytree(UPSTREAM / 'drivers/net/wireguard', destination)
    header = destination / 'include/uapi/linux/wireguard.h'
    header.parent.mkdir(parents=True)
    shutil.copy2(UPSTREAM / 'include/uapi/linux/wireguard.h', header)
    subprocess.run(['patch', '--batch', '--fuzz=0', '-p1', '-i', str(PATCH)],
                   cwd=destination, check=True)


if __name__ == '__main__':
    check_sources()
    target = ROOT / 'build/module'
    shutil.rmtree(target, ignore_errors=True)
    stage(target)
