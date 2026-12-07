#!/usr/bin/env python3
"""Build real Debian binaries in a disposable, Git-independent source copy."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/packages'


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def main():
    kind = sys.argv[1]
    version = os.environ.get('PACKAGE_VERSION', (ROOT / 'VERSION').read_text().strip())
    if not re.fullmatch(r'(?:0\.[0-9]+\.[0-9]+|1\.0\.0)~rc[0-9]+', version):
        raise SystemExit('candidate version must be 0.x.y~rcN or 1.0.0~rcN')
    jobs = os.environ.get('JOBS', '2')
    if jobs not in ('1', '2', '3', '4'):
        raise SystemExit('JOBS must be 1..4')
    for executable in ('dh', 'dh_dkms', 'dpkg-buildpackage', 'python3', 'patch'):
        if not shutil.which(executable):
            raise SystemExit(f'missing build dependency: {executable}')
    if kind != 'kernel' and not shutil.which('go'):
        raise SystemExit('missing Go >= 1.22')
    run(sys.executable, '-c', 'import sys; sys.path.insert(0, "scripts"); import prepare; prepare.check_sources()', cwd=ROOT)
    work = ROOT / 'build/package-work' / version
    shutil.rmtree(work, ignore_errors=True)
    source = work / 'source'
    source.mkdir(parents=True)
    # Explicit allowlist: never copy build/, Git metadata, keys or local logs.
    for name in ('kernel', 'scripts', 'packaging', 'sdk', 'cmd', 'docs'):
        shutil.copytree(ROOT / name, source / name,
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'validation'))
    for name in ('COPYING', 'UPSTREAM_VERSION', 'go.mod', 'go.sum', 'README.md', 'Makefile', 'CHANGELOG.md'):
        shutil.copy2(ROOT / name, source / name)
    shutil.copytree(ROOT / 'packaging/debian', source / 'debian')
    selector = (ROOT / 'scripts/source_selector.py').read_text()
    selector = selector.replace("ROOT = Path(__file__).resolve().parents[1]", "ROOT = Path('/')")
    selector = selector.replace("return json.loads((ROOT / 'kernel/baselines.json').read_text())",
                                'return ' + repr(json.loads((ROOT / 'kernel/baselines.json').read_text())))
    selector = selector.replace("parser.add_argument('--kdir', required=True)",
                                "parser.add_argument('--kdir', default='/lib/modules/' + __import__('platform').release() + '/build')")
    preinst = source / 'debian/trisense-kernel-dkms.preinst'
    preinst.write_text(preinst.read_text().replace('@SOURCE_PREFLIGHT@', selector))
    (source / 'VERSION').write_text(version + '\n')
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    dirty = bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT))
    (source / 'GIT_COMMIT').write_text(commit + ('+dirty' if dirty else '') + '\n')
    info = {'product_version': version.replace('~', '-'),
            'package_version': version, 'git_commit': commit, 'git_dirty': dirty,
            'kernel_module_version': '1.0.0 (frozen upstream WIREGUARD_VERSION)',
            'upstream_commit': json.loads((ROOT / 'UPSTREAM_VERSION').read_text())['commit'],
            'build_time_utc': datetime.now(timezone.utc).isoformat(),
            'candidate_target': 'Ubuntu 22.04/24.04 x86_64 generic; exact kernel/baselines.json entries only',
            'source_baselines': json.loads((ROOT / 'kernel/baselines.json').read_text()),
            'build_evidence': 'docs/K03_1_RESULTS.md',
            'runtime_validated_target': None,
            'jobs': int(jobs)}
    (source / 'BUILD_INFO.json').write_text(json.dumps(info, indent=2) + '\n')
    (source / 'debian/changelog').write_text(
        f'trisense-kernel ({version}) noble; urgency=medium\n\n'
        '  * Release candidate packaging; exact source selector and SDK/CLI unchanged.\n\n'
        ' -- TRISENSE Kernel Access maintainers <trisense@localhost>  Mon, 07 Dec 2026 00:00:00 +0800\n')
    (source / 'debian/rules').chmod(0o755)
    env = dict(os.environ, JOBS=jobs, GOMAXPROCS=jobs, DEB_BUILD_OPTIONS=f'parallel={jobs}',
               DPKG_DEB_THREADS_MAX=jobs)
    mode = {'all': '-b', 'kernel': '-A', 'tools': '-B'}[kind]
    # Dependencies are checked explicitly above; Go may be installed outside dpkg.
    run('dpkg-buildpackage', mode, '-us', '-uc', '-d', cwd=source, env=env)
    OUT.mkdir(parents=True, exist_ok=True)
    for artifact in work.glob('*.deb'):
        shutil.copy2(artifact, OUT / artifact.name)
    (OUT / f'BUILD_INFO_{version}.json').write_text(json.dumps(info, indent=2) + '\n')
    for name in ('scripts/install.sh', 'scripts/uninstall.sh', 'packaging/lifecycle.py',
                 'packaging/package_guard.py', 'packaging/README.md'):
        destination = OUT / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, destination)
    paths = sorted(p for p in OUT.rglob('*') if p.is_file() and p.name != 'SHA256SUMS')
    (OUT / 'SHA256SUMS').write_text(''.join(
        f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(OUT)}\n' for p in paths))
    print(f'PACKAGE_BUILD=PASS version={version} kind={kind} output=build/packages/')


if __name__ == '__main__':
    main()
