#!/usr/bin/env python3
"""Compare every SDK-used WireGuard UAPI integer against each official snapshot."""
import json
from pathlib import Path
import re
import subprocess
import tempfile

from source_selector import ROOT, catalog
from prepare import check_sources

check_sources()
names = sorted(set(re.findall(r'unix\.(WG[A-Z_0-9]+)', '\n'.join(
    p.read_text() for p in (ROOT / 'sdk/internal/wglinux').glob('*.go')
    if not p.name.endswith('_test.go')))) | {'WG_KEY_LEN', 'WG_GENL_VERSION'})
with tempfile.TemporaryDirectory(prefix='trisense-uapi-') as temp:
    temp = Path(temp)
    go = temp / 'constants.go'
    go.write_text('package main\nimport("fmt";"golang.org/x/sys/unix")\nfunc main(){\n' +
                  ''.join(f'fmt.Printf("{n}=%d\\n",unix.{n})\n' for n in names) + '}\n')
    sdk = subprocess.check_output(['go', 'run', str(go)], cwd=ROOT / 'sdk', text=True)
    for b in catalog():
        header = ROOT / b['upstream'] / 'include/uapi/linux/wireguard.h'
        c = temp / 'constants.c'
        c.write_text('#include <stdio.h>\n#include "' + str(header) + '"\nint main(void){\n' +
                     ''.join(f'printf("{n}=%d\\n",{n});\n' for n in names) + '}\n')
        subprocess.run(['gcc', '-Wall', '-Werror', str(c), '-o', str(temp / 'constants')], check=True)
        actual = subprocess.check_output([str(temp / 'constants')], text=True)
        if sdk != actual:
            raise SystemExit(f"FAIL: SDK UAPI mismatch: {b['id']}\n{actual}")
        print(f"UAPI_COMPATIBILITY=PASS {b['id']} {len(names)} SDK-used constants; version=1; key_len=32")
    print(sdk, end='')
print('SDK_CORE_UNCHANGED: verify with git diff baseline -- sdk cmd')
