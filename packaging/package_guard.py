#!/usr/bin/env python3
"""Read-only lifecycle guard, including process and named network namespaces."""
import json
from pathlib import Path
import subprocess
import sys


def interfaces():
    seen = set()
    found = []
    # Include namespaces with no processes but retained by a named mount.
    paths = [Path('/proc/self/ns/net'), *Path('/run/netns').glob('*'),
             *Path('/proc').glob('[0-9]*/ns/net')]
    for path in paths:
        try:
            inode = path.stat().st_ino
        except FileNotFoundError:
            continue
        if inode in seen:
            continue
        seen.add(inode)
        p = subprocess.run(['nsenter', f'--net={path}', 'ip', '-j', '-d', 'link', 'show',
                            'type', 'trisense'], capture_output=True, text=True)
        if p.returncode:
            if not path.exists():
                continue
            raise RuntimeError(f'cannot inspect network namespace {path}: {p.stderr.strip()}')
        for link in json.loads(p.stdout):
            if link.get('linkinfo', {}).get('info_kind') == 'trisense':
                found.append(f'{path}:{link["ifname"]}')
    return found


def loaded():
    return Path('/sys/module/trisense').exists()


def guard(action):
    active = interfaces()
    if active:
        raise RuntimeError('active trisense interfaces; maintenance window required: ' + ', '.join(active))
    if action in ('remove', 'purge', 'deconfigure') and loaded():
        raise RuntimeError('trisense is loaded; explicitly unload it in a maintenance window first')
    if loaded():
        print('trisense remains loaded: disk package update does not replace the running module; '
              'explicit reload or reboot required in a maintenance window.', flush=True)


if __name__ == '__main__':
    try:
        guard(sys.argv[1])
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'REFUSED: {exc}', file=sys.stderr)
        sys.exit(1)
