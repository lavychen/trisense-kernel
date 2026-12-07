#!/usr/bin/env python3
"""Explicit two-device K04 measurements using iperf3 and existing CLIs.

Run phases manually after preflight, authenticated helper deployment, baseline
initialization and official rc4 installation. Never invoked by a make target.
Private keys remain on their respective machines. See lab/README.md.
"""
import argparse
import concurrent.futures
import json
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/validation/k04'
SSH = ['ssh', '-i', str(Path.home() / '.ssh/id_ed25519_devbox'), '-o', 'IdentitiesOnly=yes',
       '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', '-o', 'ControlMaster=auto',
       '-o', 'ControlPersist=600', '-o', f'ControlPath={ROOT}/build/k04/ssh-%C', 'ts1@10.10.11.214']
HOST_A, HOST_B = '10.10.11.11', '10.10.11.214'


def call(host, action, **kw):
    command = (['sudo', '-n', 'python3', str(ROOT / 'lab/k04-host.py')] if host == 'a' else
               SSH + ['sudo', '-n', 'python3', '/home/ts1/k04-host.py'])
    p = subprocess.run(command, input=json.dumps(dict(action=action, **kw)), text=True,
                       capture_output=True, timeout=60)
    if p.returncode:
        raise RuntimeError(f'{host}/{action}: {p.stderr}')
    return json.loads(p.stdout)


def both(action, **kw):
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        futures = {h: pool.submit(call, h, action, **kw) for h in ('a', 'b')}
        return {h: f.result() for h, f in futures.items()}


def write(name, obj):
    (OUT / name).write_text(json.dumps(obj, indent=2) + '\n')


def setup(router_kind, pop_kind=None, count=1):
    pubs = json.loads((ROOT / 'build/k04/public-keys.json').read_text())
    both('clear')
    call('b', 'configure', role='pop', kind=pop_kind or router_kind, count=count, pubs=pubs['a'])
    call('a', 'configure', role='router', kind=router_kind, count=count, pubs=pubs['b'], endpoint=HOST_B)
    time.sleep(1)
    for i in range(count):
        text = call('a', 'ping', ns=f'k04-r{i+1}', target='198.18.4.1', count=1)
        if ', 0% packet loss' not in text:
            raise RuntimeError(f'peer {i+1} failed real encrypted ping: {text}')


