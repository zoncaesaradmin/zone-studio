# Geo-Zone: independent architecture

> Selected stack, 2026-11-26: see [STACK-DECISION.md](STACK-DECISION.md).
> It supersedes the earlier Fastify and two-container proposal below.

## Purpose and boundary

The service is an independent application and geospatial API. It creates,
stores, manages and serves named geographic boundaries to authorised clients.
Clients can call its API directly or export GeoJSON; local replication is an
optional future integration pattern. It has no required relationship with a specific
application, appliance, schema, deployment or business workflow. Other
projects inform requirements only. This project owns its code, data model,
release and deployment.

A microzone is a named geographical area. Its stable identifier is a UUID; its
name is for people and need not be globally unique. A boundary is geographic
data; memberships, entitlements and business activation belong to clients.

## Package profile boundary

Releases use one shallow profile contract. A profile names the
product variant, and its component list is the exact set packaged and deployed
for that variant. There is no persistent per-component enabled state. Runtime
configuration supplies values such as DNS names, certificates, credentials and
remote service endpoints. The current `standalone` profile uses the K3s
adapter with Traefik and local SuperTokens Core; a future profile can use a
different service set or remote auth endpoint without changing the application
data/API contract. The catalog lives in `config/catalog.ml` and is carried
into each installation.

## First milestone

An operator enters latitude and longitude, sees the surrounding map, draws a
polygon, edits its vertices, names it, saves it and reopens it by ID or name.
The map fits the saved boundary with surrounding context. The API serves its
GeoJSON boundary, vertices and calculated properties. A client can submit a
coordinate to find every microzone covering it or within a specified radius.
An operator or script can export saved zones as a GeoJSON FeatureCollection.

| Component | Choice | Why include it now |
| --- | --- | --- |
| Browser | Small static JavaScript UI | A reusable editor and map view. |
| Map | MapLibre GL JS | Displays basemaps and saved boundaries. |
| Drawing | Terra Draw and its MapLibre adapter | Draws and edits vertices using an established library. |
| API and static files | PostgREST and the auth gateway | Database-backed API, session boundary and static hosting. |
| Database | PostgreSQL with PostGIS | Durable spatial storage, validation, indexing and coordinate queries. |
| Interchange | GeoJSON, WGS84 | Standard format for browser, service and clients. |
| Deployment | K3s, Helm and Traefik | Minimal standalone cluster with persistent PostGIS and private SuperTokens Core. |

Pin compatible versions after license review; use a supported Node LTS as a
build tool when needed. The prototype uses MapLibre 6.19.0: the previously
planned v5 version is affected by GHSA-jrc7-96c5-q579. Terra Draw's adapter
documentation lists v4/v5, so v6 compatibility must be verified in the actual
editor. The current prototype uses the upstream adapter directly.

The browser uses a configurable basemap style, initially an online provider
such as OpenFreeMap. MapLibre renders the map but does not provide its data.
The browser needs network access to that provider for the basemap; the API and
stored boundaries do not. Display attribution and review provider terms.
Locally supplied tiles are a future option; no tile server is needed initially.

PostGIS adds a database dependency, but validation, indexed containment,
distance and future spatial operations are core product functions. A plain
database would shift those responsibilities into application code.

## Commercial and open-source requirements

Select dependencies that permit commercial hosted use and redistribution in a
commercial appliance. Review the exact pinned packages, transitive dependencies,
container contents, fonts, styles and data before release; keep an inventory,
license texts and required notices. No complete dependency audit has yet been
performed.

PostGIS is GPL-licensed, not permissively licensed. Its project says ordinary
database queries do not require an independent application to use the GPL.
Distribution of its binaries requires GPL compliance, including a valid way
for recipients to obtain the complete corresponding PostGIS source, whether or
not we modify it. Keep the database a separate component and review the exact
distribution and source provision with counsel. This is compatible with
commercialisation, but is a material exception if the policy requires every
component to use MIT/BSD/Apache-style terms.

Map software, basemap service and map data have separate terms. OpenFreeMap's
hosted service is a third-party online service, not an offline dependency we
can assume is bundled. For offline distribution choose map data, style, fonts
and serving software whose licenses permit the intended packaging and use;
include required attribution and examine OpenStreetMap ODbL obligations for
any derived database. Customer-drawn boundaries may need separate provenance
review when derived from third-party map data or imagery.

