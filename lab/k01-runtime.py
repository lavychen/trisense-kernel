#!/usr/bin/env python3
"""Explicitly invoked K01 VM acceptance; never called by make targets.

Run only on the authorized test VM. No keys, addresses, routes or link-up
operations are used. Preserve pre-existing modules and network interfaces.
The caller captures stdout/stderr; this script never installs the module.
"""

import glob
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import socket
import struct
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / 'build/module/trisense.ko'
FIELDS = (
    'MODULE_LOAD_STATUS', 'RTNL_LINK_TYPE_STATUS', 'NETLINK_FAMILY_STATUS',
    'DEVICE_LIFECYCLE_STATUS', 'NATIVE_COEXISTENCE', 'MODULE_UNLOAD_STATUS',
    'MODULE_RELOAD_STATUS', 'KERNEL_HEALTH', 'RESOURCE_CLEANUP',
)
RESULT = dict.fromkeys(FIELDS, 'BLOCKED / NOT RUN')
OWNED_LINKS = set()
MODULES_TO_CLEAN = ('trisense', 'wireguard', 'libcurve25519',
                    'ip6_udp_tunnel', 'udp_tunnel')


def log(message):
    print(message, flush=True)


def run(*argv, quiet=False):
    log('$ ' + ' '.join(map(str, argv)))
    result = subprocess.run(list(map(str, argv)), capture_output=True, text=True,
                            timeout=30)
    if result.stdout and not quiet:
        log(result.stdout.rstrip())
    if result.stderr:
        log(result.stderr.rstrip())
    if result.returncode:
        raise RuntimeError(f'{argv[0]} exited {result.returncode}')
    return result.stdout


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def modules():
    return {line.split()[0] for line in Path('/proc/modules').read_text().splitlines()}


def links():
    current = json.loads(run('ip', '-j', '-d', 'link', 'show', quiet=True))
    log('LINKS=' + json.dumps(stable_links(current), sort_keys=True))
    return current


def kernel_log(label):
    data = run('dmesg', '--raw', quiet=True)
    destination = ROOT / 'build/k01-runtime' / f'dmesg-{label}.log'
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(data)
    log(f'KERNEL_LOG_{label.upper()}={destination} SHA256=' +
        hashlib.sha256(data.encode()).hexdigest())
    return data.splitlines()


def slab_references():
    """Canonical merged-cache reference counts, not persistent sysfs aliases."""
    current = {}
    for name in glob.glob('/sys/kernel/slab/:*'):
        path = Path(name) / 'aliases'
        try:
            current[str(Path(name).resolve())] = int(path.read_text())
        except FileNotFoundError:
            pass  # An unrelated cache can disappear while being enumerated.
    return current


def check_slab_cleanup(baseline):
    for name in sorted(glob.glob('/sys/kernel/slab/trisense*')):
        alias = Path(name)
        require(alias.is_symlink(), f'live private slab cache remains: {name}')
        target = str(alias.resolve())
        record = {'alias': name, 'target': target, 'target_exists': alias.exists()}
        if alias.exists():
            refs = int((alias / 'aliases').read_text())
            record.update(baseline_references=baseline.get(target), final_references=refs)
            require(target in baseline and refs == baseline[target],
                    f'new live slab cache or changed references: {name}: {record}')
        # SLUB deliberately retains aliases, including dangling links. See
        # mm/slub.c sysfs_slab_alias(): "If we have a leftover link then remove it."
        log('SLUB_ALIAS_METADATA=' + json.dumps(record, sort_keys=True))


def stable_links(items):
    keys = ('ifindex', 'ifname', 'flags', 'mtu', 'address', 'master', 'link_index')
    return {item['ifname']: {key: item.get(key) for key in keys} |
            {'kind': item.get('linkinfo', {}).get('info_kind')} for item in items}


