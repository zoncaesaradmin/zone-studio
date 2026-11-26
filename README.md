# Geo-Zone

This is an independent geographic authoring and API service. It stores
named polygon boundaries in PostgreSQL/PostGIS, exposes them through
PostgREST, and provides a MapLibre/Terra Draw editor.

The supported deployment profile is `standalone`: a small K3s installation
containing the editor service, PostgreSQL/PostGIS, PostgREST, the K3s Traefik ingress,
SuperTokens Core, and backups. The profile and component set are defined in
[`config/catalog.ml`](config/catalog.ml). The runtime configuration is kept
separate from this source checkout.

The browser basemap is currently provided online by OpenFreeMap using
OpenStreetMap data. The editor requires access to that provider; the stored
boundaries and API data remain in the local database.

## Development and deployment

Run the command from the root of this checkout. The script derives the source
path from its own location, so the single configuration file contains no
checkout path:

```sh
cp config/service.example.yaml ~/geo-zone.yaml
export DEV_REGISTRY_USER=...
export DEV_REGISTRY_TOKEN=...
time bash scripts/run-deploy-from-devhost.sh --config ~/geo-zone.yaml
```

The workstation validates and packages the source, the configured build host
builds and publishes the amd64 auth gateway image to the configured registry,
and the target pulls that immutable image. The installer provisions pinned
K3s, uses its Traefik ingress, deploys SuperTokens Core and PostgreSQL, and
installs the Helm chart under the `geo-zone` namespace. See
[`DEPLOYMENT.md`](DEPLOYMENT.md).

SuperTokens Core is private to the auth gateway. The standalone profile uses a local
SuperTokens Core in the `standalone` profile; a future profile can point the
same gateway at a remote shared Core through runtime configuration.

The installed release files live at `~/.geo-zone`; this is separate from
the source checkout.

The application is intended for Ubuntu amd64 hosts. The first deployment is a
single K3s node with persistent PostgreSQL storage and scheduled local
backups. K3s does not by itself provide database HA.
