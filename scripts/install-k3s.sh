#!/bin/sh
# Install the standalone geo-zone profile on an Ubuntu amd64 K3s host.
set -eu

profile=standalone
origin=
cert=
key=
session_gateway_image=
registry_host=
registry_credentials_file=
namespace=geo-zone
k3s_version=v1.30.4+k3s1
helm_version=v3.17.3

while [ "$#" -gt 0 ]; do
  case "$1" in
    --profile) profile=$2; shift 2;;
    --origin) origin=$2; shift 2;;
    --tls-cert) cert=$2; shift 2;;
    --tls-key) key=$2; shift 2;;
    --session-gateway-image) session_gateway_image=$2; shift 2;;
    --registry-host) registry_host=$2; shift 2;;
    --registry-credentials-file) registry_credentials_file=$2; shift 2;;
    --namespace) namespace=$2; shift 2;;
    --k3s-version) k3s_version=$2; shift 2;;
    *) echo "Unknown option: $1" >&2; exit 2;;
  esac
done
[ "$profile" = standalone ] || { echo "Unsupported K3s profile: $profile" >&2; exit 1; }
[ -n "$origin" ] || { echo '--origin is required' >&2; exit 2; }
[ -n "$session_gateway_image" ] || { echo '--session-gateway-image is required' >&2; exit 2; }
[ -n "$registry_host" ] || { echo '--registry-host is required' >&2; exit 2; }
case "$session_gateway_image" in *@sha256:*) ;; *) echo '--session-gateway-image must include an immutable @sha256 digest.' >&2; exit 2;; esac
case "$registry_host" in */*|*://*) echo '--registry-host must be a host, not a URL or repository path.' >&2; exit 2;; esac
[ -n "$cert" ] && [ -n "$key" ] || { echo 'K3s installation requires --tls-cert and --tls-key.' >&2; exit 2; }
[ -r "$cert" ] || { echo "TLS certificate is not readable: $cert" >&2; exit 2; }
[ -r "$key" ] || { echo "TLS private key is not readable: $key" >&2; exit 2; }
for cmd in curl openssl sudo python3 sha256sum; do command -v "$cmd" >/dev/null || { echo "Missing prerequisite: $cmd" >&2; exit 1; }; done
[ "$(uname -m)" = x86_64 ] || { echo 'This release targets Ubuntu amd64.' >&2; exit 1; }

root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
python3 - "$root/package-manifest.json" "$root/config/catalog.ml" "$profile" <<'PY'
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(sys.argv[1]).parent / "scripts"))
from config_query import load
manifest = json.load(open(sys.argv[1], encoding="utf-8"))
catalog = load(sys.argv[2])
expected = catalog["profiles"][sys.argv[3]]["components"]
service_id = catalog["service_id"]
if (manifest.get("schema") != "package/v1" or manifest.get("service_id") != service_id
        or manifest.get("profile") != sys.argv[3] or manifest.get("components") != expected):
    raise SystemExit("package-manifest.json does not match the standalone profile")
PY
hostname=$(python3 - "$origin" <<'PY'
from urllib.parse import urlparse
import sys
value = urlparse(sys.argv[1])
if value.scheme not in ('http', 'https') or not value.hostname or value.path not in ('', '/') or value.query or value.fragment:
    raise SystemExit('origin must be an http(s) URL without a path')
if value.port not in (None, 443):
    raise SystemExit('origin must use HTTPS port 443')
print(value.hostname)
PY
)
scheme=$(printf '%s\n' "$origin" | cut -d: -f1)
if [ "$scheme" != https ]; then
  echo 'The standalone K3s profile requires an HTTPS origin and public certificate.' >&2
  exit 2
fi
runtime_dir="$HOME/.geo-zone"
runtime_created=0
if [ -e "$runtime_dir" ]; then
  echo "Updating existing geo-zone runtime at $runtime_dir"
else
  runtime_created=1
fi
cleanup_on_error() {
  status=$?
  trap - EXIT
  if [ "$status" -ne 0 ] && [ "$runtime_created" -eq 1 ]; then
    rm -rf -- "$runtime_dir"
  fi
  exit "$status"
}
trap cleanup_on_error EXIT
umask 077
registry_username=
registry_token=
registry_tls_verify=true
if [ -n "$registry_credentials_file" ]; then
  [ -r "$registry_credentials_file" ] || { echo "Registry credentials file is not readable: $registry_credentials_file" >&2; exit 2; }
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in
      username=*) registry_username=${line#username=};;
      token=*) registry_token=${line#token=};;
      tls_verify=*) registry_tls_verify=${line#tls_verify=};;
      '') ;;
      *) echo 'Invalid registry credentials file.' >&2; exit 2;;
    esac
  done < "$registry_credentials_file"
  [ -n "$registry_username" ] && [ -n "$registry_token" ] || { echo 'Registry credentials file must contain username and token.' >&2; exit 2; }
  case "$registry_tls_verify" in true|false) ;; *) echo 'registry tls_verify must be true or false.' >&2; exit 2;; esac
  rm -f -- "$registry_credentials_file"
fi
mkdir -p "$runtime_dir"
cp -R "$root"/. "$runtime_dir"/
root="$runtime_dir"

write_registry_config() {
  [ -n "$registry_username" ] || return 0
  REGISTRY_HOST="$registry_host" REGISTRY_USER="$registry_username" REGISTRY_TOKEN="$registry_token" REGISTRY_TLS_VERIFY="$registry_tls_verify" \
    python3 -c '
import json, os
host = os.environ["REGISTRY_HOST"]
user = os.environ["REGISTRY_USER"]
token = os.environ["REGISTRY_TOKEN"]
verify = os.environ["REGISTRY_TLS_VERIFY"] == "true"
endpoint = "https://" + host
lines = ["mirrors:", f"  {json.dumps(host)}:", "    endpoint:", f"      - {json.dumps(endpoint)}", "configs:", f"  {json.dumps(host)}:", "    auth:", f"      username: {json.dumps(user)}", f"      password: {json.dumps(token)}"]
if not verify:
    lines += ["    tls:", "      insecure_skip_verify: true"]
print("\n".join(lines))
' | sudo tee /etc/rancher/k3s/registries.yaml >/dev/null
  sudo chmod 600 /etc/rancher/k3s/registries.yaml
}

write_registry_config
if ! command -v k3s >/dev/null 2>&1; then
  echo "Installing pinned K3s ${k3s_version}"
  curl -fsSL https://get.k3s.io | sudo INSTALL_K3S_VERSION="$k3s_version" sh -s - server
elif [ -n "$registry_username" ]; then
  sudo systemctl restart k3s
fi
sudo systemctl enable --now k3s >/dev/null

if ! command -v helm >/dev/null 2>&1; then
  echo "Installing pinned Helm ${helm_version}"
  curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | sudo DESIRED_VERSION="$helm_version" bash
fi
command -v helm >/dev/null 2>&1 || { echo 'Helm installation did not produce a helm command.' >&2; exit 1; }

kube() { sudo k3s kubectl "$@"; }
helm_cmd() { sudo env KUBECONFIG=/etc/rancher/k3s/k3s.yaml helm "$@"; }
kube wait --for=condition=Ready node --all --timeout=120s >/dev/null
if ! kube get namespace "$namespace" >/dev/null 2>&1; then
  kube create namespace "$namespace" >/dev/null
fi

secret_value() {
  secret_key=$1
  encoded=$(kube -n "$namespace" get secret geo-zone-secrets -o "jsonpath={.data.${secret_key}}" 2>/dev/null || true)
  [ -n "$encoded" ] || return 1
  printf '%s' "$encoded" | base64 --decode
}

# A failed Helm rollout can leave the StatefulSet and PVC behind while the
# workstation package/runtime directory is cleaned up. Reusing the existing
# credentials keeps the persisted PostgreSQL cluster and Kubernetes Secret in
# sync on a retry. A malformed partial Secret is rejected instead of silently
# rotating the database password underneath the existing PVC.
if kube -n "$namespace" get secret geo-zone-secrets >/dev/null 2>&1; then
  echo 'Reusing credentials from the existing geo-zone Secret'
  db_password=$(secret_value POSTGRES_PASSWORD) || { echo 'Existing geo-zone Secret is incomplete; run uninstall.sh --purge --yes before retrying.' >&2; exit 1; }
  zone_auth_password=$(secret_value ZONE_AUTH_PASSWORD) || { echo 'Existing geo-zone Secret is incomplete; run uninstall.sh --purge --yes before retrying.' >&2; exit 1; }
  jwt_secret=$(secret_value POSTGREST_JWT_SECRET) || { echo 'Existing geo-zone Secret is incomplete; run uninstall.sh --purge --yes before retrying.' >&2; exit 1; }
  supertokens_api_key=$(secret_value SUPERTOKENS_API_KEY) || { echo 'Existing geo-zone Secret is incomplete; run uninstall.sh --purge --yes before retrying.' >&2; exit 1; }
  supertokens_uri=$(secret_value SUPERTOKENS_CONNECTION_URI) || { echo 'Existing geo-zone Secret is incomplete; run uninstall.sh --purge --yes before retrying.' >&2; exit 1; }
  postgrest_uri=$(secret_value PGRST_DB_URI) || { echo 'Existing geo-zone Secret is incomplete; run uninstall.sh --purge --yes before retrying.' >&2; exit 1; }
else
  db_password=$(openssl rand -hex 24)
  zone_auth_password=$(openssl rand -hex 24)
  jwt_secret=$(openssl rand -hex 32)
  supertokens_api_key=$(openssl rand -hex 32)
  postgrest_uri="postgres://zone_authenticator:${zone_auth_password}@spatial-database:5432/geozone"
  supertokens_uri="postgresql://postgres:${db_password}@spatial-database:5432/supertokens"
fi

config_args=
for file in "$root"/database/*.sql; do config_args="$config_args --from-file=$(basename "$file")=$file"; done
kube -n "$namespace" create configmap geo-zone-db-init $config_args --dry-run=client -o yaml | kube apply -f - >/dev/null
kube -n "$namespace" create secret generic geo-zone-secrets \
  --from-literal=POSTGRES_PASSWORD="$db_password" \
  --from-literal=ZONE_AUTH_PASSWORD="$zone_auth_password" \
  --from-literal=POSTGREST_JWT_SECRET="$jwt_secret" \
  --from-literal=SUPERTOKENS_API_KEY="$supertokens_api_key" \
  --from-literal=SUPERTOKENS_CONNECTION_URI="$supertokens_uri" \
  --from-literal=PGRST_DB_URI="$postgrest_uri" \
  --dry-run=client -o yaml | kube apply -f - >/dev/null
kube -n "$namespace" create secret tls geo-zone-tls --cert="$cert" --key="$key" --dry-run=client -o yaml | kube apply -f - >/dev/null
secret_revision=$(printf '%s\000' "$db_password" "$zone_auth_password" "$jwt_secret" "$supertokens_api_key" "$supertokens_uri" "$postgrest_uri" | sha256sum | awk '{print $1}')

if ! helm_cmd upgrade --install geo-zone "$root/deploy/k3s" \
  --namespace "$namespace" \
  --set-string profile="$profile" \
  --set-string hostname="$hostname" \
  --set-string secretRevision="$secret_revision" \
  --set-string auth.apiDomain="$origin" \
  --set-string auth.websiteDomain="$origin" \
  --set-string images.sessionGateway="$session_gateway_image" \
  --wait --timeout 10m; then
  echo 'Helm installation did not become ready. Current pod status:' >&2
  kube -n "$namespace" get pods -o wide >&2 || true
  kube -n "$namespace" get events --sort-by=.lastTimestamp >&2 || true
  exit 1
fi
echo "Installed geo-zone profile $profile at $origin"
echo 'SuperTokens Core is private and reachable only by the auth gateway.'
