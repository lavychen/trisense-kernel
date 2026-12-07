#!/usr/bin/env python3
"""Explicit K05 helper for the two authorized VMs. JSON stdin, public JSON stdout.

Owns only /var/tmp/trisense-k05, k05-* namespaces and their private OVS daemons.
Never edits the host routes/firewall/sysctls or any existing OVS database.
"""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

BASE = Path('/var/tmp/trisense-k05')
HERE = Path(__file__).resolve().parent
BR = 'k05br'
GW = '02:05:00:ff:00:01'


def run(*args, ns=None, check=True, data=None):
    argv = (['ip', 'netns', 'exec', ns] if ns else []) + list(map(str, args))
    p = subprocess.run(argv, input=data, text=True, capture_output=True, timeout=45)
    if check and p.returncode:
        raise RuntimeError(f'{argv}: {p.stderr}')
    return p.stdout if check else dict(code=p.returncode, out=p.stdout, err=p.stderr)


def load(name):
    return json.loads((BASE / name).read_text())


def save(name, obj):
    (BASE / name).write_text(json.dumps(obj))


def net():
    return {k: run(*a) for k, a in {
        'addr': ['ip', '-j', 'addr'], 'route4': ['ip', '-j', '-4', 'route', 'show', 'table', 'all'],
        'route6': ['ip', '-j', '-6', 'route', 'show', 'table', 'all'], 'netns': ['ip', 'netns', 'list']}.items()}


def spawn(name, argv, ns=None):
    assert '/' not in name
    with (BASE / name).open('w') as out:
        p = subprocess.Popen((['ip', 'netns', 'exec', ns] if ns else []) + list(map(str, argv)),
                             stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                             start_new_session=True)
    jobs = load('jobs.json')
    jobs.append({'pid': p.pid, 'start': Path(f'/proc/{p.pid}/stat').read_text().split()[21], 'name': name})
    save('jobs.json', jobs)
    return p.pid


def stop(names=None):
    keep = []
    for p in load('jobs.json'):
        if names is not None and p['name'] not in names:
            keep.append(p)
            continue
        try:
            if Path(f'/proc/{p["pid"]}/stat').read_text().split()[21] == p['start']:
                os.killpg(p['pid'], signal.SIGTERM)
        except (FileNotFoundError, ProcessLookupError):
            pass
    save('jobs.json', keep)


def nsadd(ns):
    run('ip', 'netns', 'add', ns)
    save('names.json', load('names.json') + [ns])
    run('ip', '-n', ns, 'link', 'set', 'lo', 'up')


def ctl(ns, *args):
    return run('trisense-ctl', 'set', '--interface', 'k05sec', *args, ns=ns)


def vs(*args):
    return run('ovs-vsctl', '--timeout=10', f'--db=unix:{BASE}/db.sock', *args)


def of(*args, data=None):
    return run('ovs-ofctl', '-O', 'OpenFlow13', *args, data=data)


def target():
    return f'unix:{BASE}/k05br.mgmt'


def appctl(*args):
    return run('ovs-appctl', '-t', BASE / 'vs.ctl', *args)


def init():
    assert not BASE.exists(), 'refusing to adopt existing state'
    assert not any(n.startswith('k05-') for n in run('ip', 'netns', 'list').splitlines())
    assert not any(n['ifname'].startswith('k05') for n in json.loads(run('ip', '-j', 'link')))
    BASE.mkdir(mode=0o700)
    save('jobs.json', [])
    save('names.json', [])
    save('baseline.json', dict(network=net(), modules=Path('/proc/modules').read_text(),
                              dmesg=run('dmesg', '--raw'), taint=Path('/proc/sys/kernel/tainted').read_text()))
    pubs = []
    for i in range(9):
        private = run('wg', 'genkey')
        p = BASE / f'key-{i}'
        p.touch(mode=0o600)
        p.write_text(private)
        pubs.append(run('wg', 'pubkey', data=private).strip())
    save('public.json', pubs)
    return pubs


def clear():
    stop()
    # Private daemons are gone before deleting their network namespace.
    time.sleep(.3)
    for ns in reversed(load('names.json')):
        pids = run('ip', 'netns', 'pids', ns).strip()
        assert not pids, f'processes remain in {ns}: {pids}'
        run('ip', 'netns', 'del', ns)
    save('names.json', [])
    for name in ('db.sock', 'db.ctl', 'vs.ctl', 'k05br.mgmt', 'k05br.snoop', 'db.pid', 'vs.pid', 'conf.db'):
        (BASE / name).unlink(missing_ok=True)


