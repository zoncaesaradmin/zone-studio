#!/bin/sh
# Remove the geo-zone K3s release; retain data unless --purge is supplied.
set -eu
purge=0
yes=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --purge) purge=1;;
    --yes) yes=1;;
    *) echo "Unknown option: $1" >&2; exit 2;;
  esac
  shift
done
for cmd in helm sudo; do command -v "$cmd" >/dev/null || { echo "Missing prerequisite: $cmd" >&2; exit 1; }; done
if [ "$purge" -eq 1 ]; then
  echo 'This permanently deletes the geo-zone namespace, database and backups.'
  if [ "$yes" -ne 1 ]; then
    printf 'Type DELETE to continue: '
    read -r answer
    [ "$answer" = DELETE ] || { echo 'Cancelled.'; exit 1; }
  fi
fi
sudo env KUBECONFIG=/etc/rancher/k3s/k3s.yaml helm uninstall geo-zone --namespace geo-zone >/dev/null 2>&1 || true
if [ "$purge" -eq 1 ]; then
  sudo k3s kubectl delete namespace geo-zone --ignore-not-found
  echo 'Geo-zone release and local data removed. K3s remains installed.'
else
  echo 'Geo-zone workloads removed; PVC data and the K3s cluster remain.'
fi
