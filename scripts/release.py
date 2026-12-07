#!/usr/bin/env python3
"""Assemble an RC delivery from existing packages and a clean committed tree."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def main():
    version = (ROOT / 'VERSION').read_text().strip()
    product = version.replace('~', '-')
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    if subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT):
        raise SystemExit('commit release inputs before assembling the delivery')
    packages = ROOT / 'build/packages'
    info = json.loads((packages / f'BUILD_INFO_{version}.json').read_text())
    if info['git_commit'] != commit or info['git_dirty']:
        raise SystemExit('build packages from this clean commit first: make package verify-package')
    out = ROOT / 'build/release' / product
    if out.exists():
        raise SystemExit(f'delivery already exists: {out}; preserve accepted artifacts')
    out.mkdir(parents=True)
    for name in (f'trisense-kernel-dkms_{version}_all.deb', f'trisense-tools_{version}_amd64.deb',
                 f'BUILD_INFO_{version}.json'):
        shutil.copy2(packages / name, out / name)
    for name in ('scripts/install.sh', 'scripts/uninstall.sh', 'packaging/lifecycle.py',
                 'packaging/package_guard.py', 'packaging/README.md', 'README.md', 'CHANGELOG.md',
                 'docs/RELEASE_NOTES.md', 'docs/KERNEL_SUPPORT.md', 'docs/PROJ_INTEGRATION.md',
                 'docs/K06_RESULTS.md', 'docs/K05_ARCHITECTURE.md', 'docs/K05_RESULTS.md',
                 'docs/K04_RESULTS.md', 'docs/K03_1_RESULTS.md', 'docs/SDK_UPSTREAM.md',
                 'docs/UPSTREAM.md', 'COPYING'):
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    raw = subprocess.check_output(['git', 'archive', commit], cwd=ROOT)
    with tempfile.TemporaryDirectory(prefix='trisense-release-') as temp:
        tree = Path(temp) / f'trisense-kernel-{product}'
        tree.mkdir()
        with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
            archive.extractall(tree, filter='data')
        # Fixed dependencies and their original notices accompany corresponding source.
        for module in (tree, tree / 'sdk'):
            run('go', 'mod', 'vendor', cwd=module)
        goroot = Path(subprocess.check_output(['go', 'env', 'GOROOT'], text=True).strip())
        shutil.copy2(goroot / 'LICENSE', tree / 'Go-LICENSE')
        (tree / 'GIT_COMMIT').write_text(commit + '\n')
        with tarfile.open(out / f'trisense-kernel-{product}-source.tar.gz', 'w:gz') as archive:
            archive.add(tree, arcname=tree.name)
        with tarfile.open(out / f'trisense-sdk-{product}.tar.gz', 'w:gz') as archive:
            archive.add(tree / 'sdk', arcname=f'trisense-sdk-{product}')
    with tempfile.TemporaryDirectory(prefix='trisense-tools-') as temp:
        run('dpkg-deb', '-x', str(out / f'trisense-tools_{version}_amd64.deb'), temp)
        shutil.copy2(Path(temp) / 'usr/bin/trisense-ctl', out / 'trisense-ctl')
        shutil.copytree(Path(temp) / 'usr/share/doc/trisense-tools', out / 'licenses/trisense-tools')
    manifest = sorted(p for p in out.rglob('*') if p.is_file())
    (out / 'SHA256SUMS').write_text(''.join(
        f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out)}\n' for p in manifest))
    print(f'RELEASE_BUILD=PASS product={product} commit={commit} output={out}')


if __name__ == '__main__':
    main()
