#!/usr/bin/env python3
"""K06: authorized rc4 APT upgrade and one minimal encrypted check on VM 155."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('k03', ROOT / 'lab/k03-runtime.py')
k03 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k03)
k02, k01 = k03.k02, k03.k01
run, require = k03.run, k03.k02.require
NS = ('tri-k06-a', 'tri-k06-b')
k03.NS_A, k03.NS_B = k02.NS_A, k02.NS_B = NS
k02.CLI = Path('/usr/bin/trisense-ctl')
VERSION = '1.0.0~rc1'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--delivery', required=True, type=Path)
    parser.add_argument('--resume-runtime', action='store_true',
                        help='validate the already upgraded package without repeating APT')
    args = parser.parse_args()
    require(os.geteuid() == 0, 'normal sudo authentication required')
    require(os.uname().release == '6.8.0-155-generic', 'wrong kernel; no switching/reboot')
    require(run('systemd-detect-virt').strip() == 'vmware', 'requires authorized VMware 155')
    require(not set(NS) & {x.split()[0] for x in run('ip', 'netns', 'list').splitlines()}, 'reserved namespace in use')
    k03.package_status(VERSION if args.resume_runtime else '0.3.0~rc4')
    require(not run('python3', '/usr/lib/trisense/package_guard.py', 'upgrade').startswith('REFUSED'), 'active interfaces')
    # nft read can autoload nf_tables. Track that inspection module explicitly.
    baseline_modules = k01.modules()
    firewall = run('nft', 'list', 'ruleset')
    inspection_modules = k01.modules() - baseline_modules
    k03.MODULE_CANDIDATES.update(inspection_modules)
    baseline = dict(network=k03.network_state(), modules=baseline_modules, namespaces=run('ip', 'netns', 'list'),
                    log=run('dmesg', '--raw').splitlines(), slabs=k01.slab_references(),
                    firewall=firewall,
                    forward=Path('/proc/sys/net/ipv4/ip_forward').read_text(),
                    taint=int(Path('/proc/sys/kernel/tainted').read_text()))
    print('BASELINE=' + json.dumps({k: sorted(v) if isinstance(v, set) else v for k, v in baseline.items() if k not in ('log', 'slabs')}), flush=True)
    native_path = Path(run('modinfo', '-n', 'wireguard').strip())
    native_hash = sha(native_path)
    owned = []
    secrets = None
    try:
        if not args.resume_runtime:
            run(args.delivery / 'scripts/install.sh', args.delivery, '--version', VERSION)
        k03.package_status(VERSION)
        require(not run('dkms', 'status', '-m', 'trisense', '-v', '0.3.0~rc4').strip(), 'old DKMS registration remains')
        require(sha('/usr/bin/trisense-ctl') == sha(args.delivery / 'trisense-ctl'), 'CLI artifact mismatch')
        selected = json.loads(run('python3', f'/usr/src/trisense-{VERSION}/scripts/source_selector.py',
                                  '--kdir', '/lib/modules/6.8.0-155-generic/build', '--kernel', os.uname().release))
        require(selected['id'] == 'noble-155', 'wrong source selection')
        print('PACKAGE_SOURCE_SELECTION=' + json.dumps(selected), flush=True)
        if Path('/sys/module/trisense').exists():
            require(Path('/sys/module/trisense/refcnt').read_text().strip() == '0', 'active module reference')
            run('modprobe', '-r', 'trisense')
        require(not Path('/sys/module/trisense').exists(), 'old module still loaded')
        print('OLD_MODULE_UNLOADED=PASS', flush=True)
        disk = Path(run('modinfo', '-n', 'trisense').strip())
        require('/updates/dkms/' in str(disk), 'wrong module path')
        disk_hash = sha(disk)
        # Compare the actual loaded ELF build ID with the final DKMS product.
        products = list(Path(f'/var/lib/dkms/trisense/{VERSION}/{os.uname().release}/x86_64/module').glob('trisense.ko*'))
        require(len(products) == 1, 'final DKMS module missing/ambiguous')
        built = products[0]
        require(built.suffix == disk.suffix and sha(built) == disk_hash, 'disk module differs from final DKMS product')
        with tempfile.TemporaryDirectory(prefix='trisense-k06-module-') as temp:
            note = Path(temp) / 'build-id'
            raw = Path(temp) / 'disk.ko'
            if disk.suffix == '.zst':
                raw.write_bytes(subprocess.check_output(['zstd', '-dc', str(disk)]))
            elif disk.suffix == '.xz':
                import lzma
                raw.write_bytes(lzma.decompress(disk.read_bytes()))
            else:
                raw.write_bytes(disk.read_bytes())
            run('objcopy', '--dump-section', f'.note.gnu.build-id={note}', raw)
            run('modprobe', 'wireguard')
            run('modprobe', 'trisense')
            require(Path('/sys/module/trisense/notes/.note.gnu.build-id').read_bytes() == note.read_bytes(), 'loaded build ID mismatch')
            require(sha(disk) == disk_hash, 'disk module changed during reload')
            print('FINAL_MODULE_ORIGIN=PASS ' + json.dumps(dict(disk=str(disk), sha256=disk_hash,
                  dkms_sha256=sha(built), loaded_build_id_note=note.read_bytes().hex())), flush=True)
        families = k01.families()
        require(families['trisense']['version'] == 1 and families['trisense']['id'] != families['wireguard']['id'], 'Netlink collision/version')
        print('GENERIC_NETLINK=' + json.dumps({n: families[n] for n in ('trisense', 'wireguard')}), flush=True)
        for ns in NS:
            run('ip', 'netns', 'add', ns); owned.append(ns)
            run('ip', '-n', ns, 'link', 'set', 'lo', 'up')
        run('ip', '-n', NS[0], 'link', 'add', 'wg-k03', 'type', 'wireguard')
        native_links = k01.stable_links(json.loads(run('ip', '-n', NS[0], '-j', '-d', 'link', 'show', 'wg-k03')))
        secrets = Path(tempfile.mkdtemp(prefix='trisense-k06-keys-'))
        k03.connectivity(secrets, 'release-minimal')
        require(k01.stable_links(json.loads(run('ip', '-n', NS[0], '-j', '-d', 'link', 'show', 'wg-k03'))) == native_links, 'native link changed')
        require(sha(native_path) == native_hash, 'native module changed')
        print('ENCRYPTED_CONNECTIVITY=PASS; HANDSHAKE=PASS; RX_TX_GROWTH=PASS; NATIVE_COEXISTENCE=PASS', flush=True)
    finally:
        for ns in reversed(owned):
            require(not run('ip', 'netns', 'pids', ns).strip(), 'namespace has processes')
            run('ip', 'netns', 'del', ns)
        if secrets:
            shutil.rmtree(secrets)
        require(k03.network_state() == baseline['network'], 'host network changed')
        require(run('nft', 'list', 'ruleset') == baseline['firewall'], 'firewall changed')
        k03.cleanup_modules(baseline['modules'] | {'trisense'})
        require(k01.modules() == baseline['modules'] | {'trisense'}, 'module set changed')
        require(Path('/proc/sys/net/ipv4/ip_forward').read_text() == baseline['forward'], 'host forwarding changed')
        require(run('ip', 'netns', 'list') == baseline['namespaces'], 'namespace remains')
        require(not secrets or not secrets.exists(), 'temporary keys remain')
        k01.check_slab_cleanup(baseline['slabs'])
        require(Path('/sys/module/trisense/refcnt').read_text().strip() == '0', 'module reference remains')
        require(json.loads(run('/usr/bin/trisense-ctl', 'show', '--all', '--json')) == [], 'interfaces remain')
        delta = k01.kernel_delta(baseline['log'], run('dmesg', '--raw').splitlines())
        print('KERNEL_LOG_DELTA=' + json.dumps(delta), flush=True)
        accepted = re.compile(r'trisense: (?:loading out-of-tree module taints kernel\.?|module verification failed: signature and/or required key missing - tainting kernel)\s*$')
        bad = re.compile(r'warning|\bBUG\b|Oops|panic|call trace|protection fault|use.after.free|out of memory|KASAN|UBSAN|KCSAN|lockdep|hung task|soft lockup|hard lockup|unable to handle|corrupt|refcount|RCU.*stall|error|fail', re.I)
        require(not [x for x in delta if not accepted.search(x) and bad.search(x)], 'new kernel anomaly')
        taint = int(Path('/proc/sys/kernel/tainted').read_text())
        require(taint & ~(baseline['taint'] | 4096 | 8192) == 0, 'unexpected taint')
        print(f'KERNEL_HEALTH=PASS taint={baseline["taint"]}->{taint}; RESOURCE_CLEANUP=PASS', flush=True)
    k03.package_status(VERSION)
    print('K06_RUNTIME=PASS', flush=True)


if __name__ == '__main__':
    main()
