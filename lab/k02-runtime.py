#!/usr/bin/env python3
"""Explicit K02 VM acceptance only. Never called by a default build/test target.

Requires the user's authorization and normal sudo authentication. Uses only
owned temporary namespaces/interfaces. Reuses the exact existing K01 artifact.
No wg/wg-quick, default routes, firewall, DNS or forwarding changes.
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
import time
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('k01', ROOT / 'lab/k01-runtime.py')
k01 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(k01)
CLI = ROOT / 'build/bin/trisense-ctl'
SDK = ROOT / 'build/bin/k02-sdk'
MODULE_SHA = '24d4fb7221d6c36ca8a12494a90d8fdcd1082367c173cf63535dd069c1479314'
NS_A, NS_B = 'tri-k02-a', 'tri-k02-b'
OWNED_NS = []
SECRETS = []
RESULT = {k: 'NOT RUN' for k in (
    'DEVICE_MANAGEMENT', 'KEY_MANAGEMENT', 'PEER_MANAGEMENT', 'INCREMENTAL_UPDATE',
    'FULL_REPLACE', 'STATISTICS_STATUS', 'JSON_OUTPUT_STATUS', 'ENCRYPTED_CONNECTIVITY',
    'NATIVE_ISOLATION', 'SECRET_HANDLING', 'KERNEL_HEALTH', 'RESOURCE_CLEANUP')}


def log(s):
    print(s, flush=True)


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def run(*args, input=None, expect=0, secret_output=False):
    p = subprocess.run(list(map(str, args)), input=input, capture_output=True,
                       text=True, timeout=30)
    if not secret_output:
        for key in SECRETS:
            require(key not in p.stdout and key not in p.stderr, 'secret in command output')
    require(p.returncode == expect if expect is not None else p.returncode != 0,
            f'{Path(str(args[0])).name}: unexpected exit status {p.returncode}; {p.stderr.strip()}; ' + (p.stdout.strip() if not secret_output else '[output suppressed]'))
    return p.stdout


def ctl(ns, *args, **kwargs):
    return run('ip', 'netns', 'exec', ns, CLI, *args, **kwargs)


def status(ns):
    ds = json.loads(ctl(ns, 'show', '--json'))
    require(len(ds) == 1 and ds[0]['name'] == 'tri-sec0', 'JSON status identity')
    require('private_key' not in ds[0] and all('preshared_key' not in p for p in ds[0]['peers']),
            'secret fields in status')
    return ds[0]


def ns_links(ns):
    return k01.stable_links(json.loads(run('ip', '-n', ns, '-j', '-d', 'link', 'show')))


def kernel_log(label):
    text = run('dmesg', '--raw')
    path = ROOT / 'build/k02-runtime' / f'dmesg-{label}.log'
    path.parent.mkdir(exist_ok=True)
    path.write_text(text)
    log(f'KERNEL_LOG_{label.upper()}_SHA256=' + hashlib.sha256(text.encode()).hexdigest())
    return text.splitlines()


def verify_connectivity():
    """Shared K02/K03 namespace transport and encrypted ping acceptance."""
    # IP addresses and connected lab routes belong solely to this script.
    run('ip', '-n', NS_A, 'link', 'add', 'tri-veth-a', 'type', 'veth',
        'peer', 'name', 'tri-veth-b', 'netns', NS_B)
    for ns, veth, underlay, tunnel in ((NS_A, 'tri-veth-a', '192.0.2.1/30', '198.18.0.1/30'),
                                      (NS_B, 'tri-veth-b', '192.0.2.2/30', '198.18.0.2/30')):
        run('ip', '-n', ns, 'addr', 'add', underlay, 'dev', veth)
        run('ip', '-n', ns, 'link', 'set', veth, 'up')
        run('ip', '-n', ns, 'addr', 'add', tunnel, 'dev', 'tri-sec0')
    run('ip', 'netns', 'exec', NS_A, 'ping', '-n', '-c', '1', '-W', '3', '192.0.2.2')
    ctl(NS_B, 'up')
    ctl(NS_A, 'up')
    for ns, target in ((NS_A, '198.18.0.2'), (NS_B, '198.18.0.1')):
        output = run('ip', 'netns', 'exec', ns, 'ping', '-n', '-I', 'tri-sec0', '-c', '3', '-W', '3', target)
        require(', 0% packet loss' in output, 'encrypted ping loss')
        log(output.strip())
    for ns in (NS_A, NS_B):
        d = status(ns)
        require(len(d['peers']) == 1 and d['up'], 'connected status')
        p = d['peers'][0]
        require(p['rx_bytes'] > 0 and p['tx_bytes'] > 0 and
                not p['last_handshake_time'].startswith('0001-'), 'missing real handshake/statistics')
        log('PUBLIC_STATUS_' + ns + '=' + json.dumps(d, sort_keys=True))
        text = ctl(ns, 'show')
        require('private' not in text.lower() and 'preshared' not in text.lower(), 'text secret field')


def main():
    log('K02_RUNTIME_DATE=' + datetime.now(ZoneInfo('Asia/Shanghai')).isoformat())
    if os.geteuid() != 0:
        log('BLOCKED: normal root authentication is required; no mutations attempted')
        return 2
    baseline = None
    secret_dir = None
    success = False
    try:
        require(run('systemd-detect-virt').strip() == 'vmware', 'not the authorized VMware VM')
        require(hashlib.sha256(k01.MODULE.read_bytes()).hexdigest() == MODULE_SHA,
                'K01 module artifact changed; refusing to load')
        require(CLI.is_file() and SDK.is_file(), 'build userspace tools first')
        namespaces = {x.split()[0] for x in run('ip', 'netns', 'list').splitlines()}
        require(not {NS_A, NS_B} & namespaces, 'reserved namespaces already exist')
        baseline = dict(modules=k01.modules(), links=k01.stable_links(k01.links()),
                        families=k01.families(), namespaces=namespaces,
                        log=kernel_log('before'), taint=int(Path('/proc/sys/kernel/tainted').read_text()),
                        slabs=k01.slab_references())
        require('trisense' not in baseline['modules'], 'pre-existing trisense module; refusing to change')
        log('BASELINE_TAINT=' + str(baseline['taint']))
        run('modprobe', 'wireguard')
        run('modprobe', '-a', 'udp_tunnel', 'ip6_udp_tunnel', 'libcurve25519')
        run('insmod', k01.MODULE)
        families = k01.families()
        require(families['trisense']['version'] == 1 and
                families['trisense']['id'] != families['wireguard']['id'], 'family separation/version')
        log('FAMILIES=' + json.dumps({k: families[k] for k in ('trisense', 'wireguard')}))
        for ns in (NS_A, NS_B):
            run('ip', 'netns', 'add', ns)
            OWNED_NS.append(ns)
            run('ip', '-n', ns, 'link', 'set', 'lo', 'up')
        run('ip', '-n', NS_A, 'link', 'add', 'wg-k02', 'type', 'wireguard')
        log(run('ip', 'netns', 'exec', NS_A, SDK).strip())
        RESULT['DEVICE_MANAGEMENT'] = 'PASS'
        RESULT['KEY_MANAGEMENT'] = 'PASS'
        RESULT['PEER_MANAGEMENT'] = 'PASS'
        RESULT['INCREMENTAL_UPDATE'] = 'PASS'
        RESULT['FULL_REPLACE'] = 'PASS'
        native_before = ns_links(NS_A)['wg-k02']
        ctl(NS_A, 'create')
        require(not status(NS_A)['up'], 'CLI create initial down state')
        ctl(NS_A, 'up')
        require(status(NS_A)['up'], 'CLI up')
        ctl(NS_A, 'down')
        require(not status(NS_A)['up'], 'CLI down')
        ctl(NS_A, 'delete')
        ctl(NS_A, 'show', expect=None)
        for ns in (NS_A, NS_B):
            ctl(ns, 'create')
        base = ROOT / 'build/k02-runtime'
        base.mkdir(exist_ok=True)
        secret_dir = Path(tempfile.mkdtemp(prefix='secrets-', dir=base))
        keys = []
        pubs = []
        for label in ('a', 'b', 'extra'):
            private = run(CLI, 'genkey', secret_output=True).strip()
            SECRETS.append(private)
            key_file = secret_dir / f'{label}.key'
            key_file.write_text(private + '\n')
            key_file.chmod(0o600)
            keys.append(key_file)
            pubs.append(run(CLI, 'pubkey', input=private + '\n').strip())
        psk = run(CLI, 'genpsk', secret_output=True).strip()
        SECRETS.append(psk)
        psk_file = secret_dir / 'psk.key'
        psk_file.write_text(psk + '\n')
        psk_file.chmod(0o600)
        ctl(NS_A, 'set', '--private-key-file', keys[0], '--listen-port', '43201', '--fwmark', '0x1234')
        config = secret_dir / 'b.json'
        config.write_text(json.dumps({'private_key_file': 'b.key', 'listen_port': 43202,
                                      'fwmark': 0x5678, 'peers': []}))
        config.chmod(0o600)
        ctl(NS_B, 'apply', '--file', config)
        for ns, pub, port, mark in ((NS_A, pubs[0], 43201, 0x1234), (NS_B, pubs[1], 43202, 0x5678)):
            d = status(ns)
            require((d['public_key'], d['listen_port'], d['fwmark']) == (pub, port, mark), 'device readback')
        ctl(NS_A, 'set', '--peer', pubs[1], '--endpoint', '192.0.2.2:43202',
            '--allowed-ips', '198.18.0.2/32', '--keepalive', '5', '--preshared-key-file', psk_file)
        ctl(NS_A, 'set', '--peer', pubs[2], '--allowed-ips', '198.18.9.1/32')
        ctl(NS_A, 'set', '--peer', pubs[1], '--update-only', '--keepalive', '7')
        d = status(NS_A)
        require(len(d['peers']) == 2, 'CLI incremental update removed another peer')
        peer = next(p for p in d['peers'] if p['public_key'] == pubs[1])
        require(peer['persistent_keepalive'] == 7 and peer['endpoint'] == '192.0.2.2:43202' and
                peer['allowed_ips'] == ['198.18.0.2/32'], 'CLI peer fields readback')
        ctl(NS_A, 'set', '--peer', pubs[2], '--remove')
        require(len(status(NS_A)['peers']) == 1, 'CLI peer removal')
        ctl(NS_A, 'set', '--peer', pubs[2])
        replace = {'replace_peers': True, 'peers': [{'public_key': pubs[1],
                   'endpoint': '192.0.2.2:43202', 'allowed_ips': ['198.18.0.2/32'],
                   'persistent_keepalive': 5, 'preshared_key_file': str(psk_file)}]}
        ctl(NS_A, 'apply', '--file', '-', input=json.dumps(replace))
        require([p['public_key'] for p in status(NS_A)['peers']] == [pubs[1]], 'CLI explicit replacement')
        ctl(NS_B, 'set', '--peer', pubs[0], '--endpoint', '192.0.2.1:43201',
            '--allowed-ips', '198.18.0.1/32', '--keepalive', '0', '--preshared-key-file', psk_file)
        # Native interface operations must all fail and leave its state intact.
        for command in ('show', 'up', 'down', 'delete'):
            ctl(NS_A, command, '--interface', 'wg-k02', expect=None)
        ctl(NS_A, 'set', '--interface', 'wg-k02', '--listen-port', '9999', expect=None)
        ctl(NS_A, 'apply', '--interface', 'wg-k02', '--file', '-', input='{"replace_peers":true}', expect=None)
        all_ds = json.loads(ctl(NS_A, 'show', '--all', '--json'))
        require([d['name'] for d in all_ds] == ['tri-sec0'], 'native interface enumerated')
        require(ns_links(NS_A)['wg-k02'] == native_before, 'native interface modified')
        RESULT['NATIVE_ISOLATION'] = 'PASS'
        verify_connectivity()
        RESULT['ENCRYPTED_CONNECTIVITY'] = 'PASS'
        RESULT['STATISTICS_STATUS'] = 'PASS'
        RESULT['JSON_OUTPUT_STATUS'] = 'PASS'
        RESULT['SECRET_HANDLING'] = 'PASS'
        for ns in (NS_A, NS_B):
            ctl(ns, 'down')
            ctl(ns, 'delete')
            require(not json.loads(ctl(ns, 'show', '--all', '--json')), 'CLI cleanup device remains')
        # With trisense absent and native still available, fail without fallback.
        run('rmmod', 'trisense')
        ctl(NS_A, 'show', '--interface', 'wg-k02', expect=None)
        require('trisense' not in k01.families() and 'wireguard' in k01.families(), 'unavailable family test')
        success = True
    except BaseException as exc:
        # No command data or secret objects are included in these exceptions.
        log('RUNTIME_FAILURE=' + str(exc))
        for ns in OWNED_NS:
            try:
                log('DIAGNOSTIC_' + ns + '_LINKS=' + run('ip', '-n', ns, '-j', '-d', 'link', 'show'))
                log('DIAGNOSTIC_' + ns + '_ROUTES=' + run('ip', '-n', ns, '-j', 'route', 'show', 'table', 'all'))
                log('DIAGNOSTIC_' + ns + '_STATUS=' + ctl(ns, 'show', '--all', '--json'))
            except BaseException:
                log('DIAGNOSTIC unavailable')
    finally:
        errors = []
        for ns in reversed(OWNED_NS):
            try:
                require(not run('ip', 'netns', 'pids', ns).strip(), 'namespace has remaining processes')
                run('ip', 'netns', 'del', ns)
            except BaseException as exc:
                errors.append(str(exc))
        if secret_dir:
            shutil.rmtree(secret_dir)
        if baseline:
            for name in k01.MODULES_TO_CLEAN:
                if name not in baseline['modules'] and name in k01.modules():
                    try:
                        run('rmmod', name)
                    except BaseException as exc:
                        errors.append(str(exc))
            try:
                require(k01.modules() == baseline['modules'], 'module list differs from baseline')
                require(k01.stable_links(k01.links()) == baseline['links'], 'host interfaces changed')
                require(k01.families() == baseline['families'], 'family list differs from baseline')
                require({x.split()[0] for x in run('ip', 'netns', 'list').splitlines()} == baseline['namespaces'],
                        'namespace list differs from baseline')
                k01.check_slab_cleanup(baseline['slabs'])
                require(not list((ROOT / 'build/k02-runtime').glob('secrets-*')), 'secret files remain')
            except BaseException as exc:
                errors.append(str(exc))
            RESULT['RESOURCE_CLEANUP'] = 'FAIL: ' + '; '.join(errors) if errors else 'PASS'
            try:
                delta = k01.kernel_delta(baseline['log'], kernel_log('after'))
                log('KERNEL_LOG_DELTA_BEGIN\n' + '\n'.join(delta) + '\nKERNEL_LOG_DELTA_END')
                allowed = re.compile(r'trisense: (?:loading out-of-tree module taints kernel\.?|'
                                     r'module verification failed: signature and/or required key missing - tainting kernel)\s*$')
                bad = re.compile(r'warning|\bBUG\b|Oops|panic|call trace|protection fault|use.after.free|'
                                 r'out of memory|\bKASAN\b|\bUBSAN\b|\bKCSAN\b|lockdep|hung task|'
                                 r'soft lockup|hard lockup|unable to handle|corrupt|refcount|RCU.*stall|error|fail', re.I)
                require(not [line for line in delta if not allowed.search(line) and bad.search(line)], 'new kernel anomaly; inspect retained dmesg')
                taint = int(Path('/proc/sys/kernel/tainted').read_text())
                require(not (taint & ~baseline['taint'] & ~((1 << 12) | (1 << 13))), 'unexpected kernel taint')
                log('FINAL_TAINT=' + str(taint))
                RESULT['KERNEL_HEALTH'] = 'PASS'
            except BaseException as exc:
                RESULT['KERNEL_HEALTH'] = 'FAIL: ' + str(exc)
        log('RUNTIME_RESULTS=' + json.dumps(RESULT, sort_keys=True))
        passed = success and all(v == 'PASS' for v in RESULT.values())
        log('K02_RUNTIME_STATUS=' + ('PASS' if passed else 'BLOCKED / FAIL (see evidence)'))
    return 0 if passed else 1


if __name__ == '__main__':
    def terminate(signum, frame):
        raise KeyboardInterrupt('termination signal')
    signal.signal(signal.SIGTERM, terminate)
    sys.exit(main())
