#!/usr/bin/env python3
"""Debhelper install staging; no host installation or network changes."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path.cwd()
VERSION = (ROOT / 'VERSION').read_text().strip()


def copy(name, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if (ROOT / name).is_dir():
        shutil.copytree(ROOT / name, destination)
    else:
        shutil.copy2(ROOT / name, destination)


for package in sys.argv[1:]:
    prefix = ROOT / 'debian' / package
    doc = prefix / 'usr/share/doc' / package
    doc.mkdir(parents=True, exist_ok=True)
    for name in ('BUILD_INFO.json', 'VERSION', 'GIT_COMMIT'):
        copy(name, doc / name)
    copy('packaging/README.md', doc / 'README.md')
    if package == 'trisense-kernel-dkms':
        src = prefix / 'usr/src' / f'trisense-{VERSION}'
        for name in ('kernel', 'scripts/prepare.py', 'scripts/source_selector.py', 'COPYING', 'UPSTREAM_VERSION',
                     'VERSION', 'GIT_COMMIT', 'BUILD_INFO.json', 'docs/UPSTREAM.md',
                     'docs/KERNEL_SUPPORT.md'):
            copy(name, src / name)
        copy('packaging/module.Makefile', src / 'Makefile')
        copy('packaging/package_guard.py', prefix / 'usr/lib/trisense/package_guard.py')
        copy('kernel/upstream/LICENSES/preferred/GPL-2.0', doc / 'copyright')
    else:
        copy('trisense-ctl', prefix / 'usr/bin/trisense-ctl')
        copy('cmd/README.md', doc / 'CLI.md')
        copy('docs/SDK_UPSTREAM.md', doc / 'SDK_UPSTREAM.md')
        goroot = Path(subprocess.check_output(['go', 'env', 'GOROOT'], text=True).strip())
        shutil.copy2(goroot / 'LICENSE', doc / 'Go-LICENSE')
        for name in ('cmd/LICENSE', 'sdk/LICENSE', 'sdk/LICENSE.wgctrl'):
            copy(name, doc / 'licenses' / name.replace('/', '-'))
        # Preserve licenses of all linked Go dependencies, with fixed versions.
        linked = subprocess.check_output(['go', 'list', '-deps', '-f',
            '{{with .Module}}{{if not .Main}}{{.Path}}{{end}}{{end}}', './cmd/trisense-ctl'], text=True)
        modules = sorted(set(linked.split()))
        raw = subprocess.check_output(['go', 'list', '-m', '-json', *modules], text=True)
        decoder = json.JSONDecoder()
        dependencies = []
        while raw.strip():
            module, end = decoder.raw_decode(raw.lstrip())
            raw = raw.lstrip()[end:]
            if module.get('Main') or 'Replace' in module:
                continue
            directory = Path(module['Dir'])
            target = doc / 'licenses' / module['Path']
            target.mkdir(parents=True, exist_ok=True)
            licenses = [p for p in directory.iterdir() if p.is_file() and
                        p.name.upper().startswith(('LICENSE', 'COPYING', 'NOTICE'))]
            if not licenses:
                raise SystemExit(f'missing dependency license: {module["Path"]}')
            for path in licenses:
                shutil.copy2(path, target / path.name)
            dependencies.append({'module': module['Path'], 'version': module['Version']})
        (doc / 'GO_DEPENDENCIES.json').write_text(json.dumps(dependencies, indent=2) + '\n')
        (doc / 'copyright').write_text(
            'TRISENSE CLI and SDK: MIT. wgctrl-go: MIT, Copyright Matt Layher.\n'
            'Complete original notices are in licenses/; fixed module versions in GO_DEPENDENCIES.json.\n')
