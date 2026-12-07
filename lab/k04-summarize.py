#!/usr/bin/env python3
"""Derive compact CSV/JSON from actual K04 iperf3 and mpstat records."""
import csv
import gzip
import json
import math
from pathlib import Path
import re
import statistics as st

OUT = Path(__file__).resolve().parents[1] / 'docs/validation/k04'


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix == '.gz' else path.read_text())


def cpu(record, host):
    data = record['cpu'][host]['sysstat']['hosts'][0]
    n = int(data['number-of-cpus'])
    # Only full 1-second CPU samples inside all peers' common effective window.
    starts = [c['start']['timestamp']['timesecs'] + record['parameters']['omit_s'] for c in record['clients']]
    lower = max(starts) + 1
    upper = min(starts) + record['parameters']['duration_s'] - 1
    offset = record['before'][host].get('utc_offset_s', 28800 if host == 'a' else 0)
    day = math.floor((record['before'][host]['time'] + offset) / 86400) * 86400 - offset
    samples = []
    for sample in data['statistics']:
        hh, mm, ss = map(int, sample['timestamp'].split(':'))
        timestamp = day + hh*3600 + mm*60 + ss
        if timestamp < record['before'][host]['time'] - 43200:
            timestamp += 86400
        if lower <= timestamp <= upper:
            samples.append(sample['cpu-load'])
    def busy(row):
        return sum(row.get(k, 0) for k in ('usr','nice','sys','irq','soft'))
    all_rows = [next(x for x in rows if x['cpu'] == 'all') for rows in samples]
    cores = {i:[next(x for x in rows if x['cpu']==str(i)) for rows in samples] for i in range(n)}
    return {'busy_pct': st.mean(map(busy,all_rows)),
            'busy_cores': st.mean(map(busy,all_rows))*n/100,
            'soft_pct': st.mean(x['soft'] for x in all_rows),
            'max_core_mean_pct': max(st.mean(map(busy,rows)) for rows in cores.values()),
            'max_core_sample_pct': max(busy(x) for rows in cores.values() for x in rows),
            'samples': len(samples)}


