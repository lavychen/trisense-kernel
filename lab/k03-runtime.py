#!/usr/bin/env python3
"""Explicit authorized VMware K03 acceptance, never invoked by Make.

Only package-installed module/CLI are used. Restores an initially absent
TRISENSE installation; refuses other starting states rather than replacing them.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'build/k03-runtime'
SPEC = importlib.util.spec_from_file_location('k02', ROOT / 'lab/k02-runtime.py')
k02 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(k02)
k01 = k02.k01
OLD, NEW = '0.3.0~rc2', (ROOT / 'VERSION').read_text().strip()
NS_A, NS_B = 'tri-k03-a', 'tri-k03-b'
FIELDS = ('DKMS_REGISTER_STATUS', 'DKMS_BUILD_STATUS', 'DKMS_INSTALL_STATUS',
          'MODULE_LOAD_STATUS', 'INSTALLED_CLI_STATUS', 'ENCRYPTED_CONNECTIVITY',
          'REINSTALL_STATUS', 'UPGRADE_STATUS', 'ACTIVE_INTERFACE_PROTECTION',
          'DKMS_REBUILD_STATUS', 'UNINSTALL_STATUS', 'NATIVE_ISOLATION',
          'KERNEL_HEALTH', 'RESOURCE_CLEANUP')
RESULT = dict.fromkeys(FIELDS, 'NOT_RUN')
OWNED = []


def log(message):
    print(message, flush=True)


def run(*args, fail=False, timeout=600):
    log('$ ' + ' '.join(map(str, args)))
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True, cwd='/',
                       env=dict(os.environ, DEBIAN_FRONTEND='noninteractive'), timeout=timeout)
    if p.stdout:
        log(p.stdout.rstrip())
    if p.stderr:
        log(p.stderr.rstrip())
    k02.require((p.returncode != 0) if fail else (p.returncode == 0),
                f'{args[0]} unexpected exit {p.returncode}')
    return p.stdout + p.stderr


def kernel_log(label):
    data = subprocess.check_output(['dmesg', '--raw'], text=True)
    (BASE / f'dmesg-{label}.log').write_text(data)
    log(f'KERNEL_LOG_{label.upper()}_SHA256=' + hashlib.sha256(data.encode()).hexdigest())
    return data.splitlines()


def package_status(version):
    status = run('dkms', 'status', '-m', 'trisense', '-v', version, '-k', os.uname().release)
    k02.require(': installed' in status and len(status.strip().splitlines()) == 1, 'DKMS state')
    for package in ('trisense-kernel-dkms', 'trisense-tools'):
        k02.require(run('dpkg-query', '-W', '-f=${db:Status-Status} ${Version}', package).strip()
                    == f'installed {version}', 'dpkg state')


def main():
    log('K03_RUNTIME_DATE=' + datetime.now(ZoneInfo('Asia/Shanghai')).isoformat())
    k02.require(os.geteuid() == 0, 'BLOCKED: explicit normal root authentication required')
    k02.require(run('systemd-detect-virt').strip() == 'vmware', 'not authorized VMware')
    k02.require(os.uname().release == '6.8.0-155-generic', 'BLOCKED: requires separately authorized 6.8 GA VM')
    k02.require(not Path('/sys/module/trisense').exists() and not Path('/usr/bin/trisense-ctl').exists(),
                'pre-existing TRISENSE module or CLI; refusing to change')
    k02.require(not run('dkms', 'status', '-m', 'trisense').strip(), 'pre-existing trisense DKMS')
    existing_ns = set(run('ip', 'netns', 'list').splitlines())
    k02.require(not any(line.split()[0] in (NS_A, NS_B) for line in existing_ns), 'reserved namespace exists')
    for package in ('trisense-kernel-dkms', 'trisense-tools'):
        p = subprocess.run(['dpkg-query', '-W', '-f=${db:Status-Status}', package], capture_output=True, text=True)
        k02.require(p.stdout.strip() != 'installed', 'pre-existing package')
    BASE.mkdir(parents=True, exist_ok=True)
    baseline = dict(modules=k01.modules(), links=k01.stable_links(k01.links()),
                    families=k01.families(), namespaces=existing_ns, log=kernel_log('before'),
                    taint=int(Path('/proc/sys/kernel/tainted').read_text()), slabs=k01.slab_references())
    native_path = run('modinfo', '-n', 'wireguard').strip()
    native_hash = hashlib.sha256(Path(native_path).read_bytes()).hexdigest()
    log('BASELINE_TAINT=' + str(baseline['taint']))
    delivery = None
    secrets = None
    success = False
    try:
        delivery = Path(tempfile.mkdtemp(prefix='trisense-k03-delivery-', dir='/var/tmp'))
        shutil.copytree(ROOT / 'build/packages', delivery, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        log('INDEPENDENT_DELIVERY=' + str(delivery))
        install = delivery / 'scripts/install.sh'
        uninstall = delivery / 'scripts/uninstall.sh'
        run(install, delivery, '--version', OLD)
        k02.require('trisense' not in k01.modules(), 'installer loaded module')
        package_status(OLD)
        for field in ('DKMS_REGISTER_STATUS', 'DKMS_BUILD_STATUS', 'DKMS_INSTALL_STATUS'):
            RESULT[field] = 'PASS'
        k02.require(run('/usr/bin/trisense-ctl', 'version').startswith(f'trisense-ctl {OLD} '), 'installed CLI')
        # A real reinstall re-executes the standard dpkg/dh_dkms lifecycle.
        run('apt-get', 'install', '--reinstall', '-y', '--no-install-recommends',
            delivery / f'trisense-kernel-dkms_{OLD}_all.deb',
            delivery / f'trisense-tools_{OLD}_amd64.deb')
        run(install, delivery, '--version', OLD)
        package_status(OLD)
        RESULT['REINSTALL_STATUS'] = 'PASS'
        run('modprobe', 'wireguard')
        run('modprobe', 'trisense')
        k02.require('/updates/dkms/' in run('modinfo', '-n', 'trisense'), 'not package module')
        k02.require(k01.families()['trisense']['id'] != k01.families()['wireguard']['id'], 'family collision')
        RESULT['MODULE_LOAD_STATUS'] = 'PASS'
        for ns in (NS_A, NS_B):
            run('ip', 'netns', 'add', ns)
            OWNED.append(ns)
            run('ip', '-n', ns, 'link', 'set', 'lo', 'up')
        run('ip', '-n', NS_A, 'link', 'add', 'wg-k03', 'type', 'wireguard')
        native_links = json.loads(run('ip', '-n', NS_A, '-j', '-d', 'link', 'show', 'wg-k03'))
        # Reuse K02 CLI helpers, secret handling and exact transport/ping acceptance.
        k02.CLI = Path('/usr/bin/trisense-ctl')
        k02.NS_A, k02.NS_B = NS_A, NS_B
        secrets = Path(tempfile.mkdtemp(prefix='secrets-', dir=BASE))
        pubs = []
        for i, ns in enumerate((NS_A, NS_B)):
            private = k02.run(k02.CLI, 'genkey', secret_output=True).strip()
            k02.SECRETS.append(private)
            key = secrets / f'{i}.key'
            key.write_text(private + '\n')
            key.chmod(0o600)
            pubs.append(k02.run(k02.CLI, 'pubkey', input=private + '\n').strip())
            k02.ctl(ns, 'create')
            k02.ctl(ns, 'set', '--private-key-file', key, '--listen-port', str(43201 + i))
        for ns, pub, endpoint, allowed, keepalive in (
            (NS_A, pubs[1], '192.0.2.2:43202', '198.18.0.2/32', '5'),
            (NS_B, pubs[0], '192.0.2.1:43201', '198.18.0.1/32', '0')):
            k02.ctl(ns, 'set', '--peer', pub, '--endpoint', endpoint,
                    '--allowed-ips', allowed, '--keepalive', keepalive)
        k02.verify_connectivity()
        RESULT['INSTALLED_CLI_STATUS'] = 'PASS'
        RESULT['ENCRYPTED_CONNECTIVITY'] = 'PASS'
        # Guard must find interfaces inside named namespaces, even though the host has none.
        message = run(install, delivery, '--version', NEW, fail=True)
        k02.require('active trisense interfaces' in message, 'missing upgrade guard')
        message = run(uninstall, fail=True)
        k02.require('active trisense interfaces' in message, 'missing uninstall guard')
        # Direct dpkg removal exercises the packaged maintainer guard as well.
        message = run('dpkg', '--remove', 'trisense-kernel-dkms', fail=True)
        k02.require('active trisense interfaces' in message, 'maintainer guard missing')
        package_status(OLD)
        k02.require(k02.status(NS_A)['up'] and k02.status(NS_B)['up'], 'guard altered active links')
        RESULT['ACTIVE_INTERFACE_PROTECTION'] = 'PASS'
        for ns in (NS_A, NS_B):
            k02.ctl(ns, 'down')
            k02.ctl(ns, 'delete')
        running = {name: (Path('/sys/module/trisense') / name).read_text()
                   for name in ('version', 'srcversion')}
        upgrade = run(install, delivery, '--version', NEW)
        package_status(NEW)
        k02.require('RELOAD_REQUIRED' in upgrade and all(
            (Path('/sys/module/trisense') / name).read_text() == value for name, value in running.items()),
            'running/disk upgrade distinction')
        k02.require(not run('dkms', 'status', '-m', 'trisense', '-v', OLD).strip(), 'old DKMS remains')
        RESULT['UPGRADE_STATUS'] = 'PASS'
        # Explicit maintenance reload, then DKMS rebuild from installed sources in cwd=/.
        run('modprobe', '-r', 'trisense')
        run('modprobe', 'trisense')
        k02.require(k02.run(k02.CLI, 'version').startswith(f'trisense-ctl {NEW} '), 'new installed CLI')
        run('modprobe', '-r', 'trisense')
        run('dkms', 'remove', '-m', 'trisense', '-v', NEW, '-k', os.uname().release)
        run('dkms', 'build', '-m', 'trisense', '-v', NEW, '-k', os.uname().release, '-j', '2')
        run('dkms', 'install', '-m', 'trisense', '-v', NEW, '-k', os.uname().release)
        package_status(NEW)
        run('modprobe', 'trisense')
        run('modprobe', '-r', 'trisense')
        RESULT['DKMS_REBUILD_STATUS'] = 'PASS'
        run(uninstall)  # remove
        k02.require(not run('dkms', 'status', '-m', 'trisense').strip(), 'DKMS remains after remove')
        run(uninstall, '--purge')
        k02.require(not list(Path('/usr/src').glob('trisense-*')), 'installed source remains')
        k02.require(not list(Path('/lib/modules').glob('*/updates/dkms/trisense.ko*')), 'installed module remains')
        k02.require(not Path('/usr/bin/trisense-ctl').exists(), 'CLI remains')
        RESULT['UNINSTALL_STATUS'] = 'PASS'
        k02.require(k01.stable_links(json.loads(run('ip', '-n', NS_A, '-j', '-d', 'link', 'show', 'wg-k03')))
                    == k01.stable_links(native_links), 'native interface changed')
        k02.require('wireguard' in k01.modules() and 'wireguard' in k01.families(), 'native module affected')
        k02.require(hashlib.sha256(Path(native_path).read_bytes()).hexdigest() == native_hash,
                    'native module disk changed')
        RESULT['NATIVE_ISOLATION'] = 'PASS'
        success = True
    except BaseException as exc:
        log('RUNTIME_FAILURE=' + str(exc))
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        errors = []
        for ns in reversed(OWNED):
            try:
                k02.require(not run('ip', 'netns', 'pids', ns).strip(), 'namespace processes remain')
                run('ip', 'netns', 'del', ns)
            except BaseException as exc:
                errors.append(str(exc))
        if secrets:
            shutil.rmtree(secrets)
        try:
            if 'trisense' in k01.modules():
                run('modprobe', '-r', 'trisense')
            # Restore initially absent packages, even on a failed stage.
            run(ROOT / 'scripts/uninstall.sh', '--purge')
            for name in k01.MODULES_TO_CLEAN:
                if name not in baseline['modules'] and name in k01.modules():
                    run('rmmod', name)
            k02.require(k01.modules() == baseline['modules'], 'modules differ from baseline')
            k02.require(k01.stable_links(k01.links()) == baseline['links'], 'host links changed')
            k02.require(k01.families() == baseline['families'], 'families differ from baseline')
            k02.require(set(run('ip', 'netns', 'list').splitlines()) == baseline['namespaces'], 'namespaces remain')
            k02.require(not run('dkms', 'status', '-m', 'trisense').strip(), 'DKMS registration remains')
            k02.require(not list(BASE.glob('secrets-*')), 'secret files remain')
            k01.check_slab_cleanup(baseline['slabs'])
        except BaseException as exc:
            errors.append(str(exc))
        if delivery:
            shutil.rmtree(delivery)
        RESULT['RESOURCE_CLEANUP'] = 'FAIL: ' + '; '.join(errors) if errors else 'PASS'
        try:
            delta = k01.kernel_delta(baseline['log'], kernel_log('after'))
            log('KERNEL_LOG_DELTA_BEGIN\n' + '\n'.join(delta) + '\nKERNEL_LOG_DELTA_END')
            accepted = re.compile(r'trisense: (?:loading out-of-tree module taints kernel\.?|'
                r'module verification failed: signature and/or required key missing - tainting kernel)\s*$')
            bad = re.compile(r'warning|\bBUG\b|Oops|panic|call trace|protection fault|use.after.free|'
                r'out of memory|\bKASAN\b|\bUBSAN\b|\bKCSAN\b|lockdep|hung task|soft lockup|'
                r'hard lockup|unable to handle|corrupt|refcount|RCU.*stall|error|fail', re.I)
            k02.require(not [line for line in delta if not accepted.search(line) and bad.search(line)],
                        'new kernel anomaly; inspect retained dmesg')
            taint = int(Path('/proc/sys/kernel/tainted').read_text())
            k02.require(taint == baseline['taint'], 'kernel taint changed')
            log('FINAL_TAINT=' + str(taint))
            RESULT['KERNEL_HEALTH'] = 'PASS'
        except BaseException as exc:
            RESULT['KERNEL_HEALTH'] = 'FAIL: ' + str(exc)
        log('RUNTIME_RESULTS=' + json.dumps(RESULT, sort_keys=True))
        passed = success and all(value == 'PASS' for value in RESULT.values())
        log('K03_RUNTIME_STATUS=' + ('PASS' if passed else 'FAIL'))
    return 0 if passed else 1


if __name__ == '__main__':
    def terminate(signum, frame):
        raise KeyboardInterrupt('termination signal')
    signal.signal(signal.SIGTERM, terminate)
    try:
        sys.exit(main())
    except RuntimeError as exc:
        log('K03_RUNTIME_STATUS=BLOCKED: ' + str(exc))
        sys.exit(2)
