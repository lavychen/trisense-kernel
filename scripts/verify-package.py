#!/usr/bin/env python3
"""Inspect real packages without installing, loading or changing networking."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/packages'
spec = importlib.util.spec_from_file_location('lifecycle', ROOT / 'packaging/lifecycle.py')
lifecycle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lifecycle)
verified = lifecycle.checksums(OUT)
packages = sorted(OUT.glob('*.deb'))
if not packages:
    raise SystemExit('FAIL: no Debian packages')
for deb in packages:
    assert deb.name in verified
    name = subprocess.check_output(['dpkg-deb', '-f', str(deb), 'Package'], text=True).strip()
    version = subprocess.check_output(['dpkg-deb', '-f', str(deb), 'Version'], text=True).strip()
    assert name in lifecycle.PACKAGES
    with tempfile.TemporaryDirectory(prefix='trisense-verify-') as temp:
        tree = Path(temp)
        subprocess.run(['dpkg-deb', '-R', str(deb), temp], check=True)
        for path in tree.rglob('*'):
            if path.is_symlink():
                raise SystemExit(f'FAIL: unexpected symlink {path.relative_to(tree)}')
            if not path.is_file():
                continue
            relative = str(path.relative_to(tree))
            assert not re.search(r'(^|/)(\.git|__pycache__|secrets?)(/|$)', relative), relative
            assert path.suffix not in ('.key', '.pem', '.pyc', '.o', '.ko', '.log'), relative
            data = path.read_bytes()
            assert b'-----BEGIN PRIVATE KEY-----' not in data, relative
            assert str(ROOT).encode() not in data and b'/home/lavy/' not in data, relative
        doc = tree / 'usr/share/doc' / name
        info = json.loads((doc / 'BUILD_INFO.json').read_text())
        assert info['package_version'] == version
        assert (doc / 'VERSION').read_text().strip() == version
        if name == 'trisense-kernel-dkms':
            source = tree / 'usr/src' / f'trisense-{version}'
            for line in (source / 'kernel/SOURCES.sha256').read_text().splitlines():
                digest, filename = line.split('  ', 1)
                assert hashlib.sha256((source / 'kernel/upstream' / filename).read_bytes()).hexdigest() == digest
            subprocess.run(['python3', 'scripts/prepare.py'], cwd=source, check=True)
            config = (source / 'dkms.conf').read_text()
            assert f'PACKAGE_VERSION="{version}"' in config
            assert '${kernel_source_dir}' in config and 'AUTOINSTALL="yes"' in config
            assert '/updates/dkms' in config
            prerm = (tree / 'DEBIAN/prerm').read_text()
            assert prerm.index('package_guard.py') < prerm.index('dkms remove')
            assert '/usr/lib/dkms/common.postinst' in (tree / 'DEBIAN/postinst').read_text()
        else:
            result = subprocess.check_output([str(tree / 'usr/bin/trisense-ctl'), 'version'], text=True)
            assert result.startswith(f'trisense-ctl {version} ')
            assert (doc / 'licenses/sdk-LICENSE.wgctrl').is_file()
            assert len(json.loads((doc / 'GO_DEPENDENCIES.json').read_text())) > 0
    print(f'PACKAGE_VERIFY=PASS {deb.name}')
