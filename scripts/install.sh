#!/bin/sh
# Install the packaged geospatial-service K3s profile.
set -eu
script_dir=$(CDPATH= cd -- "$(dirname "$0")" && pwd -P)
exec "$script_dir/install-k3s.sh" "$@"
