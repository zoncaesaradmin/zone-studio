# Geo-Zone: implementation plan

## Scope

Create an independent browser-based polygon editor and geographic API using
the selections in [STACK-DECISION.md](STACK-DECISION.md). The runtime target
is Ubuntu Linux amd64 with a small K3s cluster; the same package is used on a
LAN server and EC2. The Mac hosts the working tree and the browser. This
project is not bundled into an appliance repository.

## Development workflow

1. Edit and review source on the Mac. Commit or otherwise transfer a reviewed
   revision to a dedicated project workspace on the nominated Ubuntu LAN
   server. Do not overwrite existing remote data or rely on destructive sync.
2. Use the one-file release command to validate/package on the Mac, build and
   publish the amd64 auth-gateway image on the dedicated build host, then
   install the standalone profile from the registry on the target. Podman is
   used on the build host; the target only pulls and runs the image through
   K3s.
3. Access the app from the Mac using its LAN IP. Run browser, API, database
   and security checks against the Linux stack. Avoid macOS container or
   database setup as a prerequisite.
4. Produce versioned OCI image artifacts and record their digests and database
   migration version. Promote the exact tested amd64 images to EC2 via a
   suitable registry or OCI archive; supply a separate environment
   configuration and secrets. Do not transfer or overwrite the LAN database.

K3s supplies the Traefik ingress. SuperTokens Core and PostgreSQL remain
private ClusterIP services; only the auth gateway is routed through Traefik.
The standalone profile is intentionally one node and is not a database HA
design.

## Milestones and exit criteria

1. **Foundation.** Create project layout, pinned dependency and image versions,
   license/source inventory, build commands, sample configuration and a Helm
   chart. Confirm amd64 server prerequisites and intended ports. Exit: the
   package renders and installs with private database networking and persistent
   storage.
2. **Data and API.** Add versioned SQL migrations for UUID, name, metadata,
   boundary, revision, timestamps and spatial index. Configure PostgREST views,
   constrained functions and database roles. Support create, get, list/name
   lookup, optimistic update, identify, nearby and GeoJSON export. PostGIS
   validates geometry and calculates area, perimeter, centroid, representative
   point and bounds. Exit: API checks cover invalid geometry, coordinate
   order, overlaps, boundary points, metre distances and write conflicts.
3. **Browser editor.** Bundle pinned MapLibre and Terra Draw toolbar from
   upstream examples, preserving any copied license notices. Implement
   coordinate navigation, polygon creation/vertex edit, metadata, save/reload,
   fitted boundary view and export. Exit: a polygon round-trips between UI and
   database with its coordinates intact after service restart.
4. **Access and operations.** Configure Traefik HTTPS for public deployment,
   separately controlled employee writes and machine reads, PostgREST roles,
   secrets, CSRF protection and private upstreams. Document credential
   provisioning/rotation, health/readiness, logs and upgrade/rollback.
   Implement PostgreSQL-aware backups and restore instructions. Exit: test
   denied and allowed requests, persistence and an actual restore to an
   isolated database; do not claim production security before these pass.
5. **LAN integration.** Deploy to the selected Ubuntu host, access it from
   another LAN machine, and verify startup, reboot, service recovery, map
   workflow, API and backup. Keep the LAN instance and its data independent of
   other projects. Exit: the documented workflow is repeatable.
6. **EC2 handoff.** Provision or use an explicitly nominated Ubuntu amd64
   instance, initially t3.medium, with encrypted persistent storage, DNS, TLS,
   restricted operator access and off-host backups. Deploy the same image
   digests and migrations, with new environment-specific secrets and an
   independent database. Exit: external authenticated API/editor checks and a
   restore drill pass; record service endpoints, image digests and runbook.

Do not perform server writes, public exposure or EC2 provisioning merely by
writing this plan. The host, credentials, ports and intended deployment need to
be resolved when executing those steps.

## Reuse and resource discipline

Use upstream map rendering, drawing, PostgreSQL/PostGIS and PostgREST rather
than custom spatial code. Keep the browser page small and avoid adding a
framework, runtime service or cloud dependency without a demonstrated benefit.
Use established libraries as pinned dependencies; if source is copied, record
repository URL, revision, license, notices and modifications.

No preliminary multi-stack benchmark is required. During ordinary validation,
observe the whole host's memory/CPU, disk and API behavior. Once stable,
consider a smaller EC2 size if real usage and recovery allow it; no 2 GiB
guarantee is assumed. Backups are not HA. Protect and retain corresponding GPL
source and license notices if distributing the packaged images and PostGIS.

## References

- Podman: <https://podman.io/>
