#!/usr/bin/env python3
"""K05 fixed two-VM experiments. Explicit phases, never run by make."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs/validation/k05'
STATE = ROOT / 'build/k05'
SSH = ['ssh', '-i', str(Path.home() / '.ssh/id_ed25519_devbox'), '-o', 'IdentitiesOnly=yes',
       '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', '-o', 'ControlMaster=auto', '-o',
       'ControlPersist=600', '-o', f'ControlPath={STATE}/ssh-%C', 'ts1@10.10.11.214']
GW = '02:05:00:ff:00:01'


def call(h, action, **kw):
    argv = ['sudo', '-n', 'python3', str(ROOT / 'lab/ovs-gre/host.py')] if h == 'a' else SSH + [
        'sudo', '-n', 'python3', '/home/ts1/host.py']
    p = subprocess.run(argv, input=json.dumps(dict(action=action, **kw)), capture_output=True, text=True, timeout=90)
    if p.returncode:
        raise RuntimeError(f'{h}/{action}: {p.stderr}')
    return json.loads(p.stdout)


def both(action, **kw):
    with ThreadPoolExecutor(2) as pool:
        jobs = {h: pool.submit(call, h, action, **kw) for h in ('a', 'b')}
        return {h: f.result() for h, f in jobs.items()}


def write(name, obj):
    (OUT / (name + '.json')).write_text(json.dumps(obj, indent=2) + '\n')


def ex(h, ns, *argv, check=True, data=None):
    return call(h, 'exec', ns=ns, argv=list(map(str, argv)), check=check, data=data)


def ping(h, ns, dst, size=56, count=3):
    return ex(h, ns, 'ping', '-n', '-M', 'do', '-c', count, '-W', '1', '-s', size, dst, check=False)


def identity(i, dest, expected=None, source=None):
    # A fresh nonce and a tenant-specific receiver identity disambiguate overlap.
    nonce = f'K05-{time.time_ns()}'
    code = ('import socket,json; s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.settimeout(1); '
            + (f's.bind(({source!r},0)); ' if source else '') +
            f's.sendto({nonce.encode()!r},({dest!r},45905)); '
            'print(s.recvfrom(2048)[0].decode())')
    r = ex('a', f'k05-l{i}', 'python3', '-c', code, check=False)
    if expected is not None:
        assert r['code'] == 0 and r['out'].strip() == expected + ':' + nonce, r
    r['nonce'] = nonce
    return r


def router(i, tenant, local, remote, pop='b'):
    pubs = json.loads((STATE / 'public.json').read_text())
    return dict(id=i, tenant=tenant, key=1000 + tenant, lan=f'192.168.{local}', dest=f'192.168.{remote}',
                access=f'198.18.5.{10+i}', pop_access='198.18.5.1' if pop == 'b' else '198.18.6.1',
                pop=pop, pub=pubs['a'][i], pop_pub=pubs[pop][0],
                endpoint='10.10.11.214' if pop == 'b' else '10.10.11.11')


def pop_setup(h, rs, backbone=False):
    return call(h, 'pop', access='198.18.5.1' if h == 'b' else '198.18.6.1',
                peers=[dict(pub=r['pub'], allowed=r['access'] + '/32') for r in rs if r['pop'] == h],
                **(dict(backbone='198.19.5.1' if h == 'a' else '198.19.5.2',
                        other_backbone='198.19.5.2' if h == 'a' else '198.19.5.1') if backbone else {}))


def flows(h, rs, sinks=None, backbone=False):
    lines = ['table=0,priority=0,actions=drop', 'table=10,priority=0,actions=drop']
    for r in rs:
        if r['pop'] == h:
            lines.append(f'cookie={r["id"]},table=0,priority=200,in_port=10,tun_src={r["access"]},'
                         f'tun_id={r["key"]},ip,nw_src={r["lan"]}.0/24,dl_dst={GW},'
                         f'actions=load:{r["tenant"]}->NXM_NX_REG0[],goto_table:10')
        elif backbone:
            lines.append(f'cookie={r["id"]},table=0,priority=200,in_port=20,'
                         f'tun_src={"198.19.5.2" if h == "a" else "198.19.5.1"},'
                         f'tun_id={2000+r["tenant"]},ip,nw_src={r["lan"]}.0/24,dl_dst={GW},'
                         f'actions=load:{r["tenant"]}->NXM_NX_REG0[],goto_table:10')
        # Delivery routes are constrained by tenant and destination prefix.
        if r['pop'] == h:
            action = (f'dec_ttl,set_field:{GW}->eth_src,set_field:02:05:00:00:{r["id"]:02x}:01->eth_dst,'
                      f'set_field:{r["access"]}->tun_dst,set_field:{r["key"]}->tun_id,'
                      'load:0->NXM_OF_IN_PORT[],output:10')
        else:
            action = (f'dec_ttl,set_field:{GW}->eth_src,set_field:{GW}->eth_dst,'
                      f'set_field:{"198.19.5.2" if h == "a" else "198.19.5.1"}->tun_dst,'
                      f'set_field:{2000+r["tenant"]}->tun_id,output:20')
        if r['pop'] == h or backbone:
            lines.append(f'cookie={r["id"]},table=10,priority=200,reg0={r["tenant"]},ip,'
                         f'nw_dst={r["lan"]}.0/24,actions={action}')
    for s in sinks or []:
        if s['host'] == h:
            lines.append(f'table=0,priority=200,in_port={s["port"]},ip,nw_src={s["lan"]}.0/24,dl_dst={GW},'
                         f'actions=load:{s["tenant"]}->NXM_NX_REG0[],goto_table:10')
            action = (f'dec_ttl,set_field:{GW}->eth_src,set_field:02:05:01:00:{s["id"]:02x}:01->eth_dst,'
                      f'output:{s["port"]}')
        else:
            lines.append(f'table=0,priority=200,in_port=20,tun_src={"198.19.5.2" if h == "a" else "198.19.5.1"},'
                         f'tun_id={2000+s["tenant"]},ip,nw_src={s["lan"]}.0/24,dl_dst={GW},'
                         f'actions=load:{s["tenant"]}->NXM_NX_REG0[],goto_table:10')
            action = (f'dec_ttl,set_field:{GW}->eth_src,set_field:{GW}->eth_dst,'
                      f'set_field:{"198.19.5.2" if h == "a" else "198.19.5.1"}->tun_dst,'
                      f'set_field:{2000+s["tenant"]}->tun_id,output:20')
        lines.append(f'table=10,priority=200,reg0={s["tenant"]},ip,nw_dst={s["lan"]}.0/24,actions={action}')
    return call(h, 'flows', flows='\n'.join(lines) + '\n')


def capture_start(h, name, ns, iface, expression):
    return call(h, 'spawn', name=name, ns=ns, argv=['tcpdump', '-p', '-n', '-e', '-vv', '-A', '-l',
                '-i', iface, '-s', '192', expression])


def capture_stop(h, names):
    call(h, 'stop', names=names)
    time.sleep(.3)
    return {n: call(h, 'read', name=n) for n in names}


def test01():
    both('clear')
    rs = [router(1, 1, 101, 102)]
    pop_setup('b', rs)
    call('a', 'routers', routers=rs)
    call('b', 'lan', ns='k05-sink', number=50, network='192.168.102', port=50)
    # A business endpoint directly attached to POP is the Test01 destination.
    sink = dict(id=50, host='b', port=50, lan='192.168.102', tenant=1)
    flows('b', rs, [sink])
    capture_start('b', 't01-outer.log', None, 'ens160', 'host 10.10.11.11 and udp port 46505')
    capture_start('b', 't01-gre.log', 'k05-pop', 'k05sec', 'ip proto 47')
    capture_start('b', 't01-lan.log', 'k05-sink', 'eth0', 'icmp or udp port 45905')
    time.sleep(.5)
    result = dict(forward=ping('a', 'k05-l1', '192.168.102.1'),
                  reverse=ping('b', 'k05-sink', '192.168.101.1'),
                  identity=identity(1, '192.168.102.1', 'k05-sink'), snapshot=both('snapshot'))
    result['captures'] = capture_stop('b', ['t01-outer.log', 't01-gre.log', 't01-lan.log'])
    write('test01', result)
    assert all(result[d]['code'] == 0 for d in ('forward', 'reverse'))
    print('TEST01 PASS', flush=True)


def configure02(cross=False):
    both('clear')
    rs = [router(i, 1 if i <= 2 else 2, 101 if i % 2 else 102, 102 if i % 2 else 101,
                 pop='a' if cross and i % 2 == 0 else 'b') for i in range(1, 5)]
    pop_setup('b', rs, cross)
    if cross:
        pop_setup('a', rs, True)
    call('a', 'routers', routers=rs)
    flows('b', rs, backbone=cross)
    if cross:
        flows('a', rs, backbone=True)
    return rs


def connectivity(rs):
    out = {}
    for r in rs:
        j = r['id'] + (1 if r['id'] % 2 else -1)
        dst = r['dest'] + '.1'
        out[str(r['id'])] = dict(ping=ping('a', f'k05-l{r["id"]}', dst),
                                identity=identity(r['id'], dst, f'k05-l{j}'))
        assert out[str(r['id'])]['ping']['code'] == 0
    return out


def key_change(i, key):
    ns = f'k05-r{i}'
    ex('a', ns, 'ip', 'link', 'set', 'k05gre', 'down')
    ex('a', ns, 'ip', 'link', 'set', 'k05gre', 'type', 'gretap', 'key', key)
    ex('a', ns, 'ip', 'link', 'set', 'k05gre', 'up')
    restore_gre_route(i)


def restore_gre_route(i):
    ns = f'k05-r{i}'
    ex('a', ns, 'ip', 'neigh', 'replace', '169.254.5.2', 'lladdr', GW, 'nud', 'permanent', 'dev', 'k05gre')
    ex('a', ns, 'ip', 'route', 'replace', f'192.168.{102 if i % 2 else 101}.0/24',
       'via', '169.254.5.2', 'dev', 'k05gre')


def test02():
    rs = configure02()
    result = dict(connectivity=connectivity(rs), before=both('snapshot'), negatives={})
    capture_start('a', 't02-tenantB.log', 'k05-l4', 'eth0', 'icmp or udp port 45905 or arp')
    capture_start('a', 't02-tenantA.log', 'k05-l2', 'eth0', 'icmp or udp port 45905 or arp')
    capture_start('b', 't02-plaintext.log', 'k05-pop', 'k05sec', 'ip proto 47')
    capture_start('a', 't02-sender.log', 'k05-r1', 'k05sec', 'ip proto 47')
    result['tenantA_marker'] = identity(1, '192.168.102.1', 'k05-l2')
    arp = ('import socket,struct; s=socket.socket(socket.AF_PACKET,socket.SOCK_RAW); s.bind(("k05gre",0)); '
           'm=bytes.fromhex("0205ab000001"); a=struct.pack("!HHBBH",1,0x800,6,4,1)+m+'
           'socket.inet_aton("192.168.101.1")+bytes(6)+socket.inet_aton("192.168.102.1"); '
           'print(s.send(bytes.fromhex("ffffffffffff")+m+bytes.fromhex("0806")+a))')
    result['arp_probe'] = ex('a', 'k05-r1', 'python3', '-c', arp)
    key_change(1, 1002)
    result['negatives']['other_tenant_key'] = identity(1, '192.168.102.1')
    key_change(1, 9999)
    result['negatives']['unknown_key'] = identity(1, '192.168.102.1')
    key_change(1, 1001)
    ex('a', 'k05-r1', 'ip', 'route', 'add', '192.168.103.0/24', 'via', '169.254.5.2', 'dev', 'k05gre')
    result['default_before'] = call('b', 'snapshot')
    result['negatives']['default_destination'] = identity(1, '192.168.103.1')
    result['default_after'] = call('b', 'snapshot')
    ex('a', 'k05-r1', 'ip', 'route', 'del', '192.168.103.0/24')
    # Authorized peer, unauthorized inner business source (keeps a return route).
    ex('a', 'k05-l1', 'ip', 'addr', 'add', '203.0.113.1/32', 'dev', 'eth0')
    ex('a', 'k05-r1', 'ip', 'route', 'add', '203.0.113.1/32', 'dev', 'k05p1')
    result['negatives']['lan_source'] = identity(1, '192.168.102.1', source='203.0.113.1')
    ex('a', 'k05-l1', 'ip', 'addr', 'del', '203.0.113.1/32', 'dev', 'eth0')
    ex('a', 'k05-r1', 'ip', 'route', 'del', '203.0.113.1/32', 'dev', 'k05p1')
    # Peer1 encrypts GRE with Peer3's authorized outer source /32.
    ex('a', 'k05-r1', 'ip', 'addr', 'add', '198.18.5.13/32', 'dev', 'k05sec')
    ex('a', 'k05-r1', 'ip', 'link', 'set', 'k05gre', 'down')
    ex('a', 'k05-r1', 'ip', 'link', 'set', 'k05gre', 'type', 'gretap', 'local', '198.18.5.13', 'key', '1002')
    ex('a', 'k05-r1', 'ip', 'link', 'set', 'k05gre', 'up')
    restore_gre_route(1)
    result['negatives']['peer_source'] = identity(1, '192.168.102.1')
    ex('a', 'k05-r1', 'ip', 'link', 'set', 'k05gre', 'down')
    ex('a', 'k05-r1', 'ip', 'link', 'set', 'k05gre', 'type', 'gretap', 'local', '198.18.5.11', 'key', '1001')
    ex('a', 'k05-r1', 'ip', 'link', 'set', 'k05gre', 'up')
    restore_gre_route(1)
    ex('a', 'k05-r1', 'ip', 'addr', 'del', '198.18.5.13/32', 'dev', 'k05sec')
    # Revocation is applied to previously warm kernel flows, not a cold path.
    identity(1, '192.168.102.1', 'k05-l2')
    result['warm_request'] = identity(1, '192.168.102.1', 'k05-l2')
    result['warm'] = both('snapshot')
    call('b', 'of', verb='del-flows', args=['cookie=1/-1'])
    time.sleep(1)
    result['negatives']['flow_revoked'] = identity(1, '192.168.102.1')
    flows('b', rs)
    identity(1, '192.168.102.1', 'k05-l2')
    result['peer_warm_request'] = identity(1, '192.168.102.1', 'k05-l2')
    result['peer_warm'] = both('snapshot')
    call('b', 'ctl', ns='k05-pop', args=['--peer', rs[0]['pub'], '--remove'])
    time.sleep(1)
    result['negatives']['peer_removed'] = identity(1, '192.168.102.1')
    call('b', 'ctl', ns='k05-pop', args=['--peer', rs[0]['pub'], '--allowed-ips', rs[0]['access']+'/32'])
    result['captures'] = {'endpoints': capture_stop('a', ['t02-tenantA.log', 't02-tenantB.log']),
                          'sender': capture_stop('a', ['t02-sender.log']),
                          'gre': capture_stop('b', ['t02-plaintext.log'])}
    result['after'] = both('snapshot')
    result['unencrypted'] = bypass(False)
    write('test02', result)
    assert all(r['code'] != 0 for r in result['negatives'].values()), result['negatives']
    for r in result['negatives'].values():
        assert all(r['nonce'] not in t for t in result['captures']['endpoints'].values())
    for name in ('other_tenant_key', 'unknown_key', 'lan_source'):
        assert result['negatives'][name]['nonce'] in result['captures']['gre']['t02-plaintext.log']
    for r in result['negatives'].values():
        assert r['nonce'] in result['captures']['sender']['t02-sender.log']
    assert result['tenantA_marker']['nonce'] not in result['captures']['endpoints']['t02-tenantB.log']
    assert '02:05:ab:00:00:01' not in result['captures']['endpoints']['t02-tenantB.log']
    print('TEST02 PASS (authorization, isolation, revocation, unencrypted injection)', flush=True)


def test03():
    rs = configure02(cross=True)
    result = dict(underlay=ping('a', 'k05-pop', '198.19.5.2'))
    assert result['underlay']['code'] == 0, result
    for h in ('a', 'b'):
        capture_start(h, 't03-backbone.log', 'k05-pop', 'k05bb', 'ip proto 47')
        capture_start(h, 't03-access.log', 'k05-pop', 'k05sec', 'ip proto 47')
    result['connectivity'] = connectivity(rs)
    capture_start('a', 't03-tenantB.log', 'k05-l4', 'eth0', 'udp port 45905 or arp')
    capture_start('a', 't03-tenantA.log', 'k05-l2', 'eth0', 'udp port 45905 or arp')
    result['tenantA_marker'] = identity(1, '192.168.102.1', 'k05-l2')
    key_change(1, 1002)
    result['other_tenant_key'] = identity(1, '192.168.102.1')
    key_change(1, 1001)
    result['endpoint_captures'] = capture_stop('a', ['t03-tenantA.log', 't03-tenantB.log'])
    assert result['other_tenant_key']['code'] != 0
    assert all(result['other_tenant_key']['nonce'] not in t for t in result['endpoint_captures'].values())
    assert result['tenantA_marker']['nonce'] not in result['endpoint_captures']['t03-tenantB.log']
    result['snapshot'] = both('snapshot')
    result['unencrypted'] = bypass(True)
    result['captures'] = {h: capture_stop(h, ['t03-backbone.log', 't03-access.log']) for h in ('a', 'b')}
    write('test03', result)
    print('TEST03 PASS (cross-device backbone and tenant isolation)', flush=True)


def bypass(backbone):
    mac = json.loads(ex('b', None, 'ip', '-j', 'link', 'show', 'ens160'))[0]['address']
    capture_start('b', 'bypass-wire.log', None, 'ens160', 'ip proto 47 and src net 198.18.0.0/15')
    capture_start('a', 'bypass-victimA.log', 'k05-l2', 'eth0', 'udp dst port 45905')
    capture_start('a', 'bypass-victimB.log', 'k05-l4', 'eth0', 'udp dst port 45905')
    attacks = [('198.18.5.11', '198.18.5.1', 1001), ('198.18.5.11', '10.10.11.214', 1001)]
    if backbone:
        attacks += [('198.18.5.11', '198.19.5.2', 1001), ('198.19.5.1', '198.19.5.2', 1001)]
    result = dict(before=call('b', 'snapshot'), probes=[])
    time.sleep(.3)
    for src, dst, key in attacks:
        result['probes'].append(ex('a', None, 'python3', ROOT / 'lab/ovs-gre/inject.py',
                                   'ens160', mac, src, dst, key, '192.168.101.1'))
    time.sleep(.5)
    result['wire'] = capture_stop('b', ['bypass-wire.log'])
    result['victims'] = capture_stop('a', ['bypass-victimA.log', 'bypass-victimB.log'])
    result['after'] = call('b', 'snapshot')
    assert all('K05-UNENCRYPTED-INJECTION' not in t for t in result['victims'].values())
    assert 'GREv0' in result['wire']['bypass-wire.log'], 'probe must reach actual B NIC'
    return result


def perf_setup(count):
    both('clear')
    # N independent peers enter B; business sinks are on A behind backbone.
    rs = [router(i, i, 100+i, 200+i) for i in range(1, count+1)]
    sinks = [dict(id=50+i, port=50+i, lan=f'192.168.{200+i}', tenant=i, host='a')
             for i in range(1, count+1)]
    for h in ('a', 'b'):
        pop_setup(h, rs, True)
    call('a', 'routers', routers=rs)
    for s in sinks:
        call('a', 'lan', ns=f'k05-s{s["tenant"]}', number=s['id'], network=s['lan'], port=s['port'])
    for h in ('a', 'b'):
        flows(h, rs, sinks, True)
    for r in rs:
        identity(r['id'], r['dest']+'.1', f'k05-s{r["id"]}')
    return rs


def measure(count, repeat, udp=False, duration=30):
    tag = f'{"udp400" if udp else "tcp"}-{count}-r{repeat}'
    print(f'START {tag}', flush=True)
    before = both('snapshot')
    names = {h: [] for h in ('a', 'b')}
    for h in ('a', 'b'):
        names[h] += ['cpu.json', 'ovs-cpu.log']
        call(h, 'spawn', name='cpu.json', argv=['mpstat', '-P', 'ALL', '-o', 'JSON', '1', str(duration+7)])
        pid = ex(h, None, 'cat', '/var/tmp/trisense-k05/vs.pid').strip()
        call(h, 'spawn', name='ovs-cpu.log', argv=['pidstat', '-u', '-h', '-p', pid, '1', str(duration+7)])
    names['a'] += ['latency.log']
    call('a', 'spawn', name='latency.log', ns='k05-l1',
         argv=['ping', '-n', '-i', '.2', '-w', str(duration+5), '192.168.201.1'])
    for i in range(1, count+1):
        name = f'server-{i}.json'
        names['a'].append(name)
        call('a', 'spawn', name=name, ns=f'k05-s{i}',
             argv=['iperf3', '-s', '-1', '-B', f'192.168.{200+i}.1', '-p', '45910', '-J'])
    time.sleep(.3)
    for i in range(1, count+1):
        name = f'client-{i}.json'
        names['a'].append(name)
        argv = ['iperf3', '-c', f'192.168.{200+i}.1', '-p', '45910', '-t', str(duration), '-O', '3',
                '-J', '--get-server-output', '--connect-timeout', '5000']
        if udp:
            argv += ['-u', '-b', str(int(400e6/count)), '-l', '1200']
        call('a', 'spawn', name=name, ns=f'k05-l{i}', argv=argv)
    time.sleep(duration+8)
    after = both('snapshot')
    # Stop only measurement jobs, keeping endpoint services and OVS alive.
    for h in ('a', 'b'):
        call(h, 'stop', names=names[h])
    data = dict(tag=tag, count=count, repeat=repeat, udp=udp, duration=duration, omit=3, mtu=1360,
                topology='A LAN -> A Router -> encrypted UDP -> B POP -> GRE backbone -> A POP -> A sink',
                before=before, after=after,
                clients=[json.loads(call('a', 'read', name=f'client-{i}.json')) for i in range(1, count+1)],
                servers=[json.loads(call('a', 'read', name=f'server-{i}.json')) for i in range(1, count+1)],
                cpu={h: call(h, 'read', name='cpu.json') for h in ('a', 'b')},
                ovs_cpu={h: call(h, 'read', name='ovs-cpu.log') for h in ('a', 'b')},
                latency=call('a', 'read', name='latency.log'))
    write(tag, data)
    errors = [d.get('error') for d in data['clients']+data['servers'] if 'error' in d]
    if errors:
        print(f'INVALID / ENVIRONMENT_LIMITED {tag}: {errors}; stopping scenario', flush=True)
        return False
    print(f'DONE {tag} receiver_Mbps={sum(d["end"]["sum_received"]["bits_per_second"] for d in data["clients"])/1e6:.2f}', flush=True)
    return True


def benchmark():
    for count in (1, 4, 8):
        perf_setup(count)
        for repeat in range(1, 4):
            if not measure(count, repeat):
                break
    # One controlled aggregate UDP group, with eight distinct real peers.
    measure(8, 1, udp=True)


def mtu():
    # Two access legs + two POP contexts + real cross-device backbone.
    rs = configure02(cross=True)
    connectivity(rs)
    result = dict(conservative=ping('a', 'k05-l1', '192.168.102.1', size=1332))
    for i in range(1, 5):
        for ns, dev in [(f'k05-l{i}', 'eth0'), (f'k05-r{i}', f'k05p{i}'), (f'k05-r{i}', 'k05gre')]:
            ex('a', ns, 'ip', 'link', 'set', dev, 'mtu', 1400)
    for h in ('a', 'b'):
        capture_start(h, 'mtu-wire.log', None, 'ens160',
                      '(udp portrange 46505-46513 or ip proto 47 or (ip[6:2] & 0x3fff != 0)) and (net 198.19.5.0/29 or host 10.10.11.214)')
        capture_start(h, 'mtu-access.log', 'k05-pop', 'k05sec', 'ip proto 47 or (ip[6:2] & 0x3fff != 0)')
        capture_start(h, 'mtu-backbone.log', 'k05-pop', 'k05bb', 'ip proto 47')
    result['cross_pop'] = {str(size): ping('a', 'k05-l1', '192.168.102.1', size=size-28, count=2)
                           for size in (1360, 1380, 1390, 1398, 1399, 1400)}
    result['reverse'] = {str(size): ping('a', 'k05-l2', '192.168.101.1', size=size-28, count=2)
                         for size in (1398, 1399)}
    result['snapshots'] = both('snapshot')
    result['captures'] = {h: capture_stop(h, ['mtu-wire.log', 'mtu-access.log', 'mtu-backbone.log']) for h in ('a', 'b')}
    write('mtu', result)
    print('MTU boundary recorded', flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase', choices=['init', 'test01', 'test02', 'test03', 'benchmark', 'mtu', 'cleanup'])
    a = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.phase == 'init':
        pubs = both('init')
        (STATE / 'public.json').write_text(json.dumps(pubs))
    elif a.phase == 'cleanup':
        write('cleanup', both('cleanup'))
    else:
        globals()[a.phase]()


if __name__ == '__main__':
    main()
