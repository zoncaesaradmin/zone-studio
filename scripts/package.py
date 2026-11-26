#!/usr/bin/env python3
"""Create a portable source package without secrets, databases or backups."""
from pathlib import Path
import argparse
import io
import tarfile
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from profile import PACKAGE_ROOT, components_for, manifest_json

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('output', help='Output .tar.gz path')
p.add_argument('--profile', default='standalone', help='Release profile')
p.add_argument('--component', action='append', dest='components', help='Profile component; may be repeated')
a = p.parse_args()
root = Path(__file__).resolve().parent.parent
output = Path(a.output).resolve()
output.parent.mkdir(parents=True, exist_ok=True)
if output.exists():
    raise SystemExit('Output already exists; refusing to overwrite it.')
try:
    components = a.components or components_for(a.profile)
    manifest = manifest_json(a.profile, components)
except ValueError as error:
    raise SystemExit(str(error)) from error

def package_filter(info):
    parts = Path(info.name).parts
    if 'node_modules' in parts or '__pycache__' in parts or info.name.endswith('.pyc'):
        return None
    if Path(info.name).name in {
        'install.sh', 'install-k3s.sh', 'uninstall.sh', 'run-deploy-from-devhost.sh'
    }:
        info.mode |= 0o111
    return info

with tarfile.open(output, 'x:gz') as tar:
    for name in ('auth', 'package.json', 'package-lock.json', 'index.html', 'src', 'database', 'deploy/k3s', 'tests', 'config', 'README.md', 'DEPLOYMENT.md'):
        tar.add(root / name, arcname=PACKAGE_ROOT + '/' + name, filter=package_filter)
    script_names = (
        'config_query.py', 'deploy-remote.py', 'install.sh', 'install-k3s.sh',
        'build-publish-remote.py', 'package.py', 'profile.py', 'run-deploy-from-devhost.py',
        'run-deploy-from-devhost.sh', 'uninstall.sh',
    )
    for name in script_names:
        tar.add(root / 'scripts' / name, arcname=PACKAGE_ROOT + '/scripts/' + name)
    info = tarfile.TarInfo(PACKAGE_ROOT + '/package-manifest.json')
    info.mode = 0o644
    info.size = len(manifest)
    tar.addfile(info, io.BytesIO(manifest))
print('Created', output)