## Data and API

The initial record contains UUID, name, optional description, GeoJSON
boundary, revision, timestamps, centroid, representative point, area,
perimeter and bounding box. Store 2D WGS84 geometry; accept Polygon and
normalise storage to MultiPolygon. GeoJSON coordinates are
`[longitude, latitude]`; the UI displays labelled latitude and longitude.
Vertices are part of the geometry, not a separate source of truth. Per-vertex
attributes can be designed when their meaning and lifecycle are known.

The first editor targets a single simple polygon; the service contract supports
Polygon and MultiPolygon. Prove editing of holes and disconnected parts before
claiming editor support. Reject invalid or empty geometry with an actionable
reason; never silently repair a boundary. Store an interior representative
point separately from the centroid, which can lie outside a concave polygon.
Use PostGIS geography operations for measurements in metres. Calculate on the
server first; add Turf if live previews prove useful.

Proposed API, to be specified in OpenAPI before implementation:

```text
POST /api/v1/microzones                 create
GET  /api/v1/microzones?name=...        list / search
GET  /api/v1/microzones/{id}            fetch geometry and details
PUT  /api/v1/microzones/{id}            edit with revision check
POST /api/v1/microzones/identify        coordinate -> covering zones
POST /api/v1/microzones/nearby          coordinate + radius -> nearby zones
GET  /api/v1/microzones/export          GeoJSON FeatureCollection
GET  /health                            process health
GET  /ready                             database readiness
```

Identify includes boundary points and returns all overlapping matches. Nearby
measures distance to the polygon, so a point inside has distance zero. Define
units, ordering, pagination, maximum radius, validation and errors in the
contract. A GiST index supports geometry predicates; geography distance queries
need a matching geography expression index or a tested alternative. Check query
plans with realistic data.

The first milestone has one current saved version per microzone and a revision
to prevent concurrent overwrites. Draft/publish states can follow. For a local
POC bind to a trusted interface; before network exposure provide HTTPS and
appropriate authentication and authorisation. Supply secrets through deployment
configuration, never in the UI.

## Later milestones and reasons

1. **Operational hardening:** backups and tested restore, access control, TLS,
   logs, input limits, migrations and deployment documentation. These are
   prerequisites for real shared deployment.
2. **Better editing and geometry:** holes, MultiPolygon editing, overlap
   warnings, entrance point, GeoJSON import and Turf previews. Add these
   when a concrete authoring task needs them. Circles and rectangles are
   conveniences rather than core storage requirements.
3. **Publication and history:** immutable revisions, draft/publish/archive,
   dataset snapshots, audit and bulk reprocessing. These help when editors or
   consumers need controlled releases and rollback.
4. **Integration options:** versioned clients, webhooks or events and versioned
   dataset snapshots. Consumers can call the service or keep local copies according to
   their availability needs. Decide per consumer later.
5. **Advanced spatial services:** GPS accuracy matching, intersections, buffers,
   distance operations, geocoding, offline maps and richer metadata as needed.

Do not add a broker, Redis, a tile server or a second application backend merely
for future possibilities. K3s, Traefik and the bundled SuperTokens Core are
part of the standalone deployment contract; multi-node HA remains a later
infrastructure profile.

## Execution and acceptance

Build incrementally: (1) verify compatible map and drawing packages with a
small editor, (2) add database migrations and API, (3) connect the UI and prove
the complete workflow, and (4) add deployment controls appropriate to the
environment. Each step should remain runnable and tested.

Acceptance: draw and edit a polygon, save and restart the service, reopen it by
ID/name with a fitted map, export saved GeoJSON, inspect its returned vertices, and query inside,
outside, on-boundary and overlapping coordinates. Verify invalid geometry
rejection, coordinate order, metre calculations and concurrent edit handling.
Test the API with the basemap provider unavailable. Confirm chosen images on
the architectures intended for deployment. No other project changes are part
of this milestone.

## References checked 2026-11-26

- MapLibre: <https://maplibre.org/maplibre-gl-js/docs/>
- Terra Draw: <https://github.com/JamesLMilner/terra-draw>
- PostGIS spatial indexing: <https://postgis.net/documentation/faq/spatial-indexes/>
- PostGIS area: <https://postgis.net/docs/ST_Area.html>
- OpenFreeMap terms: <https://openfreemap.org/tos/>
