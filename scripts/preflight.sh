#!/usr/bin/env bash
set -euo pipefail
kdir=${1:-/lib/modules/$(uname -r)/build}
printf 'Repository: %s\nRunning kernel: %s\nArchitecture: %s\n' "$(pwd -P)" "$(uname -r)" "$(uname -m)"
cat /etc/os-release
printf '\nBuild tools:\n'
for tool in gcc make python3 patch modinfo nm readelf strings sha256sum rg; do
    command -v "$tool" || { echo "BLOCKED: missing $tool" >&2; exit 1; }
done
gcc --version | sed -n '1p'
make --version | sed -n '1p'
if command -v go >/dev/null; then go version; else echo 'Go: absent (not needed for K01)'; fi
for file in Makefile Module.symvers include/generated/utsrelease.h include/generated/autoconf.h; do
    test -s "$kdir/$file" || { echo "BLOCKED: missing $kdir/$file" >&2; exit 1; }
done
printf '\nKDIR: %s\n' "$(realpath "$kdir")"
cat "$kdir/include/generated/utsrelease.h"
test -f "$kdir/scripts/Makefile.build" || { echo 'BLOCKED: Kbuild missing' >&2; exit 1; }
printf '\nRelevant target configuration:\n'
rg 'CONFIG_(WIREGUARD|NET_UDP_TUNNEL|DST_CACHE|CRYPTO_LIB_.*|MODULES|MODVERSIONS|MODULE_SIG.*|SECURITY_LOCKDOWN_LSM|LOCK_DOWN_KERNEL_FORCE.*) ' "$kdir/include/generated/autoconf.h" || true
printf '\nPrivileges (no elevation attempted):\n'
id
rg '^(Cap|Seccomp)' /proc/self/status
printf 'modules_disabled: '; cat /proc/sys/kernel/modules_disabled
printf 'lockdown: '; cat /sys/kernel/security/lockdown 2>/dev/null || echo 'unavailable'
if test -d /sys/firmware/efi; then
    if command -v mokutil >/dev/null; then mokutil --sb-state || true; else echo 'Secure Boot: UNKNOWN (mokutil missing)'; fi
else
    echo 'Secure Boot: EFI interface absent; firmware state unavailable (legacy boot observed)'
fi
if command -v systemd-detect-virt >/dev/null; then
    printf 'Virtualization: '; systemd-detect-virt || true
    printf 'Container: '; systemd-detect-virt --container || true
fi
printf '\nNative WireGuard metadata for running kernel (read only):\n'
modinfo -F filename wireguard 2>/dev/null || true
modinfo -F depends wireguard 2>/dev/null || true
if test -d /sys/module/wireguard; then echo 'Native WireGuard: loaded'; else echo 'Native WireGuard: not loaded'; fi
python3 - <<'PY'
from pathlib import Path
s = dict(line.split(':', 1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
caps = int(s['CapEff'].strip(), 16)
for name, bit in [('CAP_SYS_MODULE', 16), ('CAP_NET_ADMIN', 12)]:
    print(f'{name}: {bool(caps & (1 << bit))}')
if not caps & (1 << 16) or not caps & (1 << 12):
    print('Runtime acceptance: BLOCKED (required effective capabilities absent)')
else:
    print('Runtime acceptance: NOT RUN; separate authorized VM required')
PY
python3 scripts/source_selector.py --kdir "$kdir"
echo 'Preflight: PASS (build prerequisites only; no module/network changes)'
