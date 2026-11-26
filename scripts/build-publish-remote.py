#!/usr/bin/env python3
"""Build the geo-zone image on the build host and publish it to the LAN registry."""
import argparse
import shlex
import subprocess
import sys
from pathlib import Path


def shell_quote(value):
    return shlex.quote(str(value))


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("build_host", help="SSH destination for the build host")
parser.add_argument("--package", required=True, help="Prepared geo-zone source package")
parser.add_argument("--registry-host", required=True, help="Registry host, without scheme")
parser.add_argument("--registry-repository", default="geo-zone")
parser.add_argument("--tag", required=True, help="Immutable release tag")
parser.add_argument("--tls-verify", choices=("true", "false"), default="true")
args = parser.parse_args()

package = Path(args.package).resolve()
if not package.is_file():
    parser.error(f"package not found: {package}")
if args.build_host.startswith("-") or any(c.isspace() for c in args.build_host):
    parser.error("invalid build-host SSH destination")
if "/" in args.registry_host or "://" in args.registry_host:
    parser.error("--registry-host must be a host, not a URL or repository path")

image_ref = f"{args.registry_host}/{args.registry_repository}/session-gateway:{args.tag}"
ssh = ["ssh", "-o", "BatchMode=yes", args.build_host]
stage = subprocess.check_output(
    ssh + ['umask 077; mktemp -d "${TMPDIR:-/tmp}/geo-zone-build.XXXXXXXX"'],
    text=True,
).strip()
if not stage.startswith("/tmp/geo-zone-build.") and "/geo-zone-build." not in stage:
    raise SystemExit("unexpected remote build directory")

try:
    with package.open("rb") as source:
        subprocess.run(
            ssh + [f"tar -xzf - -C {shell_quote(stage)}"],
            stdin=source,
            check=True,
        )
    remote = f"""set -eu
root={shell_quote(stage)}/geo-zone
cd "$root"
podman build --arch amd64 -f auth/Containerfile -t {shell_quote(image_ref)} .
podman push --tls-verify={shell_quote(args.tls_verify)} {shell_quote(image_ref)} docker://{shell_quote(image_ref)} --digestfile "$root/image.digest"
digest=$(tr -d '\\r\\n' < "$root/image.digest")
printf '%s\\n' "$digest" | grep -Eq '^sha256:[0-9a-fA-F]{{64}}$' || {{ echo "invalid pushed image digest: $digest" >&2; exit 1; }}
printf 'GEO_ZONE_IMAGE_REF=%s\\n' {shell_quote(image_ref)}
printf 'GEO_ZONE_IMAGE_DIGEST=%s\\n' "$digest"
"""
    result = subprocess.run(ssh + [remote], text=True, capture_output=True, check=False)
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if result.returncode:
        raise SystemExit(result.returncode)
finally:
    subprocess.run(ssh + [f"rm -rf -- {shell_quote(stage)}"], check=False)
