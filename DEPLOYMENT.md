# Installation and removal

Geo-Zone is packaged as a standalone K3s profile. The catalog is
[`config/catalog.ml`](config/catalog.ml); it defines the exact component set
and contains no per-component `enabled` state.

The current profile packages:

```text
editor, spatial-database, data-api, ingress, auth-service, backups
```

The runtime installation is a K3s namespace named `geo-zone`. The release
files are copied to `~/.geo-zone`, separate from the source checkout at
`/Users/zoncaesar/ws/zone-studio`.

## Requirements

- Ubuntu amd64 server with SSH access and `sudo`.
- Podman on the build host for building/publishing the auth gateway image.
- curl, OpenSSL and Python 3 on the target. The target does not need Podman;
  it pulls the published image through K3s. The installer installs pinned K3s
  and Helm when they are not already present.
- A DNS name and certificate/key for the HTTPS ingress. The current installer
  expects standard HTTPS port 443.

SuperTokens Core and PostgreSQL remain private Kubernetes services. Only the
Traefik ingress is exposed.

## One-command workstation deployment

From the root of this checkout, copy the single configuration file and edit
the target and certificate paths. The script derives the checkout path from
itself; no source path is stored in the config. The normal flow builds on the
configured amd64 build host, publishes to the configured registry, and only
then installs the immutable image on the target:

```sh
cp config/service.example.yaml ~/geo-zone.yaml
export DEV_REGISTRY_USER=...
export DEV_REGISTRY_TOKEN=...
time bash scripts/run-deploy-from-devhost.sh --config ~/geo-zone.yaml
```

The command validates the profile and catalog component set, builds the
frontend and session-gateway dependencies locally for validation, lints/renders
the Helm chart, packages the source, builds the session-gateway image on the
build host, pushes it to the registry, transfers the package and temporary
registry credentials, installs K3s if needed, creates target-generated database
and SuperTokens secrets, and installs the chart using the published immutable
image digest. If target sudo requires a password, SSH allocates a terminal so
it can be entered interactively; it is never stored in the config file.

The target no longer builds container images. It configures K3s to pull the
published image from the registry, then runs the Helm release. PostGIS,
PostgREST and SuperTokens remain pinned external images for now; mirroring
those images into the LAN registry is a later offline-release step.

The dry run validates the local configuration and package without connecting
to the server:

```sh
bash scripts/run-deploy-from-devhost.sh \
  --config ~/geo-zone.yaml --dry-run
```

The installer owns only the `geo-zone` runtime and namespace. It is safe to
rerun for an interrupted install or application update; it reuses the
existing credentials and persisted database rather than rotating them. It
does not modify an unrelated K3s cluster silently.

If a rollout is interrupted after Kubernetes resources are created, the
installer reuses the existing `geo-zone-secrets` on the next attempt so the
persisted PostgreSQL password is not rotated accidentally. If the first
attempt left a broken partial installation and its data is disposable, reset
it on the target before retrying:

```sh
sh ~/.geo-zone/scripts/uninstall.sh --purge --yes
```

Then run the same workstation command again. The `--purge` operation removes
only the `geo-zone` namespace and PVCs; K3s itself remains installed.

The same command is used for a LAN server and EC2. Change only
`target_host.alias`, optional `target_host.identity_file`, the certificate
paths, and the HTTPS origin in the single config file. The target must be an
Ubuntu amd64 host with SSH, sudo, curl, OpenSSL and Python 3; it does not need
Podman. K3s and Helm are installed by the target installer when absent.

## Authentication

The standalone profile deploys SuperTokens Core and an auth gateway.
Traefik routes the browser to the gateway; Core is never exposed through an
Ingress. The gateway validates employee sessions and supplies short-lived
PostgREST database JWTs for reader/editor routes.

The bundled Core is the local identity source for this profile. The chart also
accepts `auth.coreConnectionURI` for a future private shared Core; the browser
still uses the service hostname and Core must remain off the public
Ingress. The local Core remains packaged unless a later profile explicitly
changes that deployment shape.

## TLS and ingress

The installer creates the Kubernetes TLS secret from the certificate and key
paths in the workstation configuration. Traefik terminates HTTPS and routes
the hostname to the gateway. SuperTokens Core and PostgreSQL have ClusterIP
services only.

## Operate

```sh
sudo k3s kubectl -n geo-zone get pods
sudo k3s kubectl -n geo-zone get ingress
sudo env KUBECONFIG=/etc/rancher/k3s/k3s.yaml helm status geo-zone -n geo-zone
```

PostgreSQL backups are written to the profile's local backup PVC by the daily
CronJob. Local backups do not protect against node or disk loss; arrange an
off-server copy before treating the deployment as durable.

## Remove

Remove the release while retaining PVC data:

```sh
sh ~/.geo-zone/scripts/uninstall.sh
```

If the runtime directory is not present, run it from the unpacked release
directory:

```sh
sh /path/to/geo-zone/scripts/uninstall.sh
```

Permanently remove the geo-zone namespace, database and backups:

```sh
sh /path/to/geo-zone/scripts/uninstall.sh --purge
```

K3s itself is intentionally retained. Removing K3s is a separate host-level
operation and is not part of application removal.
