# Geo-Zone: selected initial stack

## Objective

Build an independent polygon-authoring and geographic API service with
established components and modest operating requirements. Develop on a LAN
server, then deploy on a standalone EC2 instance. No prior comparative
benchmark is a prerequisite. Use the same portable images/configuration model
for both.

## Package profile model

The release uses a deliberately small profile contract. A profile names a
product variant, while its component list is the exact package/deployment set;
there is no per-component enabled flag. Runtime configuration supplies only
host-specific values such as DNS names, certificates, credentials and external
service endpoints. The initial profile is `standalone`. A future profile such
as `shared-auth` can change the component set without changing the installer
interface or application source. The catalog is maintained in
`config/catalog.ml` and is packaged with the release.

## Components

| Component | Selection | Purpose |
| --- | --- | --- |
| Browser map | MapLibre GL JS | Interactive map and GeoJSON display. |
| Drawing | Terra Draw and its MapLibre adapter | Existing polygon/vertex editing; a small set of local controls. |
| UI | Small static HTML/CSS/JavaScript application, bundled with Vite | Coordinate input, name form, save/load and export; no React required initially. |
| Basemap | OpenFreeMap hosted basemap, backed by OpenStreetMap data | Free connected map for initial deployment; self-hosting is deferred. |
| API | PostgREST | HTTP access to explicitly exposed database views/functions, GeoJSON and authorization through PostgreSQL roles. |
| Spatial storage | PostgreSQL with PostGIS | Persistent, validated polygon data and spatial calculations. |
| Ingress | Traefik bundled with K3s | HTTPS termination and routing; SuperTokens Core remains private. |
| Auth/UI gateway | Small Node.js service using the SuperTokens SDK | Employee sessions, PostgREST JWT boundary and static UI delivery. |
| Deployment | K3s with a small Helm chart | Standalone EC2/LAN cluster with PostGIS, PostgREST, SuperTokens Core and backups. |
| Migrations | Versioned SQL files and an established migration tool such as golang-migrate | Repeatable schema/role upgrades, run as a one-off job. |
| Tests | Playwright plus database/API integration checks | Verify the complete workflow and spatial semantics during implementation. |

Use a supported Node LTS only to build frontend assets and run tests, not as a
runtime service. Pin compatible library and container versions, including the
MapLibre/Terra Draw combination; retain lockfiles, image digests,
notices and corresponding GPL sources for distribution. Use official
examples as implementation references, documenting copied code provenance.

## Security and interface

The auth gateway authenticates employees with SuperTokens sessions and routes
reader/editor API calls to PostgREST over an internal network. It signs short-
lived PostgREST JWTs server-side and strips caller-supplied authorization
headers. Traefik terminates HTTPS; PostgreSQL and SuperTokens Core have no
public ingress.
Passwords and signing keys are deployment secrets, not browser code. Limit
write routes to authorized editors, protect browser writes from cross-site
requests, and validate authorization end-to-end.
For wider user management or per-user audit later, replace this initial
mechanism with an established identity provider; PostgREST is not a user
management system.

LAN development may use HTTP on a trusted network with non-production data.
Public deployment requires a domain, TLS, access control and restricted
operator access. Never expose a development database publicly.

The API is PostgREST's database-backed HTTP interface, using controlled
views/functions and GeoJSON; earlier illustrative custom REST paths are not
promises. The contract will define create/read/update, list/name search,
GeoJSON export, point coverage and nearby queries, explicit units, limits,
validation, concurrency/revision and errors. No custom full application
backend or geometry algorithms are planned.

## Size and later growth

Start on the agreed `t3.medium` with 4 GiB RAM and encrypted EBS. Exact
memory and performance are not claimed from vendor documentation. When useful,
observe real use and consider smaller instances. Database backups and restore,
HTTPS, account access and monitoring are part of deployment, not HA. If demand
grows, add app/API replicas and a properly managed database HA topology; do not
assume containerization itself provides HA.

Multi-node K3s, HA PostgreSQL, tile servers, Redis, message brokers and
pg_featureserv are not initially required. Add them only to satisfy a
demonstrated need. The standalone profile already uses K3s and leaves a clean
path to scale the stateless gateway/API separately from the database.

## Acceptance

Draw and edit a polygon by coordinate; save, restart, retrieve by ID or name,
display its vertices and calculated area/centroid/interior point, and export
GeoJSON. Check inside/outside/boundary and overlap queries, nearby distance,
invalid geometry, concurrent edits, access separation and restore. Routine
integration and security tests are required during implementation; no
comparative resource benchmark blocks the choice.