def summarize(record):
    p = record['parameters']
    ends = [c['end'] for c in record['clients']]
    recv = [e['sum_received'] for e in ends]
    mbps = [x['bits_per_second']/1e6 for x in recv]
    loss = sum(x.get('lost_packets',0) for x in recv)
    packets = sum(x.get('packets',0) for x in recv)
    duration = st.mean(x['seconds'] for x in recv)
    row = {'tag':record['tag'], 'direction':p['direction'], 'peers':None if p['underlay'] else p['count'],
           'client_start':p.get('client_start','sequential'),
           'iperf_processes':p['count'],
           'streams_per_peer':p['streams_per_peer'], 'protocol':'UDP' if p['udp_bps_per_peer'] else 'TCP',
           'udp_payload_bytes':p['udp_payload_bytes'], 'offered_mbps_per_peer':(p['udp_bps_per_peer'] or 0)/1e6,
           'received_mbps':sum(mbps), 'min_peer_mbps':min(mbps),'max_peer_mbps':max(mbps),
           'sent_mbps':sum(e['sum_sent']['bits_per_second'] for e in ends)/1e6,
           'iperf_client_process_cpu_pct_sum':sum(e['cpu_utilization_percent']['host_total'] for e in ends),
           'iperf_server_process_cpu_pct_sum':sum(e['cpu_utilization_percent']['remote_total'] for e in ends),
           'jain_fairness':sum(mbps)**2/(len(mbps)*sum(x*x for x in mbps)),
           'retransmits':sum(e.get('sum_sent',{}).get('retransmits',0) for e in ends),
           'udp_lost_packets':loss,'udp_packets':packets,'udp_loss_pct':loss/packets*100 if packets else None,
           'received_pps':sum(x['bytes']/p['udp_payload_bytes']/x['seconds'] for x in recv) if packets else None,
           'max_jitter_ms':max((x.get('jitter_ms',0) for x in recv),default=0) if packets else None,
           'effective_seconds':duration,
           'flow_start_spread_s':max(c['start']['timestamp']['timesecs'] for c in record['clients'])-min(c['start']['timestamp']['timesecs'] for c in record['clients']),
           'per_peer_mbps':json.dumps(mbps)}
    # Server-side received intervals, restricted to the period when every
    # independent process is active. Whole-second timestamps need a conservative
    # 1-second margin at each edge; no interpolation or synthetic bytes.
    receivers = record['clients'] if p['reverse'] else record['servers']
    bases = [c['start']['timestamp']['timesecs']+p['omit_s'] for c in receivers]
    lower,upper = max(bases)+1,min(bases)+p['duration_s']-1
    common_rates,common_seconds = [],[]
    for c,base in zip(receivers,bases):
        intervals = [i['sum'] for i in c['intervals'] if not i['sum'].get('omitted',False)
                     and base+i['sum']['start'] >= lower and base+i['sum']['end'] <= upper]
        seconds = sum(i['seconds'] for i in intervals)
        if not seconds:
            raise RuntimeError(f'{record["tag"]}: no common received interval')
        common_rates.append(sum(i['bytes'] for i in intervals)*8/seconds/1e6)
        common_seconds.append(seconds)
    row.update(common_received_mbps=sum(common_rates),common_peer_mbps=json.dumps(common_rates),
               common_min_peer_mbps=min(common_rates),common_max_peer_mbps=max(common_rates),
               common_jain_fairness=sum(common_rates)**2/(len(common_rates)*sum(x*x for x in common_rates)),
               common_seconds_min=min(common_seconds),common_seconds_max=max(common_seconds),
               common_received_pps=sum(common_rates)*1e6/(p['udp_payload_bytes']*8) if packets else None)
    if not p['underlay']:
        def transfers(snapshot):
            d = snapshot['b']['peers']['k04-pop']
            if isinstance(d,list):
                return {x['public_key']:(x['rx_bytes'],x['tx_bytes']) for x in d[0]['peers']}
            return {line.split()[0]:tuple(map(int,line.split()[1:])) for line in d['transfer'].splitlines()}
        before, after = transfers(record['before']), transfers(record['after'])
        deltas = {k:[a-b for a,b in zip(v,before[k])] for k,v in after.items()}
        # RX for A->B, TX for B->A; every public key must independently carry data.
        index = 1 if p['reverse'] else 0
        row['active_peers'] = sum(v[index]>10000 for v in deltas.values())
        row['pop_peer_rx_tx_deltas'] = json.dumps(deltas,sort_keys=True)
    else:
        row['active_peers'] = None
        row['pop_peer_rx_tx_deltas'] = None
    for host in ('a','b'):
        c = cpu(record,host)
        row.update({host+'_'+k:v for k,v in c.items()})
        goodput = sum(common_rates) if p['count']>1 else sum(mbps)
        row[host+'_busy_cores_per_gbps'] = c['busy_cores'] / (goodput/1000)
        match = re.search(r'= ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+) ms', record['latency'][host])
        for i,k in enumerate(('min','avg','max','mdev')):
            row[host+'_rtt_'+k+'_ms'] = float(match.group(i+1)) if match else None
        match = re.search(r'([\d.]+)% packet loss', record['latency'][host])
        row[host+'_ping_loss_pct'] = float(match.group(1)) if match else None
        before = record['before'][host]['host_links'][0]['stats64']
        after = record['after'][host]['host_links'][0]['stats64']
        elapsed = record['after'][host]['time'] - record['before'][host]['time']
        for direction in ('rx','tx'):
            for k in ('bytes','packets','dropped','errors'):
                row[f'{host}_nic_{direction}_{k}_delta'] = after[direction][k]-before[direction][k]
            row[f'{host}_nic_{direction}_pps'] = row[f'{host}_nic_{direction}_packets_delta']/elapsed
        for direction in ('rx','tx'):
            for k in ('bytes','packets','dropped','errors'):
                def total(snapshot):
                    return sum(v[0]['stats64'][direction][k] for v in snapshot['namespaces'].values())
                row[f'{host}_tunnel_{direction}_{k}_delta'] = (total(record['after'][host])-total(record['before'][host])) if not p['underlay'] else None
        def udp_stats(text):
            lines = [x.split()[1:] for x in text.splitlines() if x.startswith('Udp:')]
            return dict(zip(lines[0],map(int,lines[1]))) if lines else {}
        for location in ('host','tunnel'):
            def snmp(snapshot):
                if location == 'host':
                    return udp_stats(snapshot.get('host_snmp',''))
                if not snapshot.get('namespace_snmp'):
                    return {}
                values = [udp_stats(v) for v in snapshot.get('namespace_snmp',{}).values()]
                return {k:sum(v.get(k,0) for v in values) for k in ('RcvbufErrors','SndbufErrors','InErrors')}
            b,a = snmp(record['before'][host]),snmp(record['after'][host])
            for k in ('RcvbufErrors','SndbufErrors','InErrors'):
                row[f'{host}_{location}_udp_{k}_delta'] = a[k]-b[k] if k in a and k in b else None
    return row


def main():
    rows,failures = [],[]
    for path in sorted([*OUT.rglob('*.json'),*OUT.rglob('*.json.gz')]):
        data = read(path)
        if isinstance(data,dict) and 'clients' in data:
            errors = [{'peer_index':i,'error':c.get('error','missing receiver summary')} for i,c in enumerate(data['clients'])
                      if c.get('error') or 'sum_received' not in c.get('end',{})]
            if errors:
                failures.append({'file':str(path.relative_to(OUT)),'tag':data['tag'],
                                 'classification':'INVALID / ENVIRONMENT_LIMITED',
                                 'included_in_valid_throughput':False,'errors':errors})
                print(f'FAILED (excluded from valid throughput): {path.name}: {errors}')
                continue
            rows.append(summarize(data))
    (OUT/'failed-measurements.json').write_text(json.dumps(failures,indent=2)+'\n')
    if rows:
        with (OUT/'measurements.csv').open('w') as f:
            w = csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
            w.writeheader(); w.writerows(rows)
        (OUT/'measurements.json').write_text(json.dumps(rows,indent=2)+'\n')
        for row in rows:
            print(f'{row["tag"]}: {row["received_mbps"]:.2f} Mbps, '
                  f'POP CPU {row["b_busy_pct"]:.2f}%, UDP loss {row["udp_loss_pct"]}')


if __name__ == '__main__':
    main()