def secure(ns, address, key, port, peers):
    run('modprobe', 'trisense')
    # Birth namespace owns only the encrypted UDP socket; plaintext stays in ns.
    run('ip', 'link', 'add', 'k05sec', 'type', 'trisense')
    run('ip', 'link', 'set', 'k05sec', 'netns', ns)
    ctl(ns, '--private-key-file', BASE / f'key-{key}', '--listen-port', port)
    for p in peers:
        args = ['--peer', p['pub'], '--allowed-ips', p['allowed']]
        if p.get('endpoint'):
            args += ['--endpoint', p['endpoint'], '--keepalive', '5']
        ctl(ns, *args)
    run('ip', '-n', ns, 'addr', 'add', address + '/32', 'dev', 'k05sec')
    run('ip', '-n', ns, 'link', 'set', 'k05sec', 'mtu', '1440', 'up')
    for p in peers:
        run('ip', '-n', ns, 'route', 'add', p['allowed'], 'dev', 'k05sec')


def pop(q):
    nsadd('k05-pop')
    save('pop.json', q)
    secure('k05-pop', q['access'], 0, 46505, q['peers'])
    run('ovsdb-tool', 'create', BASE / 'conf.db', '/usr/share/openvswitch/vswitch.ovsschema')
    spawn('ovsdb.log', ['ovsdb-server', BASE / 'conf.db', f'--remote=punix:{BASE}/db.sock',
                        f'--unixctl={BASE}/db.ctl', f'--pidfile={BASE}/db.pid'], 'k05-pop')
    for _ in range(100):
        if (BASE / 'db.sock').exists():
            break
        time.sleep(.03)
    vs('--no-wait', 'init')
    # OVS_RUNDIR confines management sockets to this private state directory.
    spawn('vswitchd.log', ['env', f'OVS_RUNDIR={BASE}', 'ovs-vswitchd', f'unix:{BASE}/db.sock',
                          f'--unixctl={BASE}/vs.ctl', f'--pidfile={BASE}/vs.pid'], 'k05-pop')
    vs('add-br', BR, '--', 'set', 'Bridge', BR, 'datapath_type=system', 'protocols=OpenFlow13',
       '--', 'set-fail-mode', BR, 'secure', '--', 'set', 'Interface', BR, 'mtu_request=1360')
    vs('add-port', BR, 'k05access', '--', 'set', 'Interface', 'k05access', 'type=gre',
       'ofport_request=10', f'options:local_ip={q["access"]}', 'options:remote_ip=flow', 'options:key=flow')
    # Every table has an explicit miss drop; bridge has no IP and no NORMAL.
    of('add-flows', target(), '-', data='table=0,priority=0,actions=drop\ntable=10,priority=0,actions=drop\n')
    if q.get('backbone'):
        a, other = q['backbone'], q['other_backbone']
        # IPvlan reuses the parent's MAC; no parent address/MTU/route changes.
        run('ip', 'link', 'add', 'k05bb', 'link', 'ens160', 'type', 'ipvlan', 'mode', 'l2')
        run('ip', 'link', 'set', 'k05bb', 'netns', 'k05-pop')
        run('ip', '-n', 'k05-pop', 'addr', 'add', a + '/29', 'dev', 'k05bb')
        # Allow MTU discovery ping, ARP, and only the exact trusted backbone GRE.
        rules = (f'table netdev k05 {{ chain bb {{ type filter hook ingress device "k05bb" priority -500; policy drop; '
                 f'ether type arp counter accept; ip saddr {other} ip daddr {a} ip protocol gre counter accept; '
                 f'ip saddr {other} ip daddr {a} ip protocol icmp counter accept; counter drop;\n }}\n }}\n')
        run('nft', '-f', '-', ns='k05-pop', data=rules)
        run('ip', '-n', 'k05-pop', 'link', 'set', 'k05bb', 'up')
        vs('add-port', BR, 'k05backbone', '--', 'set', 'Interface', 'k05backbone', 'type=gre',
           'ofport_request=20', f'options:local_ip={a}', 'options:remote_ip=flow', 'options:key=flow')
    return snapshot()


def lan(ns, router_ns, number, network, port=None):
    nsadd(ns)
    peer = f'k05p{number}'
    run('ip', '-n', router_ns, 'link', 'add', peer, 'type', 'veth', 'peer', 'name', 'eth0', 'netns', ns)
    mac = f'02:05:01:00:{number:02x}:01'
    run('ip', '-n', ns, 'link', 'set', 'eth0', 'address', mac, 'mtu', '1360', 'up')
    run('ip', '-n', ns, 'addr', 'add', network + '.1/24', 'dev', 'eth0')
    run('ip', '-n', ns, 'route', 'add', 'default', 'via', network + '.254')
    run('ip', '-n', router_ns, 'link', 'set', peer, 'mtu', '1360', 'up')
    if port is not None:
        vs('add-port', BR, peer, '--', 'set', 'Interface', peer, f'ofport_request={port}')
        run('ip', '-n', ns, 'neigh', 'replace', network + '.254', 'lladdr', GW, 'nud', 'permanent', 'dev', 'eth0')
    else:
        run('ip', '-n', router_ns, 'addr', 'add', network + '.254/24', 'dev', peer)
    spawn(f'identity-{number}.log', ['python3', HERE / 'identity.py', ns], ns)
    return mac


