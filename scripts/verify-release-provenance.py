#!/usr/bin/env python3
"""Authenticate pinned source archives via Ubuntu Archive signed Sources indexes.

Uses explicit official current/historical indexes, not uploader keyserver trust.
Only the WireGuard/license scope is reconstructed; never extracts a full kernel.
"""
import gzip
import hashlib
import json
import lzma
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'build/k06/provenance'
EVIDENCE = ROOT / 'docs/validation/k06/provenance'
KEYRING = '/usr/share/keyrings/ubuntu-archive-keyring.gpg'
INDEXES = {
    'noble-updates': 'https://archive.ubuntu.com/ubuntu/dists/noble-updates/',
    'jammy-updates': 'https://archive.ubuntu.com/ubuntu/dists/jammy-updates/',
    'jammy-proposed': 'https://archive.ubuntu.com/ubuntu/dists/jammy-proposed/',
    'noble-20260601': 'https://snapshot.ubuntu.com/ubuntu/20260601T120000Z/dists/noble-updates/',
    'noble-20260825': 'https://snapshot.ubuntu.com/ubuntu/20260825T120000Z/dists/noble-updates/',
}
TARGETS = {
    'noble-155': ('noble-updates', 'build/k03-source-6.8'),
    'noble-124': ('noble-20260601', 'build/k03.1/noble-124'),
    'noble-70': ('noble-20260825', 'build/k06/provenance/noble-70'),
    'jammy-515': ('jammy-updates', 'build/k03.1/jammy-515'),
    'jammy-68': ('jammy-proposed', 'build/k03.1/jammy-68'),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fetch(url, path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=180) as response, path.open('wb') as output:
            shutil.copyfileobj(response, output)
    return path.read_bytes()


def fields(paragraph):
    result = {}
    key = None
    for line in paragraph.splitlines():
        if line.startswith(' '):
            result[key] += '\n' + line
        elif ': ' in line or line.endswith(':'):
            key, value = line.split(':', 1)
            result[key] = value.strip()
    return result


def scope(name):
    return name.startswith('drivers/net/wireguard/') or name in (
        'include/uapi/linux/wireguard.h', 'COPYING',
        'LICENSES/preferred/GPL-2.0', 'LICENSES/exceptions/Linux-syscall-note')


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    indexes = {}
    for name, url in INDEXES.items():
        release = fetch(url + 'InRelease', CACHE / (name + '.InRelease'))
        raw = fetch(url + 'main/source/Sources.xz', CACHE / (name + '.Sources.xz'))
        subprocess.run(['gpgv', '--keyring', KEYRING, str(CACHE / (name + '.InRelease'))], check=True)
        entries = re.search(rb'\nSHA256:\n((?: [^\n]+\n)+)', release)[1].decode().splitlines()
        expected = next(line.split() for line in entries if line.split()[2] == 'main/source/Sources.xz')
        assert expected[:2] == [sha(raw), str(len(raw))], name
        indexes[name] = [fields(p) for p in lzma.decompress(raw).decode().split('\n\n')]
        shutil.copy2(CACHE / (name + '.InRelease'), EVIDENCE)
        shutil.copy2(CACHE / (name + '.Sources.xz'), EVIDENCE)
        print(f'SIGNED_INDEX=PASS {name} sha256={sha(raw)} url={url}', flush=True)
    catalog = json.loads((ROOT / 'kernel/baselines.json').read_text())
    results = []
    for b in catalog:
        name, directory = TARGETS[b['id']]
        info = json.loads((ROOT / b['provenance']).read_text())
        record = next(p for p in indexes[name] if p.get('Package') == b['source_package'] and p.get('Version') == b['source_version'])
        sums = {filename: (digest, int(size)) for digest, size, filename in
                (line.split() for line in record['Checksums-Sha256'].splitlines() if line.strip())}
        directory = ROOT / directory
        archives = []
        for filename, original in info['archives'].items():
            data = fetch(info['source_package_base_url'] + filename, directory / filename)
            assert sums[filename] == (sha(data), len(data)) == (original['sha256'], original['size']), filename
            archives.append(directory / filename)
        filename = f'{b["source_package"]}_{b["source_version"]}.dsc'
        existing = directory / filename
        if not existing.exists() and (directory / 'source.dsc').exists():
            existing = directory / 'source.dsc'
        dsc = fetch(info['source_package_base_url'] + filename, existing)
        assert sums[filename] == (sha(dsc), len(dsc)), filename
        assert sha(dsc) == info.get('dsc_sha256', info.get('dsc', {}).get('sha256'))
        (EVIDENCE / (b['id'] + '.dsc')).write_bytes(dsc)
        # Reconstruct only imported scope from authenticated archives, then compare every byte.
        with tempfile.TemporaryDirectory(prefix='trisense-provenance-') as temp:
            tree = Path(temp)
            with tarfile.open(next(p for p in archives if '.orig.' in p.name)) as archive:
                for member in archive:
                    relative = member.name.split('/', 1)[-1]
                    if member.isfile() and scope(relative):
                        target = tree / relative
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(archive.extractfile(member).read())
            diff = gzip.open(next(p for p in archives if '.diff.' in p.name), 'rt').read()
            chunks = re.split(r'(?m)(?=^--- [^\n]+\n\+\+\+ )', diff)
            selected = [c for c in chunks if c.startswith('--- ') and scope(c.splitlines()[1].split()[1].split('/', 1)[1])]
            patch = tree / 'distribution.patch'
            patch.write_text(''.join(selected))
            subprocess.run(['patch', '--batch', '--fuzz=0', '-p1', '-i', str(patch)], cwd=tree, check=True)
            patch.unlink()
            actual = {str(p.relative_to(tree)): sha(p.read_bytes()) for p in tree.rglob('*') if p.is_file()}
            expected = {path: digest for digest, path in (line.split('  ', 1) for line in (ROOT / b['manifest']).read_text().splitlines())}
            assert actual == expected, b['id']
            assert all((ROOT / b['upstream'] / path).read_bytes() == (tree / path).read_bytes() for path in expected)
        result = dict(id=b['id'], source_package=b['source_package'], source_version=b['source_version'],
                      index=name, index_url=INDEXES[name], archives='AUTHENTICATED_SHA256_PASS',
                      reconstructed_files=len(expected), pristine_bytes='PASS',
                      uploader_dsc_signature='NOT_VERIFIED; replaced by Ubuntu Archive signed index authentication')
        results.append(result)
        print('SOURCE_PROVENANCE=PASS ' + json.dumps(result), flush=True)
    (EVIDENCE / 'RESULTS.json').write_text(json.dumps(results, indent=2) + '\n')


if __name__ == '__main__':
    main()