def families():
    """Query the kernel's Generic Netlink controller, without external packages."""
    output = {}
    sequence = 1
    # nlmsghdr + genlmsghdr; GENL_ID_CTRL, REQUEST|DUMP, GETFAMILY, version 2.
    request = struct.pack('=IHHII', 20, 0x10, 0x301, sequence, 0)
    request += struct.pack('=BBH', 3, 2, 0)
    with socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, 16) as sock:
        sock.settimeout(5)
        sock.bind((0, 0))
        sock.sendto(request, (0, 0))
        while True:
            data, _, flags, sender = sock.recvmsg(1024 * 1024)
            require(not flags & socket.MSG_TRUNC, 'truncated Generic Netlink reply')
            require(sender[0] == 0, 'Generic Netlink reply is not from the kernel')
            offset = 0
            while offset + 16 <= len(data):
                length, kind, msg_flags, seq, _ = struct.unpack_from('=IHHII', data, offset)
                require(length >= 16 and offset + length <= len(data), 'bad netlink length')
                body = data[offset + 16:offset + length]
                offset += (length + 3) & ~3
                require(seq == sequence and not msg_flags & 0x10, 'interrupted netlink dump')
                if kind == 3:
                    if len(body) >= 4:
                        require(struct.unpack_from('=i', body)[0] == 0, 'netlink dump error')
                    return output
                if kind == 2:
                    require(struct.unpack_from('=i', body)[0] == 0, 'netlink error')
                    continue
                require(kind == 0x10 and len(body) >= 4, 'bad controller reply')
                attrs = {}
                pos = 4
                while pos + 4 <= len(body):
                    size, attr_type = struct.unpack_from('=HH', body, pos)
                    require(size >= 4 and pos + size <= len(body), 'bad controller attribute')
                    attrs[attr_type & 0x3fff] = body[pos + 4:pos + size]
                    pos += (size + 3) & ~3
                if all(key in attrs for key in (1, 2, 3)):
                    name = attrs[2].rstrip(b'\0').decode()
                    output[name] = {'id': struct.unpack('=H', attrs[1])[0],
                                    'version': struct.unpack('=I', attrs[3])[0]}


def show_families():
    current = families()
    log('GENERIC_NETLINK=' + json.dumps(current, sort_keys=True))
    return current


def add_link(name, kind):
    run('ip', 'link', 'add', name, 'type', kind)
    OWNED_LINKS.add(name)
    found = next((item for item in links() if item['ifname'] == name), None)
    require(found and found.get('linkinfo', {}).get('info_kind') == kind,
            f'{name}: wrong or missing RTNL kind')


def delete_link(name):
    run('ip', 'link', 'del', name)
    OWNED_LINKS.remove(name)
    require(name not in stable_links(links()), f'{name}: device remains')


def check_unloaded():
    require('trisense' not in modules(), 'trisense module remains')
    require('trisense' not in show_families(), 'trisense family remains')


def kernel_delta(before, after):
    # A retained tail anchors the exact baseline; do not silently accept log loss.
    anchor = before[-min(16, len(before)):]
    require(anchor, 'empty baseline kernel log')
    for pos in range(len(after) - len(anchor), -1, -1):
        if after[pos:pos + len(anchor)] == anchor:
            return after[pos + len(anchor):]
    raise RuntimeError('kernel log baseline lost (ring buffer rollover or clear)')


