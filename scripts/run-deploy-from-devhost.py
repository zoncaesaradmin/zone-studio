#!/usr/bin/env python3
"""Build, package and install geo-zone from one workstation command."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlparse

from config_query import get, load, required
from profile import components_for


def fail(message):
    raise SystemExit(f"ERROR: {message}")


def path_value(value, label, must_exist=True):
    path = Path(os.path.expanduser(str(value))).resolve()
    if must_exist and not path.exists():
        fail(f"{label} does not exist: {path}")
    return path


def run(command, cwd=None, dry_run=False):
    shown = " ".join(shlex.quote(str(part)) for part in command)
    print(f"[geo-zone] {shown}", file=sys.stderr)
    if not dry_run:
        subprocess.run(command, cwd=cwd, check=True)


def run_capture(command, cwd=None):
    shown = " ".join(shlex.quote(str(part)) for part in command)
    print(f"[geo-zone] {shown}", file=sys.stderr)
    return subprocess.run(command, cwd=cwd, check=True, text=True, capture_output=True)


def env_value(config, path, default):
    return str(get(config, path, default))


def required_env(name):
    value = os.environ.get(name)
    if not value:
        fail(f"environment variable {name} is required for registry deployment")
    return value


def release_tag(source, artifact):
    try:
        commit = subprocess.check_output(
            ['git', 'rev-parse', '--short=12', 'HEAD'], cwd=source, text=True,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        commit = 'source'
    dirty = subprocess.run(
        ['git', 'diff', '--quiet', '--', '.'], cwd=source, check=False,
    ).returncode != 0 or subprocess.run(
        ['git', 'diff', '--cached', '--quiet', '--', '.'], cwd=source, check=False,
    ).returncode != 0
    if dirty:
        commit += '-' + hashlib.sha256(artifact.read_bytes()).hexdigest()[:12]
    return f'{commit}-amd64'


def validate_image_digests(source):
    for relative in ('auth/Containerfile', 'deploy/k3s/values.yaml'):
        path = source / relative
        text = path.read_text(encoding='utf-8')
        for digest in re.findall(r'@sha256:([0-9a-f]+)', text):
            if len(digest) != 64:
                fail(f'{relative} contains an invalid sha256 digest length: {len(digest)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, help='Single geo-zone deployment config')
    parser.add_argument('--dry-run', action='store_true', help='Validate and package locally without SSH or installation')
    args = parser.parse_args()

    config = load(path_value(args.config, 'deployment config'))
    # LAN defaults keep the operator config small. EC2 or another site can
    # override these two values when its registry is not the shared LAN one.
    build_host = get(config, 'build_host.alias', 'zonsys@192.168.1.151')
    registry_host = get(config, 'registry.host', '192.168.1.156')
    registry_repository = env_value(config, 'registry.repository', 'geo-zone')
    if '/' in registry_host or '://' in registry_host or not registry_host:
        fail('registry.host must be a host, not a URL or repository path')
    if not registry_repository or registry_repository.startswith('/'):
        fail('registry.repository must be non-empty')
    registry_tls_verify = str(get(config, 'registry.tls_verify', False)).lower()
    if registry_tls_verify not in ('true', 'false'):
        fail('registry.tls_verify must be true or false')
    registry_user_env = env_value(config, 'registry.username_env', 'DEV_REGISTRY_USER')
    registry_token_env = env_value(config, 'registry.token_env', 'DEV_REGISTRY_TOKEN')
    target = required(config, 'target_host.alias')
    # The command is part of this checkout. Keep the checkout path out of the
    # config file. Require the documented repository-root invocation.
    source = Path(__file__).resolve().parent.parent
    if Path.cwd().resolve() != source:
        fail(f'run this command from the geo-zone repository root: {source}')
    profile_name = 'standalone'
    components = components_for(profile_name)
    install = config
    origin = required(install, 'install.origin')
    tls_cert = get(install, 'install.tls_cert_file')
    tls_key = get(install, 'install.tls_key_file')
    if bool(tls_cert) != bool(tls_key):
        fail('install.tls_cert_file and install.tls_key_file must be supplied together')
    cert = path_value(tls_cert, 'install.tls_cert_file') if tls_cert else None
    key = path_value(tls_key, 'install.tls_key_file') if tls_key else None
    if not origin.startswith('https://'):
        fail('install.origin must be an HTTPS URL for the Traefik profile')
    if not cert:
        fail('HTTPS origin requires a public certificate and private key in install config')
    hostname = urlparse(origin).hostname
    if not hostname:
        fail('install.origin must contain a hostname')
    if not (source / 'scripts' / 'package.py').is_file():
        fail(f'cannot find the geo-zone repository at {source}')
    validate_image_digests(source)
    artifact_name = 'geo-zone.tar.gz'
    run_dir = Path(tempfile.mkdtemp(prefix='geo-zone-deploy-'))
    artifact = run_dir / artifact_name
    if artifact.exists():
        fail(f'refusing to overwrite package artifact: {artifact}')

    print(f"Target: {target}")
    print(f"Build host: {build_host}")
    print(f"Registry: {registry_host}/{registry_repository}")
    print(f"Profile: {profile_name}")
    print(f"Components: {', '.join(components)}")
    print(f"Source: {source}")
    print(f"Origin: {origin}")
    print(f"Package: {artifact}")
    if args.dry_run:
        print('Dry run: no SSH connection or remote installation will be performed.')
    if not shutil.which('helm'):
        fail('helm is required on the workstation for release validation')
    run(['npm', 'ci'], cwd=source, dry_run=args.dry_run)
    run(['npm', 'ci', '--ignore-scripts'], cwd=source / 'auth', dry_run=args.dry_run)
    run(['npm', 'run', 'build'], cwd=source, dry_run=args.dry_run)
    test_files = sorted(str(path.relative_to(source)) for path in (source / 'tests').glob('*.test.js'))
    if test_files:
        run(['node', '--test', *test_files], cwd=source, dry_run=args.dry_run)
    run(['helm', 'lint', str(source / 'deploy/k3s')], cwd=source, dry_run=args.dry_run)
    run(['helm', 'template', 'geo-zone', str(source / 'deploy/k3s')], cwd=source, dry_run=args.dry_run)
    if cert:
        run(['openssl', 'x509', '-in', str(cert), '-noout'], cwd=source, dry_run=args.dry_run)
        run(['openssl', 'pkey', '-in', str(key), '-noout'], cwd=source, dry_run=args.dry_run)
    package_command = [sys.executable, str(source / 'scripts' / 'package.py'), str(artifact), '--profile', profile_name]
    run(package_command, cwd=source, dry_run=args.dry_run)
    if args.dry_run:
        print('Configuration and local packaging checks passed.')
        return

    registry_user = required_env(registry_user_env)
    registry_token = required_env(registry_token_env)
    release = release_tag(source, artifact)
    build_command = [sys.executable, str(source / 'scripts' / 'build-publish-remote.py'), build_host,
                     '--package', str(artifact), '--registry-host', registry_host,
                     '--registry-repository', registry_repository, '--tag', release,
                     '--tls-verify', registry_tls_verify]
    build_result = run_capture(build_command, cwd=source)
    image_ref = next((line.split('=', 1)[1] for line in build_result.stdout.splitlines()
                      if line.startswith('GEO_ZONE_IMAGE_REF=')), None)
    image_digest = next((line.split('=', 1)[1] for line in build_result.stdout.splitlines()
                         if line.startswith('GEO_ZONE_IMAGE_DIGEST=')), None)
    if not image_ref or not image_digest or not re.fullmatch(r'sha256:[0-9a-fA-F]{64}', image_digest):
        fail('build host did not return a valid published image reference and digest')
    image_reference = f'{image_ref}@{image_digest}'
    registry_credentials = run_dir / 'registry.env'
    registry_credentials.write_text(
        f'username={registry_user}\n'
        f'token={registry_token}\n'
        f'tls_verify={registry_tls_verify}\n',
        encoding='utf-8',
    )
    registry_credentials.chmod(0o600)

    deploy = [sys.executable, str(source / 'scripts' / 'deploy-remote.py'), target,
              '--package', str(artifact), '--origin', origin,
              '--session-gateway-image', image_reference,
              '--registry-host', registry_host,
              '--registry-credentials', str(registry_credentials)]
    identity = get(config, 'target_host.identity_file')
    if identity:
        deploy += ['--identity', str(path_value(identity, 'target_host.identity_file'))]
    if cert:
        deploy += ['--tls-cert', str(cert), '--tls-key', str(key)]
    try:
        run(deploy, cwd=source)
    except subprocess.CalledProcessError as error:
        fail(f"remote installation failed with exit code {error.returncode}")
    finally:
        registry_credentials.unlink(missing_ok=True)
    report = run_dir / 'deployment-report.txt'
    report.write_text(
        f"target={target}\nprofile={profile_name}\ncomponents={','.join(components)}\n"
        f"origin={origin}\nbuild_host={build_host}\nregistry={registry_host}/{registry_repository}\n"
        f"image={image_reference}\npackage={artifact.name}\n"
        f"completed={time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n",
        encoding='utf-8',
    )
    print(f"Deployment complete. Report: {report}")
    print('OK run')


if __name__ == '__main__':
    main()
