#!/usr/bin/env python3
"""Explicit apt lifecycle front end. DKMS operations belong to dh_dkms."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import package_guard

PACKAGES = ('trisense-kernel-dkms', 'trisense-tools')


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def installed():
    result = {}
    for package in PACKAGES:
        p = subprocess.run(['dpkg-query', '-W', '-f=${db:Status-Status} ${Version}', package],
                           capture_output=True, text=True)
        result[package] = p.stdout.strip() if p.returncode == 0 else 'absent'
    return result


def report():
    print('DISK_PACKAGES=' + json.dumps(installed()), flush=True)
    if package_guard.loaded():
        values = {name: (Path('/sys/module/trisense') / name).read_text().strip()
                  for name in ('version', 'srcversion')}
        print('RUNNING_MODULE=' + json.dumps(values) +
              ' (upstream metadata; exact package origin is not exposed by the frozen module)', flush=True)
        print('RELOAD_REQUIRED: disk upgrades do not replace the running module.', flush=True)
    else:
        print('RUNNING_MODULE=not loaded', flush=True)


def checksums(directory):
    manifest = directory / 'SHA256SUMS'
    require(manifest.is_file(), 'missing SHA256SUMS')
    verified = set()
    for line in manifest.read_text().splitlines():
        digest, name = line.split('  ', 1)
        relative = Path(name)
        require(re.fullmatch('[0-9a-f]{64}', digest) and not relative.is_absolute() and
                '..' not in relative.parts, 'unsafe checksum manifest')
        path = directory / relative
        require(path.is_file() and not path.is_symlink(), f'missing/unsafe artifact: {name}')
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, f'SHA256 mismatch: {name}')
        verified.add(name)
    print('CHECKSUM_STATUS=PASS (integrity only; use a trusted distribution channel)', flush=True)
    return verified


def check_system():
    release = dict(line.split('=', 1) for line in Path('/etc/os-release').read_text().splitlines() if '=' in line)
    require(release.get('ID', '').strip('"') == 'ubuntu' and
            release.get('VERSION_ID', '').strip('"') in ('22.04', '24.04'), 'requires Ubuntu 22.04 or 24.04')
    require(platform.machine() == 'x86_64' and output('dpkg', '--print-architecture') == 'amd64',
            'requires x86_64 / amd64')
    kernel = platform.release()
    headers = Path('/lib/modules') / kernel / 'build'
    require((headers / 'Module.symvers').is_file() and (headers / 'include').is_dir(),
            f'missing matching kernel headers: linux-headers-{kernel}')
    for command in ('dkms', 'make', 'gcc', 'ld', 'patch', 'modinfo', 'depmod', 'ip', 'nsenter', 'apt-get'):
        require(shutil.which(command), f'missing dependency: {command}; install explicitly with apt')
    config = Path('/boot') / f'config-{kernel}'
    require(config.is_file(), 'cannot inspect target kernel signing configuration')
    lockdown = Path('/sys/kernel/security/lockdown')
    state = lockdown.read_text().strip() if lockdown.exists() else 'unavailable'
    enforced = 'CONFIG_MODULE_SIG_FORCE=y' in config.read_text() or (
        state != 'unavailable' and '[none]' not in state)
    print('LOCKDOWN=' + state, flush=True)
    if shutil.which('mokutil'):
        p = subprocess.run(['mokutil', '--sb-state'], capture_output=True, text=True)
        print('SECURE_BOOT=' + (p.stdout + p.stderr).strip(), flush=True)
        enforced = enforced or 'SecureBoot enabled' in p.stdout
    require(not enforced, 'signature enforcement/Secure Boot requires administrator-provisioned trusted '
            'DKMS signing and validation; this deployment environment is not yet validated')
    print('MODULE_SIGNING=system DKMS mechanism; no key enrollment or policy change', flush=True)
    frameworks = [Path('/etc/dkms/framework.conf'),
                  *Path('/etc/dkms/framework.conf.d').glob('*.conf')]
    for framework in frameworks:
        if framework.exists():
            for line in framework.read_text().splitlines():
                key, separator, value = line.partition('#')[0].partition('=')
                if separator and key.strip() == 'modprobe_on_install':
                    require(not value.strip().strip('\"\x27'),
                            'DKMS modprobe_on_install is nonempty; automatic loading conflicts with this installer')


def install(args):
    check_system()
    directory = args.directory.resolve()
    verified = checksums(directory)
    versions = {p.name.removeprefix('trisense-kernel-dkms_').removesuffix('_all.deb')
                for p in directory.glob('trisense-kernel-dkms_*_all.deb')}
    version = args.version
    if version is None:
        require(len(versions) == 1, 'select --version when delivery directory contains multiple candidates')
        version = next(iter(versions))
    require(re.fullmatch(r'(?:0\.[0-9]+\.[0-9]+|1\.0\.0)~rc[0-9]+', version), 'invalid candidate version')
    artifacts = [directory / f'{PACKAGES[0]}_{version}_all.deb',
                 directory / f'{PACKAGES[1]}_{version}_amd64.deb']
    for package, artifact, arch in zip(PACKAGES, artifacts, ('all', 'amd64')):
        require(artifact.name in verified, f'unverified package: {artifact.name}')
        require(output('dpkg-deb', '-f', str(artifact), 'Package') == package and
                output('dpkg-deb', '-f', str(artifact), 'Version') == version and
                output('dpkg-deb', '-f', str(artifact), 'Architecture') == arch, 'package metadata mismatch')
    # Inspect the new package BEFORE apt can invoke the old prerm/remove.
    import tempfile
    with tempfile.TemporaryDirectory(prefix='trisense-candidate-') as temp:
        subprocess.run(['dpkg-deb', '-x', str(artifacts[0]), temp], check=True)
        source = Path(temp) / 'usr/src' / f'trisense-{version}'
        subprocess.run(['python3', str(source / 'scripts/source_selector.py'),
                        '--kdir', str(Path('/lib/modules') / platform.release() / 'build'),
                        '--kernel', platform.release()], check=True)
    package_guard.guard('upgrade')
    print('BEFORE_INSTALL', flush=True)
    report()
    for package, status in installed().items():
        if status.startswith('installed '):
            old = status.split()[1]
            require(subprocess.run(['dpkg', '--compare-versions', version, 'ge', old]).returncode == 0,
                    'downgrade requires an explicit standard apt --allow-downgrades recovery command')
    # Dependencies must be installed and recorded separately; this only installs the two local packages.
    for dependency in ('dkms', 'build-essential', 'python3', 'patch', 'kmod', 'iproute2', 'util-linux'):
        require(output('dpkg-query', '-W', '-f=${db:Status-Status}', dependency) == 'installed',
                f'missing dependency {dependency}; install and record it explicitly')
    subprocess.run(['apt-get', 'install', '-y', '--no-remove', '--no-install-recommends',
                    *map(str, artifacts)], check=True)
    status = output('dkms', 'status', '-m', 'trisense', '-v', version, '-k', platform.release())
    require(': installed' in status, 'DKMS install did not complete; inspect retained DKMS make.log')
    require(all(s == f'installed {version}' for s in installed().values()), 'packages are not fully configured')
    filename = output('modinfo', '-n', 'trisense')
    require('/updates/dkms/' in filename, 'modinfo did not select the DKMS-installed module')
    print('DKMS_STATUS=' + status + '\nDISK_MODULE=' + filename +
          '\nDISK_MODULE_VERSION=' + output('modinfo', '-F', 'version', 'trisense') +
          '\nDISK_MODULE_SRCVERSION=' + output('modinfo', '-F', 'srcversion', 'trisense') +
          '\nDISK_MODULE_SIGNER=' + output('modinfo', '-F', 'signer', 'trisense'), flush=True)
    cli = output('/usr/bin/trisense-ctl', 'version')
    require(cli.startswith(f'trisense-ctl {version} '), 'installed CLI version mismatch')
    print(cli, flush=True)
    report()
    print('INSTALL_STATUS=PASS; module loading and interface creation require explicit separate commands', flush=True)


def uninstall(args):
    package_guard.guard('purge' if args.purge else 'remove')
    report()
    present = [name for name, status in installed().items()
               if status != 'absent' and not status.startswith('not-installed')]
    if present:
        subprocess.run(['apt-get', 'purge' if args.purge else 'remove', '-y', *present], check=True)
    require(not output('dkms', 'status', '-m', 'trisense'), 'trisense DKMS registration remains')
    require(not any(s.startswith('installed ') for s in installed().values()), 'package removal incomplete')
    report()
    print('UNINSTALL_STATUS=PASS; shared dependencies and customer configuration retained', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    install_parser = commands.add_parser('install')
    install_parser.add_argument('directory', type=Path, help='delivery directory containing SHA256SUMS')
    install_parser.add_argument('--version')
    uninstall_parser = commands.add_parser('uninstall')
    uninstall_parser.add_argument('--purge', action='store_true')
    args = parser.parse_args()
    require(os.geteuid() == 0, 'run explicitly with normal root/sudo authentication')
    (install if args.action == 'install' else uninstall)(args)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f'{type(exc).__name__}: {exc}', file=sys.stderr)
        print('LIFECYCLE_STATUS=FAIL; package/DKMS errors are retained, inspect apt and DKMS logs', file=sys.stderr)
        sys.exit(1)