def main():
    log('K01_RUNTIME_DATE=' + datetime.now(ZoneInfo('Asia/Shanghai')).isoformat())
    log('MODULE=' + str(MODULE))
    if os.geteuid() != 0:
        log('BLOCKED: root authentication is required; no mutations attempted')
        return 2

    baseline_modules = None
    baseline_links = None
    baseline_families = None
    baseline_log = None
    baseline_taint = None
    baseline_slab = None
    mutation_started = False
    stage = 'MODULE_LOAD_STATUS'
    success = False
    try:
        require(MODULE.is_file(), 'existing module artifact is missing')
        baseline_modules = modules()
        baseline_links = stable_links(links())
        baseline_families = show_families()
        baseline_log = kernel_log('before')
        baseline_taint = int(Path('/proc/sys/kernel/tainted').read_text())
        baseline_slab = slab_references()
        log('BASELINE_MODULES=' + json.dumps(sorted(baseline_modules)))
        log('BASELINE_TAINT=' + str(baseline_taint))
        require('trisense' not in baseline_modules and 'trisense' not in baseline_families,
                'pre-existing trisense resource; refusing to change it')
        require(not {'tri-sec0', 'wg-k01'} & baseline_links.keys(),
                'reserved test device name already exists; refusing to change it')
        check_slab_cleanup(baseline_slab)

        mutation_started = True
        run('modprobe', 'wireguard')
        run('modprobe', '-a', 'udp_tunnel', 'ip6_udp_tunnel', 'libcurve25519')
        run('insmod', MODULE)
        require({'trisense', 'wireguard'} <= modules(), 'module load not visible')
        RESULT[stage] = 'PASS'

        stage = 'RTNL_LINK_TYPE_STATUS'
        add_link('tri-sec0', 'trisense')
        RESULT[stage] = 'PASS'

        stage = 'NETLINK_FAMILY_STATUS'
        current = show_families()
        require(current.get('trisense', {}).get('version') == 1, 'trisense family/version')
        RESULT[stage] = 'PASS'

        stage = 'NATIVE_COEXISTENCE'
        add_link('wg-k01', 'wireguard')
        current = show_families()
        require(current.get('wireguard', {}).get('version') == 1, 'wireguard family/version')
        require(current['trisense']['id'] != current['wireguard']['id'], 'family ID collision')
        require({'trisense', 'wireguard'} <= modules(), 'coexisting modules missing')
        RESULT[stage] = 'PASS'

        stage = 'DEVICE_LIFECYCLE_STATUS'
        delete_link('tri-sec0')
        delete_link('wg-k01')
        RESULT[stage] = 'PASS'

        stage = 'MODULE_UNLOAD_STATUS'
        run('rmmod', 'trisense')
        check_unloaded()
        RESULT[stage] = 'PASS'

        stage = 'MODULE_RELOAD_STATUS'
        run('insmod', MODULE)
        require('trisense' in modules(), 'reloaded module missing')
        require(show_families().get('trisense', {}).get('version') == 1, 'reloaded family')
        add_link('tri-sec0', 'trisense')
        delete_link('tri-sec0')
        run('rmmod', 'trisense')
        check_unloaded()
        RESULT[stage] = 'PASS'
        success = True
    except (Exception, KeyboardInterrupt) as error:
        if mutation_started:
            RESULT[stage] = 'FAIL: ' + str(error)
        log('RUNTIME_ERROR=' + repr(error))
    finally:
        # A second interrupt must not skip cleanup. Never force module removal.
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        cleanup_errors = []
        if mutation_started:
            for name in sorted(OWNED_LINKS):
                try:
                    delete_link(name)
                except Exception as error:
                    cleanup_errors.append(str(error))
            for name in MODULES_TO_CLEAN:
                if name not in baseline_modules and name in modules():
                    try:
                        run('rmmod', name)
                    except Exception as error:
                        cleanup_errors.append(str(error))
            try:
                require(modules() == baseline_modules, 'module list differs from baseline')
                require(stable_links(links()) == baseline_links, 'interfaces differ from baseline')
                require(show_families() == baseline_families, 'families differ from baseline')
                check_slab_cleanup(baseline_slab)
                require(not OWNED_LINKS, 'owned device cleanup incomplete')
            except Exception as error:
                cleanup_errors.append(str(error))
            RESULT['RESOURCE_CLEANUP'] = ('FAIL: ' + '; '.join(cleanup_errors)
                                          if cleanup_errors else 'PASS')
            try:
                delta = kernel_delta(baseline_log, kernel_log('after'))
                log('KERNEL_LOG_DELTA_BEGIN\n' + '\n'.join(delta) + '\nKERNEL_LOG_DELTA_END')
                accepted = re.compile(
                    r'trisense: (?:loading out-of-tree module taints kernel\.?|'
                    r'module verification failed: signature and/or required key missing'
                    r' - tainting kernel)\s*$')
                anomalies = re.compile(
                    r'warning|\bBUG\b|Oops|panic|call trace|protection fault|'
                    r'use.after.free|out of memory|\bKASAN\b|\bUBSAN\b|\bKCSAN\b|'
                    r'lockdep|hung task|soft lockup|hard lockup|unable to handle|'
                    r'corrupt|refcount|RCU.*stall|error|fail', re.I)
                bad = [line for line in delta if not accepted.search(line) and anomalies.search(line)]
                require(not bad, 'kernel anomalies: ' + '\n'.join(bad))
                taint = int(Path('/proc/sys/kernel/tainted').read_text())
                log('FINAL_TAINT=' + str(taint))
                require(not (taint & ~baseline_taint & ~((1 << 12) | (1 << 13))),
                        'new taint bits other than out-of-tree/unsigned')
                RESULT['KERNEL_HEALTH'] = 'PASS'
            except Exception as error:
                RESULT['KERNEL_HEALTH'] = 'FAIL: ' + str(error)
        log('RUNTIME_RESULTS=' + json.dumps(RESULT, sort_keys=True, ensure_ascii=False))
        passed = success and all(value == 'PASS' for value in RESULT.values())
        log('K01_STATUS=' + ('PASS' if passed else 'BLOCKED / runtime acceptance incomplete'))
        log('K02_READY=' + ('YES' if passed else 'NO'))
    return 0 if passed else 1


if __name__ == '__main__':
    # Convert termination into an exception so owned resources are cleaned up.
    def terminate(signum, frame):
        raise KeyboardInterrupt(f'signal {signum}')

    signal.signal(signal.SIGTERM, terminate)
    sys.exit(main())
