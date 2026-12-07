#!/usr/bin/env python3
"""Authorized K03.1 package upgrade and one minimal encrypted transport check."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('k03', ROOT / 'lab/k03-runtime.py')
k03 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k03)
k02, k01 = k03.k02, k03.k01
run, require = k03.run, k02.require
NS = ('tri-k031-a', 'tri-k031-b')
k03.NS_A, k03.NS_B = NS
k02.NS_A, k02.NS_B = NS
k02.CLI = Path('/usr/bin/trisense-ctl')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--delivery', required=True, type=Path)
    parser.add_argument('--kernel', required=True, choices=['6.8.0-155-generic', '7.0.0-30-generic'])
    parser.add_argument('--upgrade', action='store_true')
    args = parser.parse_args()
    require(os.geteuid() == 0, 'BLOCKED: normal sudo authentication required')
    require(os.uname().release == args.kernel, 'wrong running kernel; no switch/reboot is performed')
    require(run('systemd-detect-virt').strip() == 'vmware', 'requires authorized VMware')
    require(not set(NS) & {line.split()[0] for line in run('ip', 'netns', 'list').splitlines()}, 'reserved namespace in use')
    baseline = dict(network=k03.network_state(), modules=k01.modules(), namespaces=run('ip', 'netns', 'list'),
                    families=k01.families(), slabs=k01.slab_references(),
                    log=run('dmesg', '--raw').splitlines(), taint=int(Path('/proc/sys/kernel/tainted').read_text()))
    print('HOST_NETWORK_BASELINE=' + json.dumps(baseline['network'], sort_keys=True), flush=True)
    print('KERNEL_LOG_BEFORE_SHA256=' + hashlib.sha256('\n'.join(baseline['log']).encode()).hexdigest(), flush=True)
    native_path = Path(run('modinfo', '-n', 'wireguard').strip())
    native_hash = hashlib.sha256(native_path.read_bytes()).hexdigest()
    if args.upgrade:
        k03.package_status('0.3.0~rc3')
    else:
        require(not run('dkms', 'status', '-m', 'trisense').strip(), 'pre-existing host installation')
    owned = []
    secrets = None
    passed = False
    try:
        run(args.delivery / 'scripts/install.sh', args.delivery, '--version', '0.3.0~rc4')
        k03.package_status('0.3.0~rc4')
        require(run('/usr/bin/trisense-ctl', 'version').startswith('trisense-ctl 0.3.0~rc4 '), 'CLI version')
        selected = json.loads(run('python3', '/usr/src/trisense-0.3.0~rc4/scripts/source_selector.py',
                                  '--kdir', f'/lib/modules/{args.kernel}/build', '--kernel', args.kernel))
        require(selected['id'] == ('noble-155' if args.upgrade else 'noble-70'), 'wrong source selection')
        print('PACKAGE_SOURCE_SELECTION=' + json.dumps(selected), flush=True)
        if 'trisense' in k01.modules():
            require(Path('/sys/module/trisense/refcnt').read_text().strip() == '0', 'active module references')
            run('modprobe', '-r', 'trisense')
        run('modprobe', 'wireguard')
        run('modprobe', 'trisense')
        require('/updates/dkms/' in run('modinfo', '-n', 'trisense'), 'wrong installed module')
        require(run('modinfo', '-F', 'vermagic', 'trisense').strip() ==
                run('modinfo', '-F', 'vermagic', 'wireguard').strip(), 'vermagic mismatch')
        families = k01.families()
        require(families['trisense']['version'] == 1 and families['trisense']['id'] != families['wireguard']['id'], 'Netlink collision/version')
        print('GENERIC_NETLINK=' + json.dumps({n: families[n] for n in ('trisense','wireguard')}), flush=True)
        for ns in NS:
            run('ip', 'netns', 'add', ns); owned.append(ns)
            run('ip', '-n', ns, 'link', 'set', 'lo', 'up')
        run('ip', '-n', NS[0], 'link', 'add', 'wg-k03', 'type', 'wireguard')
        native_links = k01.stable_links(json.loads(run('ip', '-n', NS[0], '-j', '-d', 'link', 'show', 'wg-k03')))
        secrets = Path(tempfile.mkdtemp(prefix='trisense-k031-keys-'))
        k03.connectivity(secrets, 'rc4-minimal')
        require(k01.stable_links(json.loads(run('ip', '-n', NS[0], '-j', '-d', 'link', 'show', 'wg-k03'))) == native_links, 'native interface changed')
        require(hashlib.sha256(native_path.read_bytes()).hexdigest() == native_hash, 'native module file changed')
        print('ENCRYPTED_CONNECTIVITY=PASS; NATIVE_COEXISTENCE=PASS; HANDSHAKE=PASS; RX_TX_GROWTH=PASS', flush=True)
        passed = True
    finally:
        for ns in reversed(owned):
            require(not run('ip', 'netns', 'pids', ns).strip(), 'namespace has processes')
            run('ip', 'netns', 'del', ns)
        if secrets:
            shutil.rmtree(secrets)
        # Leave the verified package/module on the test VM. Developer host cleanup
        # is explicit below and never touches other modules or shared dependencies.
        if not args.upgrade and Path('/sys/module/trisense').exists():
            run('modprobe', '-r', 'trisense')
            run(args.delivery / 'scripts/uninstall.sh', '--purge')
        keep = {'trisense'} if args.upgrade else set()
        k03.cleanup_modules(baseline['modules'] | keep)
        require(k01.modules() == baseline['modules'] | keep, 'unexpected remaining modules')
        require(k03.network_state() == baseline['network'], 'host addresses/routes changed')
        require(run('ip', 'netns', 'list') == baseline['namespaces'], 'namespace remains')
        require(not secrets or not secrets.exists(), 'temporary keys remain')
        k01.check_slab_cleanup(baseline['slabs'])
        if args.upgrade:
            require(Path('/sys/module/trisense/refcnt').read_text().strip() == '0', 'module reference remains')
        after = run('dmesg', '--raw').splitlines()
        delta = k01.kernel_delta(baseline['log'], after)
        print('KERNEL_LOG_DELTA=' + json.dumps(delta), flush=True)
        accepted = re.compile(r'trisense: (?:loading out-of-tree module taints kernel\.?|module verification failed: signature and/or required key missing - tainting kernel)\s*$')
        bad = re.compile(r'warning|\bBUG\b|Oops|panic|call trace|protection fault|use.after.free|out of memory|KASAN|UBSAN|KCSAN|lockdep|hung task|soft lockup|hard lockup|unable to handle|corrupt|refcount|RCU.*stall|error|fail', re.I)
        require(not [line for line in delta if not accepted.search(line) and bad.search(line)], 'new kernel anomaly')
        taint = int(Path('/proc/sys/kernel/tainted').read_text())
        require(taint & ~(baseline['taint'] | 4096 | 8192) == 0, 'unexpected taint')
        print(f'KERNEL_HEALTH=PASS taint={baseline["taint"]}->{taint}; RESOURCE_CLEANUP=PASS', flush=True)
    print('K03_1_RUNTIME=' + ('PASS' if passed else 'FAIL'), flush=True)
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