def measure(tag, count=1, udp=None, size=1200, streams=1, reverse=False, duration=30, underlay=False):
    print(f'START {tag} {time.strftime("%H:%M:%S")}', flush=True)
    before = both('snapshot')
    target = HOST_B if underlay else '198.18.4.1'
    for h in ('a', 'b'):
        call(h, 'spawn', name='cpu.json', argv=['mpstat', '-P', 'ALL', '-o', 'JSON', '1', str(duration+5)])
        ns = None if underlay else ('k04-r1' if h == 'a' else 'k04-pop')
        ping_target = target if h == 'a' else (HOST_A if underlay else '198.18.4.2')
        call(h, 'spawn', ns=ns, name='latency.log', argv=['ping', '-n', '-i', '0.2', '-w', str(duration+3), ping_target])
    for i in range(count):
        call('b', 'spawn', ns=None if underlay else 'k04-pop', name=f'server-{i}.json',
             argv=['iperf3', '-s', '-1', '-B', target, '-p', str(46200+i), '-J'])
    time.sleep(0.5)
    jobs = []
    for i in range(count):
        argv = ['iperf3', '-c', target, '-p', str(46200+i), '-t', str(duration), '-O', '3',
                '-J', '--get-server-output', '-P', str(streams), '--connect-timeout', '5000']
        if udp is not None:
            argv += ['-u', '-b', str(udp), '-l', str(size)]
        if reverse:
            argv += ['-R']
        jobs.append({'ns':None if underlay else f'k04-r{i+1}','name':f'client-{i}.json','argv':argv})
    call('a','spawn-clients',jobs=jobs)
    # Clients run concurrently. This wait includes warmup, effective sampling,
    # and a short JSON/report drain. Long runs are sampled every minute.
    samples = []
    finish = time.monotonic() + duration + 7
    while time.monotonic() < finish:
        time.sleep(min(60, max(0, finish-time.monotonic())))
        samples.append(both('snapshot'))
        if duration > 60:
            print(f'PROGRESS {tag} remaining={max(0, finish-time.monotonic()):.0f}s', flush=True)
    after = both('snapshot')
    clients = [json.loads(call('a', 'read', name=f'client-{i}.json')) for i in range(count)]
    servers = [json.loads(call('b', 'read', name=f'server-{i}.json')) for i in range(count)]
    both('stop')
    record = {'tag': tag, 'parameters': {'count': count, 'udp_bps_per_peer': udp, 'udp_payload_bytes': size if udp else None,
              'streams_per_peer': streams, 'reverse': reverse, 'duration_s': duration, 'omit_s': 3,
              'underlay': underlay, 'client_start':'batch', 'direction': 'B->A' if reverse else 'A->B', 'mtu': None if underlay else 1420},
              'before': before, 'after': after, 'samples': samples, 'clients': clients, 'servers': servers,
              'cpu': {h: json.loads(call(h, 'read', name='cpu.json')) for h in ('a','b')},
              'latency': {h: call(h, 'read', name='latency.log') for h in ('a','b')}}
    write(tag + '.json', record)
    for client in clients:
        if 'error' in client:
            raise RuntimeError(client['error'])
    rates = []
    for client in clients:
        end = client['end']
        rates.append(end['sum_received']['bits_per_second'])
    print(f'DONE {tag} received_Mbps={sum(rates)/1e6:.2f}', flush=True)
    return record


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase', choices=['initialize', 'baseline', 'single', 'multi', 'pps', 'stability', 'interop', 'mtu', 'cleanup'])
    p.add_argument('--sustainable-mbps', type=float, default=500)
    p.add_argument('--stability-per-peer-mbps', type=float, default=50)
    a = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.phase == 'initialize':
        pubs = {h: call(h, 'initialize', role='router' if h == 'a' else 'pop') for h in ('a','b')}
        (ROOT / 'build/k04/public-keys.json').write_text(json.dumps(pubs))
    elif a.phase == 'baseline':
        write('idle-latency.json', {h:call(h,'ping',target=HOST_B if h=='a' else HOST_A,count=10) for h in ('a','b')})
        for repeat in range(1,4):
            for name, streams, reverse in [('tcp-forward',1,False), ('tcp-reverse',1,True), ('tcp-p4',4,False)]:
                measure(f'ip-{name}-r{repeat}', underlay=True, streams=streams, reverse=reverse)
        for mbps in (500,1000,2000,4000):
            measure(f'ip-udp-{mbps}', underlay=True, udp=mbps*1e6)
        for per_process in (250,500):
            measure(f'ip-udp-p4-{per_process}', underlay=True, count=4, udp=per_process*1e6)
    elif a.phase == 'single':
        for repeat in range(1,4):
            for kind in (['wireguard','trisense'] if repeat % 2 else ['trisense','wireguard']):
                setup(kind)
                for name, streams, reverse, udp in [('tcp-forward',1,False,None), ('tcp-reverse',1,True,None),
                        ('tcp-p4',4,False,None), ('udp-500',1,False,500e6)]:
                    measure(f'{kind}-single-{name}-r{repeat}', streams=streams, reverse=reverse, udp=udp)
        for mbps in (750,1000,1500):
            for kind in ('wireguard','trisense'):
                setup(kind)
                measure(f'{kind}-single-udp-{mbps}', udp=mbps*1e6)
    elif a.phase == 'multi':
        for count in (4,8,16):
            for repeat in range(1,4):
                for kind in (['wireguard','trisense'] if repeat % 2 else ['trisense','wireguard']):
                    setup(kind,count=count)
                    measure(f'{kind}-multi-{count}-tcp-r{repeat}', count=count)
            for kind in ('wireguard','trisense'):
                setup(kind,count=count)
                measure(f'{kind}-multi-{count}-udp500', count=count, udp=500e6)
                measure(f'{kind}-multi-{count}-udp-controlled400', count=count, udp=400e6/count)
    elif a.phase == 'pps':
        for count in (1,8):
            for size in (64,512,1200):
                for kind in ('wireguard','trisense'):
                    setup(kind,count=count)
                    measure(f'{kind}-pps-{count}-{size}', count=count, size=size,
                            udp=a.sustainable_mbps*1e6/count)
    elif a.phase == 'stability':
        setup('trisense',count=8)
        measure('trisense-stability-8',count=8,udp=a.stability_per_peer_mbps*1e6,duration=1800)
    elif a.phase == 'interop':
        result = []
        for rk,pk in [('trisense','wireguard'),('wireguard','trisense')]:
            setup(rk,pk)
            before = both('status')
            ping = {'a':call('a','ping',ns='k04-r1',target='198.18.4.1'),
                    'b':call('b','ping',ns='k04-pop',target='198.18.4.2')}
            result.append({'router':rk,'pop':pk,'before':before,'ping':ping,'after':both('status')})
        write('interoperability.json',result)
    elif a.phase == 'mtu':
        result = {'underlay':{str(s):call('a','ping',target=HOST_B,size=s,count=1) for s in (1472,1473)}}
        for kind in ('wireguard','trisense'):
            setup(kind)
            idle = {'a':call('a','ping',ns='k04-r1',target='198.18.4.1',count=10),
                    'b':call('b','ping',ns='k04-pop',target='198.18.4.2',count=10)}
            # A narrow capture on the real NIC: experiment UDP and IPv4 fragments
            # only, snaplen excludes encrypted application payload.
            call('b','spawn',name='mtu-capture.log',argv=['tcpdump','-p','-n','-i','ens160','-s','96','-vv','-l',
                 f'host {HOST_A} and (udp port 46184 or (ip[6:2] & 0x3fff != 0))'])
            result[kind] = {str(s):call('a','ping',ns='k04-r1',target='198.18.4.1',size=s,count=2)
                            for s in (1372,1392,1393)}
            result[kind]['idle-ping56'] = idle
            call('a','mtu',ns='k04-r1',value=1440)
            call('b','mtu',ns='k04-pop',value=1440)
            result[kind]['ipv4-max-1440'] = {str(s):call('a','ping',ns='k04-r1',target='198.18.4.1',size=s,count=2)
                                           for s in (1412,1413)}
            call('a','mtu',ns='k04-r1',value=1420)
            call('b','mtu',ns='k04-pop',value=1420)
            both('stop')
            result[kind]['capture'] = call('b','read',name='mtu-capture.log')
        write('mtu.json', result)
    elif a.phase == 'cleanup':
        write('cleanup.json',both('cleanup'))


if __name__ == '__main__':
    try:
        main()
    except (Exception, KeyboardInterrupt):
        # End owned traffic even on interruption; retain topology/state for an
        # explicit cleanup or diagnosis rather than hiding the failure.
        both('stop')
        raise
