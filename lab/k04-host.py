#!/usr/bin/env python3
"""Small, explicit K04 two-host test helper; requires normal root authentication.

JSON request on stdin. Owns only /var/tmp/trisense-k04 and k04-* namespaces.
Interfaces are born in the host network namespace (UDP socket underlay), then
moved before addressing/up. No host routes, forwarding, firewall or sysctls.
No private keys or native `wg show dump` output leave the helper.
"""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime

sys.dont_write_bytecode = True
BASE = Path('/var/tmp/trisense-k04')
IFACE = 'k04sec'
PORT = 46184
spec = importlib.util.spec_from_file_location('k01', Path(__file__).with_name('k01-runtime.py'))
k01 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k01)


def run(*argv, input=None, check=True):
    p = subprocess.run(list(map(str, argv)), input=input, text=True, capture_output=True, timeout=40)
    if check and p.returncode:
        raise RuntimeError(f'{argv[0]} exit={p.returncode}: {p.stderr}')
    return p.stdout if check else p.stdout + p.stderr


def save(name, value):
    (BASE / name).write_text(json.dumps(value))


def load(name):
    return json.loads((BASE / name).read_text())


def nsrun(ns, *argv, **kw):
    return run('ip', 'netns', 'exec', ns, *argv, **kw) if ns else run(*argv, **kw)


def network():
    return {'addresses': json.loads(run('ip', '-j', 'addr')),
            'v4': json.loads(run('ip', '-j', '-4', 'route', 'show', 'table', 'all')),
            'v6': json.loads(run('ip', '-j', '-6', 'route', 'show', 'table', 'all'))}


def preflight(peer):
    commands = {'cpu': ['lscpu'], 'memory': ['free', '-m'], 'virtualization': ['systemd-detect-virt'],
                'route': ['ip', '-j', 'route', 'get', peer], 'links': ['ip', '-j', '-d', 'link'],
                'speed': ['ethtool', 'ens160'], 'offload': ['ethtool', '-k', 'ens160'],
                'background_cpu': ['mpstat', '-P', 'ALL', '1', '5'],
                'background_network': ['sar', '-n', 'DEV', '1', '5'],
                'processes': ['ps', '-eo', 'pid,comm,pcpu,pmem', '--sort=-pcpu'],
                'sockets': ['ss', '-lntup'], 'iperf': ['iperf3', '--version'],
                'packages': ['dpkg-query', '-W', 'trisense-kernel-dkms', 'trisense-tools', 'iperf3', 'sysstat', 'wireguard-tools'],
                'dkms': ['dkms', 'status'], 'modules': ['lsmod']}
    result = {k: run(*v, check=False) for k, v in commands.items()}
    result['kernel'] = os.uname().release
    result['cgroup'] = Path('/proc/self/cgroup').read_text()
    result['cpu_constraints'] = {}
    group = result['cgroup'].strip().split('::')[-1]
    path = Path('/sys/fs/cgroup') / group.lstrip('/')
    while path.is_relative_to('/sys/fs/cgroup'):
        for name in ('cpu.max', 'cpuset.cpus.effective', 'cpu.stat'):
            if (path / name).exists():
                result['cpu_constraints'][str(path / name)] = (path / name).read_text()
        if path == Path('/sys/fs/cgroup'):
            break
        path = path.parent
    return result


def initialize(role):
    if BASE.exists() or any(x.startswith('k04-') for x in run('ip', 'netns', 'list').splitlines()):
        raise RuntimeError('reserved resources already exist; refusing to adopt them')
    if any(x['ifname'] == IFACE for x in json.loads(run('ip', '-j', 'link'))):
        raise RuntimeError('reserved interface exists')
    BASE.mkdir(mode=0o700)
    save('baseline.json', {'network': network(), 'modules': sorted(k01.modules()),
                          'namespaces': run('ip', 'netns', 'list'), 'log': run('dmesg', '--raw').splitlines(),
                          'taint': int(Path('/proc/sys/kernel/tainted').read_text())})
    save('topology.json', [])
    save('processes.json', [])
    pubs = []
    for i in range(16 if role == 'router' else 1):
        private = run('wg', 'genkey')
        p = BASE / f'key-{i}'
        p.touch(mode=0o600)
        p.write_text(private)
        pubs.append(run('wg', 'pubkey', input=private).strip())
    return pubs


def stop_processes():
    if not (BASE / 'processes.json').exists():
        return
    for item in load('processes.json'):
        try:
            # PID starttime avoids killing an unrelated process after PID reuse.
            if Path(f'/proc/{item["pid"]}/stat').read_text().split()[21] == item['start']:
                os.killpg(item['pid'], signal.SIGTERM)
        except (FileNotFoundError, ProcessLookupError):
            pass
    save('processes.json', [])