def routers(q):
    save('routers.json', q['routers'])
    pubs = load('public.json')
    for r in q['routers']:
        i = r['id']
        ns = f'k05-r{i}'
        nsadd(ns)
        secure(ns, r['access'], i, 46505 + i, [dict(pub=r['pop_pub'], allowed=r['pop_access'] + '/32',
                                                  endpoint=r['endpoint'] + ':46505')])
        run('sysctl', '-qw', 'net.ipv4.ip_forward=1', ns=ns)
        run('ip', '-n', ns, 'link', 'add', 'k05gre', 'type', 'gretap', 'local', r['access'],
            'remote', r['pop_access'], 'key', r['key'], 'ttl', '64', 'pmtudisc')
        mac = f'02:05:00:00:{i:02x}:01'
        run('ip', '-n', ns, 'link', 'set', 'k05gre', 'address', mac, 'mtu', '1360', 'up')
        run('ip', '-n', ns, 'addr', 'add', '169.254.5.1/30', 'dev', 'k05gre')
        run('ip', '-n', ns, 'neigh', 'replace', '169.254.5.2', 'lladdr', GW, 'nud', 'permanent', 'dev', 'k05gre')
        run('ip', '-n', ns, 'route', 'add', r['dest'] + '.0/24', 'via', '169.254.5.2', 'dev', 'k05gre')
        lan(f'k05-l{i}', ns, i, r['lan'])
    return pubs


def snapshot():
    result = dict(time=time.time(), cpu=Path('/proc/stat').read_text(), softirq=Path('/proc/softirqs').read_text(),
                  processes=run('ps', '-eo', 'pid,comm,pcpu'), namespaces={})
    for ns in load('names.json'):
        result['namespaces'][ns] = dict(links=run('ip', '-j', '-d', '-s', 'link', ns=ns),
                                        addresses=run('ip', '-j', 'addr', ns=ns), routes=run('ip', 'route', ns=ns))
        if ns == 'k05-pop' or ns.startswith('k05-r'):
            result['namespaces'][ns]['peers'] = run('trisense-ctl', 'show', '--interface', 'k05sec', '--json', ns=ns)
    if (BASE / 'vs.ctl').exists():
        result.update(ovs=vs('show'), flows=of('dump-flows', target()),
                      datapath=appctl('dpctl/show', '-s'), kernel_flows=appctl('dpctl/dump-flows', '-m'),
                      ports=of('dump-ports', target()), interfaces=vs('--format=json', 'list', 'Interface'),
                      ingress=run('nft', 'list', 'ruleset', ns='k05-pop'))
    return result


def main(q):
    a = q['action']
    if a == 'init':
        return init()
    if a == 'clear':
        return clear()
    if a == 'pop':
        return pop(q)
    if a == 'routers':
        return routers(q)
    if a == 'lan':
        return lan(q['ns'], 'k05-pop', q['number'], q['network'], q['port'])
    if a == 'flows':
        # Replace only our private bridge's rules; ofctl barrier waits for commit.
        of('replace-flows', target(), '-', data=q['flows'])
        return of('dump-flows', target())
    if a == 'of':
        return of(q['verb'], target(), *q.get('args', []))
    if a == 'ctl':
        return ctl(q['ns'], *q['args'])
    if a == 'exec':
        return run(*q['argv'], ns=q.get('ns'), check=q.get('check', True), data=q.get('data'))
    if a == 'spawn':
        return spawn(q['name'], q['argv'], q.get('ns'))
    if a == 'stop':
        return stop(q.get('names'))
    if a == 'read':
        assert '/' not in q['name']
        return (BASE / q['name']).read_text()
    if a == 'snapshot':
        return snapshot()
    if a == 'cleanup':
        before = load('baseline.json')
        clear()
        after = dict(network=net(), modules=Path('/proc/modules').read_text(), dmesg=run('dmesg', '--raw'),
                     taint=Path('/proc/sys/kernel/tainted').read_text())
        for p in BASE.glob('key-*'):
            p.unlink()
        return dict(before=before, after=after)
    raise ValueError(a)


if __name__ == '__main__':
    assert os.geteuid() == 0, 'requires normal authorized sudo'
    print(json.dumps(main(json.load(sys.stdin))))
