#!/usr/bin/env python3
"""Summarize recorded K05 receivers, synchronized CPU samples and OVS counters."""
import csv
import gzip
import importlib.util
import json
import math
from pathlib import Path
import re
import statistics as st

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs/validation/k05'
spec = importlib.util.spec_from_file_location('k04summary', ROOT / 'lab/k04-summarize.py')
k04 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k04)


def read(p):
    return json.loads(gzip.decompress(p.read_bytes()) if p.suffix == '.gz' else p.read_text())


def counters(s):
    m = re.search(r'lookups: hit:(\d+) missed:(\d+) lost:(\d+)', s)
    assert m
    return dict(zip(('hit', 'miss', 'lost'), map(int, m.groups())))


def ovs_cpu(d, h, lower, upper):
    offset = 28800 if h == 'a' else 0
    day = math.floor((d['before'][h]['time'] + offset)/86400)*86400-offset
    values = []
    for line in d['ovs_cpu'][h].splitlines():
        parts = line.split()
        if len(parts) < 9 or not re.fullmatch(r'\d\d:\d\d:\d\d', parts[0]):
            continue
        try:
            hh, mm, ss = map(int, parts[0].split(':'))
            timestamp = day + hh*3600 + mm*60 + ss
            value = float(parts[-3])
        except ValueError:
            continue
        if lower <= timestamp <= upper:
            values.append(value)
    assert values, f'missing OVS CPU samples: {d["tag"]}/{h}'
    return st.mean(values)


def summarize(d):
    bases = [s['start']['timestamp']['timesecs'] + d['omit'] for s in d['servers']]
    lower, upper = max(bases)+1, min(bases)+d['duration']-1
    rates, seconds = [], []
    for server, base in zip(d['servers'], bases):
        intervals = [i['sum'] for i in server['intervals'] if not i['sum'].get('omitted', False)
                     and base+i['sum']['start'] >= lower and base+i['sum']['end'] <= upper]
        duration = sum(i['seconds'] for i in intervals)
        assert duration > 0
        seconds.append(duration)
        rates.append(sum(i['bytes'] for i in intervals)*8/duration/1e6)
    recv = [c['end']['sum_received'] for c in d['clients']]
    packets = sum(r.get('packets', 0) for r in recv)
    lost = sum(r.get('lost_packets', 0) for r in recv)
    row = dict(tag=d['tag'], peers=d['count'], protocol='UDP' if d['udp'] else 'TCP',
               common_received_mbps=sum(rates), full_received_mbps=sum(r['bits_per_second'] for r in recv)/1e6,
               common_peer_mbps=rates, common_seconds_min=min(seconds), common_seconds_max=max(seconds),
               udp_loss_pct=lost/packets*100 if packets else None, udp_lost_packets=lost if packets else None,
               retransmits=sum(c['end']['sum_sent'].get('retransmits', 0) for c in d['clients']))
    for h in ('a', 'b'):
        # Reuse K04's full one-second per-core CPU sample selection and formula.
        record = dict(cpu={h:json.loads(d['cpu'][h])}, before=d['before'], clients=d['clients'],
                      parameters=dict(omit_s=d['omit'], duration_s=d['duration']))
        c = k04.cpu(record, h)
        row.update({h+'_'+key: value for key, value in c.items()})
        row[h+'_busy_cores_per_gbps'] = c['busy_cores']/(sum(rates)/1000)
        row[h+'_ovs_process_cpu_pct_one_core'] = ovs_cpu(d, h, lower, upper)
        before, after = [counters(d[when][h]['datapath']) for when in ('before', 'after')]
        for key in before:
            row[h+'_dp_'+key+'_delta'] = after[key]-before[key]
        hits, misses = row[h+'_dp_hit_delta'], row[h+'_dp_miss_delta']
        row[h+'_dp_hit_pct'] = hits/(hits+misses)*100 if hits+misses else None
        peers = [json.loads(d[when][h]['namespaces']['k05-pop']['peers'])[0]['peers'] for when in ('before','after')]
        lookup = {p['public_key']:p for p in peers[0]}
        row[h+'_peer_deltas'] = {p['public_key']:{key:p[key]-lookup[p['public_key']][key]
                                                   for key in ('rx_bytes','tx_bytes')} for p in peers[1]}
    row['active_B_peers'] = sum(p['rx_bytes'] > 10000 for p in row['b_peer_deltas'].values())
    assert row['active_B_peers'] == d['count']
    m = re.search(r'= ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+) ms', d['latency'])
    row['rtt_avg_ms'] = float(m.group(2)) if m else None
    row['rtt_max_ms'] = float(m.group(3)) if m else None
    m = re.search(r'([\d.]+)% packet loss', d['latency'])
    row['ping_loss_pct'] = float(m.group(1)) if m else None
    return row


def main():
    rows, invalid = [], []
    for p in sorted([*OUT.glob('tcp-*.json*'), *OUT.glob('udp400-*.json*')]):
        d = read(p)
        errors = [c.get('error', 'missing receiver summary') for c in d['clients']+d['servers']
                  if c.get('error') or 'sum_received' not in c.get('end', {})]
        if errors:
            invalid.append(dict(file=p.name, classification='INVALID / ENVIRONMENT_LIMITED', errors=errors))
            continue
        rows.append(summarize(d))
    (OUT/'measurements.json').write_text(json.dumps(rows, indent=2)+'\n')
    (OUT/'invalid.json').write_text(json.dumps(invalid, indent=2)+'\n')
    if rows:
        with (OUT/'measurements.csv').open('w') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
            writer.writeheader()
            writer.writerows({k:json.dumps(v) if isinstance(v, (list,dict)) else v for k,v in r.items()} for r in rows)
    medians = []
    for protocol, n in sorted({(r['protocol'],r['peers']) for r in rows}):
        group = [r for r in rows if (r['protocol'],r['peers']) == (protocol,n)]
        row = dict(protocol=protocol, peers=n, rounds=len(group))
        for k,v in group[0].items():
            if isinstance(v, (int,float)) and k != 'peers':
                row[k] = st.median(r[k] for r in group)
        medians.append(row)
        print(f'{protocol} {n} peers: {row["common_received_mbps"]:.2f} Mbps; '
              f'B CPU {row["b_busy_pct"]:.2f}%; B OVS {row["b_ovs_process_cpu_pct_one_core"]:.3f}% of one core')
    (OUT/'medians.json').write_text(json.dumps(medians, indent=2)+'\n')


if __name__ == '__main__':
    main()