def clear_topology():
    stop_processes()
    for ns in reversed(load('topology.json')):
        if run('ip', 'netns', 'pids', ns).strip():
            raise RuntimeError(f'unexpected processes remain in {ns}')
        run('ip', 'netns', 'del', ns)
    save('topology.json', [])


def configure(q):
    clear_topology()
    kind, role, count = q['kind'], q['role'], q['count']
    run('modprobe', kind)
    names = ['k04-pop'] if role == 'pop' else [f'k04-r{i+1}' for i in range(count)]
    for i, ns in enumerate(names):
        run('ip', 'netns', 'add', ns)
        save('topology.json', load('topology.json') + [ns])
        run('ip', '-n', ns, 'link', 'set', 'lo', 'up')
        # Moving a WireGuard-derived device preserves its birth namespace socket.
        run('ip', 'link', 'add', IFACE, 'type', kind)
        run('ip', 'link', 'set', IFACE, 'netns', ns)
        key = BASE / f'key-{i if role == "router" else 0}'
        def ctl(*wgargs, **kwargs):
            if kind == 'wireguard':
                return nsrun(ns, 'wg', 'set', IFACE, *wgargs, **kwargs)
            translated = []
            for arg in wgargs:
                translated.append({'private-key': '--private-key-file', 'listen-port': '--listen-port',
                                   'peer': '--peer', 'allowed-ips': '--allowed-ips',
                                   'endpoint': '--endpoint', 'persistent-keepalive': '--keepalive'}.get(str(arg), str(arg)))
            return nsrun(ns, 'trisense-ctl', 'set', '--interface', IFACE, *translated, **kwargs)
        ctl('private-key', key, 'listen-port', str(PORT if role == 'pop' else PORT + i + 1))
        if role == 'pop':
            for j, pub in enumerate(q['pubs'][:count]):
                ctl('peer', pub, 'allowed-ips', f'198.18.4.{j+2}/32')
            addr = '198.18.4.1/24'
        else:
            ctl('peer', q['pubs'][0], 'allowed-ips', '198.18.4.1/32',
                'endpoint', f'{q["endpoint"]}:{PORT}', 'persistent-keepalive', '5')
            addr = f'198.18.4.{i+2}/24'
        run('ip', '-n', ns, 'addr', 'add', addr, 'dev', IFACE)
        run('ip', '-n', ns, 'link', 'set', IFACE, 'mtu', '1420', 'up')
    return names


def status():
    result = {}
    for ns in load('topology.json'):
        kind = json.loads(run('ip', '-n', ns, '-j', '-d', 'link', 'show', IFACE))[0]['linkinfo']['info_kind']
        if kind == 'trisense':
            result[ns] = json.loads(nsrun(ns, 'trisense-ctl', 'show', '--interface', IFACE, '--json'))
        else:
            # These subcommands expose only public peer information, never private keys.
            result[ns] = {k: nsrun(ns, 'wg', 'show', IFACE, k) for k in
                          ('peers', 'endpoints', 'allowed-ips', 'latest-handshakes', 'transfer')}
    return result


def spawn(argv, name, ns=None):
    if not re.fullmatch(r'[a-zA-Z0-9_.-]+', name):
        raise RuntimeError('invalid result name')
    prefix = ['ip', 'netns', 'exec', ns] if ns else []
    with (BASE / name).open('w') as out:
        p = subprocess.Popen(prefix + list(map(str, argv)), stdout=out, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, start_new_session=True)
    items = load('processes.json')
    items.append({'pid': p.pid, 'start': Path(f'/proc/{p.pid}/stat').read_text().split()[21]})
    save('processes.json', items)
    return p.pid


def snapshot():
    result = {'time': time.time(), 'stat': Path('/proc/stat').read_text(),
              'utc_offset_s': datetime.now().astimezone().utcoffset().total_seconds(),
              'memory': Path('/proc/meminfo').read_text(), 'softirqs': Path('/proc/softirqs').read_text(),
              'host_snmp': Path('/proc/net/snmp').read_text(),
              'host_softnet': Path('/proc/net/softnet_stat').read_text(),
              'host_links': json.loads(run('ip', '-j', '-s', 'link', 'show', 'ens160')),
              'namespaces': {}, 'namespace_snmp': {}, 'peers': status(), 'module_metadata': {}}
    for name in ('wireguard', 'trisense'):
        path = Path('/sys/module') / name
        if path.exists():
            result['module_metadata'][name] = {k:(path/k).read_text().strip() for k in
                                               ('version','srcversion','taint','refcnt') if (path/k).exists()}
    for ns in load('topology.json'):
        result['namespaces'][ns] = json.loads(run('ip', '-n', ns, '-j', '-s', 'link', 'show', IFACE))
        result['namespace_snmp'][ns] = nsrun(ns, 'cat', '/proc/net/snmp')
    return result


