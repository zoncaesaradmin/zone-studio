#!/usr/bin/env python3
"""Package this checkout and install geo-zone over SSH."""
import argparse
import io
from pathlib import Path
import shlex
import subprocess
import tarfile
import tempfile

from profile import PACKAGE_ROOT, components_for, manifest_json

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('host', help='SSH destination, e.g. user@192.168.1.153')
parser.add_argument('--identity', help='SSH private key, e.g. an EC2 .pem file')
parser.add_argument('--package', help='Prepared source package created by scripts/package.py')
parser.add_argument('--origin', required=True, help='HTTPS browser origin served by Traefik')
parser.add_argument('--tls-cert', help='Local PEM certificate chain to transfer privately')
parser.add_argument('--tls-key', help='Local PEM private key to transfer privately')
parser.add_argument('--session-gateway-image', required=True, help='Immutable registry image reference')
parser.add_argument('--registry-host', required=True, help='Registry host used by the target K3s runtime')
parser.add_argument('--registry-credentials', help='Local file containing registry username/token for temporary transfer')
a = parser.parse_args()
if a.host.startswith('-') or not a.host or any(c.isspace() for c in a.host):
    parser.error('invalid SSH destination')
if bool(a.tls_cert) != bool(a.tls_key):
    parser.error('--tls-cert and --tls-key must be supplied together')
if not a.session_gateway_image or '@sha256:' not in a.session_gateway_image:
    parser.error('--session-gateway-image must include an immutable @sha256 digest')
if not a.registry_host or '/' in a.registry_host or '://' in a.registry_host:
    parser.error('--registry-host must be a host, not a URL or repository path')
if a.registry_credentials and not Path(a.registry_credentials).is_file():
    parser.error(f'registry credentials not found: {a.registry_credentials}')
root = Path(__file__).resolve().parent.parent
package = Path(a.package).resolve() if a.package else None
if package and not package.is_file():
    parser.error(f'package not found: {package}')
ssh = ['ssh', '-o', 'BatchMode=yes'] + (['-i', a.identity] if a.identity else []) + [a.host]
ssh_tty = ['ssh', '-tt', '-o', 'BatchMode=yes'] + (['-i', a.identity] if a.identity else []) + [a.host]

def package_filter(info):
    parts = Path(info.name).parts
    if 'node_modules' in parts or '__pycache__' in parts or info.name.endswith('.pyc'):
        return None
    if Path(info.name).name in {
        'install.sh', 'install-k3s.sh', 'uninstall.sh', 'run-deploy-from-devhost.sh'
    }:
        info.mode |= 0o111
    return info

stage = subprocess.check_output(ssh + ['umask 077; mktemp -d "${TMPDIR:-/tmp}/geo-zone-install.XXXXXXXX"'], text=True).strip()
if not stage.startswith('/tmp/geo-zone-install.') and '/geo-zone-install.' not in stage:
    raise SystemExit('Unexpected remote temporary directory')
try:
    with tempfile.TemporaryFile() as archive:
        with tarfile.open(fileobj=archive, mode='w:gz') as tar:
            if package:
                with tarfile.open(package, mode='r:gz') as source_tar:
                    package_names = source_tar.getnames()
                    manifest_name = PACKAGE_ROOT + '/package-manifest.json'
                    if manifest_name not in package_names:
                        raise SystemExit(f'package is missing {manifest_name}')
                    for member in source_tar.getmembers():
                        if member.name == PACKAGE_ROOT or not member.name.startswith(PACKAGE_ROOT + '/'):
                            continue
                        source_name = member.name
                        payload = source_tar.extractfile(member) if member.isfile() else None
                        member.name = source_name.removeprefix(PACKAGE_ROOT + '/')
                        tar.addfile(member, payload)
            else:
                for name in ('auth', 'package.json', 'package-lock.json', 'index.html', 'src', 'database', 'deploy/k3s', 'tests', 'config', 'README.md', 'DEPLOYMENT.md'):
                    tar.add(root / name, arcname=name, filter=package_filter)
                script_names = (
                    'config_query.py', 'deploy-remote.py', 'install.sh', 'install-k3s.sh',
                    'build-publish-remote.py', 'package.py', 'profile.py', 'run-deploy-from-devhost.py',
                    'run-deploy-from-devhost.sh', 'uninstall.sh',
                )
                for name in script_names:
                    tar.add(root / 'scripts' / name, arcname='scripts/' + name)
                manifest = manifest_json('standalone', components_for('standalone'))
                info = tarfile.TarInfo('package-manifest.json')
                info.mode = 0o644
                info.size = len(manifest)
                tar.addfile(info, io.BytesIO(manifest))
            for local, remote in ((a.tls_cert, 'input.crt'), (a.tls_key, 'input.key'),
                                  (a.registry_credentials, 'registry.env')):
                if local:
                    data = Path(local).read_bytes()
                    info = tarfile.TarInfo(remote)
                    info.size, info.mode = len(data), 0o600
                    tar.addfile(info, io.BytesIO(data))
        archive.seek(0)
        subprocess.run(ssh + ['tar -xz -C ' + shlex.quote(stage)], stdin=archive, check=True)
    args = ['sh', stage + '/scripts/install.sh', '--origin', a.origin,
            '--session-gateway-image', a.session_gateway_image,
            '--registry-host', a.registry_host]
    if a.tls_cert:
        args += ['--tls-cert', stage + '/input.crt', '--tls-key', stage + '/input.key']
    if a.registry_credentials:
        args += ['--registry-credentials-file', stage + '/registry.env']
    # The installer may need an interactive sudo password on a fresh Ubuntu
    # host. Allocate a tty so the user can answer that prompt without putting
    # the password in the config file or command line.
    result = subprocess.run(ssh_tty + [' '.join(shlex.quote(arg) for arg in args)])
    if result.returncode:
        raise SystemExit('Remote installation failed; see the server message above.')
    subprocess.run(
        ssh_tty + ['sudo k3s kubectl -n geo-zone get pods -o wide'],
        check=True,
    )
finally:
    subprocess.run(ssh + ['rm -rf -- ' + shlex.quote(stage)], check=False)
