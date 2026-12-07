#!/usr/bin/env python3
"""Static acceptance of the real Kbuild artifact; never loads a module."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from prepare import ROOT, check_sources, stage
from source_selector import select


def run(*args):
    return subprocess.check_output(args, text=True).strip()


def require(condition, message):
    if not condition:
        raise SystemExit('FAIL: ' + message)


def main():
    kdir = Path(sys.argv[1]).resolve()
    baseline = select(kdir)
    UPSTREAM = ROOT / baseline["upstream"]
    sources = check_sources(baseline)
    print(f'PASS: {len(sources)} pristine source/license files match SHA256 manifest')
    built = ROOT / 'build/module'
    module = built / 'trisense.ko'
    import json
    require(json.loads((built / 'SOURCE_SELECTION.json').read_text()) == baseline, 'wrong staged source selection')
    require(module.is_file(), 'missing trisense.ko; run make build first')
    with tempfile.TemporaryDirectory(prefix='trisense-verify-') as tmp:
        expected = Path(tmp) / 'module'
        stage(expected, baseline)
        for path in expected.rglob('*'):
            if path.is_file():
                actual = built / path.relative_to(expected)
                require(actual.is_file() and actual.read_bytes() == path.read_bytes(),
                        f'build source differs: {actual}')
        changed = []
        for path in expected.rglob('*'):
            if not path.is_file():
                continue
            name = str(path.relative_to(expected))
            original = (UPSTREAM / name if name.startswith('include/') else
                        UPSTREAM / 'drivers/net/wireguard' / name)
            if original.read_bytes() != path.read_bytes():
                changed.append(name)
        allowed = {'Makefile', 'main.c', 'include/uapi/linux/wireguard.h',
                   'peer.c', 'allowedips.c', 'ratelimiter.c'}
        require(set(changed) == allowed, f'unexpected patch scope: {changed}')
    print('PASS: applied patch matches build sources; all other upstream files unchanged')

    info = lambda field: run('modinfo', '-F', field, str(module))
    require(info('name') == 'trisense', 'wrong module name')
    require(info('license') == 'GPL v2', 'upstream license missing')
    require('Jason A. Donenfeld' in info('author'), 'upstream author missing')
    require(info('description') == 'TRISENSE Kernel Access', 'wrong description')
    aliases = set(info('alias').splitlines())
    require(aliases == {'rtnl-link-trisense', 'net-pf-16-proto-16-family-trisense'},
            f'wrong registration aliases: {aliases}')
    release = re.search(r'#define UTS_RELEASE "([^"]+)"',
                        (kdir / 'include/generated/utsrelease.h').read_text()).group(1)
    vermagic = info('vermagic')
    require(vermagic.split()[0] == release, 'vermagic release differs from target')
    native = subprocess.run(['modinfo', '-k', release, '-F', 'vermagic', 'wireguard'],
                            capture_output=True, text=True)
    if native.returncode == 0:
        require(vermagic == native.stdout.strip(), 'vermagic differs from native module')
        print('PASS: full vermagic matches native WireGuard for target kernel')
    else:
        print('PASS: vermagic release matches KDIR (native module unavailable for full comparison)')
    elf = run('readelf', '-h', str(module))
    require(re.search(r'Type:\s+REL', elf), 'artifact is not a relocatable ELF module')
    symbols = run('nm', '-a', str(module))
    require(re.search(r'\blink_ops$', symbols, re.M) is not None, 'missing RTNL ops')
    require(re.search(r'\bgenl_family$', symbols, re.M) is not None, 'missing Netlink family')
    require(not re.search(r'\b__ksymtab_', symbols), 'unexpected module symbol exports')
    require(not (built / 'Module.symvers').read_text().strip(), 'unexpected exported symbols')
    commands = ['.main.o.cmd', '.device.o.cmd', '.netlink.o.cmd']
    if (UPSTREAM / 'drivers/net/wireguard/generated/netlink.c').is_file():
        commands.append('generated/.netlink.o.cmd')
    for name in commands:
        cmd = (built / name).read_text()
        require(re.search(r'-include (?:\S*/)?include/uapi/linux/wireguard\.h', cmd),
                f'local renamed UAPI header was not used: {name}')
        require('KBUILD_MODNAME=\'"trisense"\'' in cmd,
                f'wrong compiled KBUILD_MODNAME: {name}')
    require('trisense' in run('readelf', '-p', '.data..ro_after_init', str(module)),
            'compiled Generic Netlink family name missing')
    strings = run('strings', '-a', str(module))
    for name in ['wg_peer', 'allowedips_node', 'ratelimiter_entry']:
        require('trisense_' + name in strings, f'compiled slab cache name missing: {name}')
    exports = {line.split()[1] for line in (kdir / 'Module.symvers').read_text().splitlines()}
    imported = {line.split()[-1] for line in run('nm', '-u', str(module)).splitlines()}
    require(imported <= exports, f'unexported kernel symbols: {sorted(imported - exports)}')
    print(f'PASS: real ELF trisense.ko; {len(imported)} imported symbols exported by target')
    print(f'MODULE_NAME={info("name")}\nRTNL_LINK_TYPE=trisense\nNETLINK_FAMILY=trisense')
    print(f'VERMAGIC={vermagic}\nDEPENDENCIES={info("depends")}')
    print('MODULE_LOAD_STATUS=BLOCKED / NOT RUN (static verification only)')
    print('NATIVE_COEXISTENCE=BLOCKED / NOT RUN (requires runtime acceptance)')
    print('Static acceptance: PASS')


if __name__ == '__main__':
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(f'FAIL: {error}')