def cleanup():
    baseline = load('baseline.json')
    clear_topology()
    before = set(baseline['modules'])
    # Like the existing package lifecycle guard, inspect named and process
    # namespaces before unloading: refcnt alone does not identify interfaces.
    owned_types = (k01.modules()-before) & {'trisense','wireguard'}
    seen = set()
    for path in [Path('/proc/self/ns/net'),*Path('/run/netns').glob('*'),*Path('/proc').glob('[0-9]*/ns/net')]:
        try:
            inode = path.stat().st_ino
        except FileNotFoundError:
            continue
        if inode in seen:
            continue
        seen.add(inode)
        try:
            links = json.loads(run('nsenter',f'--net={path}','ip','-j','-d','link','show'))
        except RuntimeError:
            if not path.exists():
                continue
            raise
        if any(link.get('linkinfo',{}).get('info_kind') in owned_types for link in links):
            raise RuntimeError('non-owned interface uses an introduced module; refusing unload')
    candidates = {'trisense', 'wireguard', 'curve25519_x86_64', 'libcurve25519',
                  'libcurve25519_generic', 'libchacha20poly1305', 'chacha_x86_64',
                  'poly1305_x86_64', 'libchacha', 'libpoly1305', 'ip6_udp_tunnel', 'udp_tunnel'}
    while (k01.modules() - before) & candidates:
        removable = [n for n in sorted((k01.modules()-before) & candidates)
                     if Path(f'/sys/module/{n}/refcnt').read_text().strip() == '0']
        if not removable:
            raise RuntimeError('owned module still referenced; refusing forced unload')
        for name in removable:
            # rmmod removes this module only; modprobe -r may remove dependencies
            # that were already present in the baseline.
            run('rmmod', name)
    delta = k01.kernel_delta(baseline['log'], run('dmesg', '--raw').splitlines())
    result = {'network_restored': network() == baseline['network'],
              'cross_namespace_owned_interfaces_remaining': [],
              'namespaces_restored': run('ip', 'netns', 'list') == baseline['namespaces'],
              'modules_added': sorted(k01.modules() - before),
              'modules_missing': sorted(before - k01.modules()),
              'taint_before': baseline['taint'], 'taint_after': int(Path('/proc/sys/kernel/tainted').read_text()),
              'kernel_log_delta': delta}
    shutil.rmtree(BASE)
    return result


def main(q):
    if os.geteuid() != 0:
        raise RuntimeError('normal root authentication required')
    action = q['action']
    if action == 'preflight':
        return preflight(q['peer'])
    if action == 'initialize':
        return initialize(q['role'])
    if action == 'configure':
        return configure(q)
    if action == 'clear':
        return clear_topology()
    if action == 'status':
        return status()
    if action == 'snapshot':
        return snapshot()
    if action == 'health':
        baseline = load('baseline.json')
        return {'kernel_log_delta':k01.kernel_delta(baseline['log'],run('dmesg','--raw').splitlines()),
                'taint':int(Path('/proc/sys/kernel/tainted').read_text())}
    if action == 'spawn':
        # Explicit lab commands only; no shell evaluation.
        if q['argv'][0] not in ('iperf3', 'ping', 'mpstat', 'tcpdump'):
            raise RuntimeError('unsupported test process')
        return spawn(q['argv'], q['name'], q.get('ns'))
    if action == 'spawn-clients':
        # Launch independent peers in one helper invocation to reduce launch
        # skew. This does not change rates, duration or CPU settings.
        for job in q['jobs']:
            if job['argv'][:2] != ['iperf3','-c']:
                raise RuntimeError('only explicit iperf clients are supported')
        return [spawn(job['argv'],job['name'],job.get('ns')) for job in q['jobs']]
    if action == 'read':
        if not re.fullmatch(r'[a-zA-Z0-9_.-]+\.(json|log|txt)', q['name']):
            raise RuntimeError('invalid output filename')
        return (BASE / q['name']).read_text()
    if action == 'stop':
        return stop_processes()
    if action == 'ping':
        return nsrun(q.get('ns'), 'ping', '-n', '-c', str(q.get('count', 3)), '-W', '3',
                     '-M', 'do', '-s', str(q.get('size', 56)), q['target'], check=False)
    if action == 'mtu':
        if q['ns'] not in load('topology.json') or q['value'] not in (1420, 1440):
            raise RuntimeError('only owned tunnel MTU verification is supported')
        return run('ip', '-n', q['ns'], 'link', 'set', IFACE, 'mtu', str(q['value']))
    if action == 'cleanup':
        return cleanup()
    raise RuntimeError('unknown action')


if __name__ == '__main__':
    print(json.dumps(main(json.load(sys.stdin))))
