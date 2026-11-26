# Reuse-first evaluation

## Updated direction

Choose the combination with the lowest total ownership cost: application code,
configuration, dependencies, operational footprint, security and upgrades.
Go is an advantage for owner familiarity, not a requirement. First evaluate
existing complete products and APIs, then build custom glue only for proven
gaps. The following is a documentation review, not a hands-on benchmark.

## Recommendation after resource review

Make the first evaluation target **MapLibre + Terra Draw toolbar, PostgREST,
and PostgreSQL/PostGIS**, with a static browser UI and a small amount of
integration/configuration. PostgREST documents PostGIS GeoJSON reads and
writes, and exposes permitted tables, views and functions. This is a candidate
for a balanced solution, not a tested performance claim or a final commitment.
The map/editor run in the browser; they do not require a permanent frontend
server process. A reverse proxy for HTTPS/static files remains necessary.

The GeoJSON editor/save/load bridge, microzone schema, constrained database
functions, roles, migrations and tests remain our responsibility. PostgREST
validates JWTs and uses PostgreSQL permissions but does not by itself deliver
the complete employee login, account and service-token lifecycle. Evaluate
existing identity or reverse-proxy integration before public exposure; do not
invent insecure authentication to make a demo look complete. The interaction
between browser credentials, editor and machine API is a release gate.

Compare the above against a small conventional API (language chosen by total
maintenance) if role-based SQL, schema evolution, input validation or auth
requires too much bespoke policy code. Also evaluate pg_featureserv for its
standards-based read API, but do not automatically deploy both it and
PostgREST: the former documents authentication as TBD and its listed features
do not establish an editor or generic write API. More services may cost more
than the code they replace.

## Alternative: Lizmap + QGIS Server + PostGIS

Lizmap provides configurable browser editing of PostgreSQL layers, including
new features, attribute changes and geometry editing. QGIS Server exposes an
OGC Features API and GeoJSON. Use upstream releases and configure a QGIS
project, not a fork. This may remove most bespoke UI and CRUD code. Test:
coordinate navigation, reliable vertex editing, name/ID lookup, GeoJSON export,
geometry validation, point-in-polygon and radius API, authentication and
authorization, upgrades and resource use. Lizmap documentation notes an
auto-increment primary-key requirement for editing; confirm the exact release
and support a separate UUID if needed.

Tradeoff: QGIS Desktop is used to configure the project, and QGIS Server,
Lizmap/PHP and PostgreSQL run on the server. Lizmap's optimization guidance
describes 2 GiB as unsuitable and suggests 8 GiB for its general workload;
this is a major tension with a smaller EC2 target, not a measured result for
our use case. Lizmap is MPL-2.0 (with alternate licensing in its notice),
QGIS/PostGIS include GPL terms; audit exact artifacts and distribution
obligations. A no-code setup still needs configuration, database schema,
security, backups and operational maintenance.

## Other lighter candidates

An existing browser drawing library with PostGIS and an existing API server.
Compare pg_featureserv (geospatial reads) and MIT PostgREST (database-backed
CRUD and functions). PostgREST moves custom logic to SQL and PostgreSQL roles,
and requires a separate authentication/token strategy; it does not supply a
ready editor. Verify geometry handling, GeoJSON export and spatial functions
in a prototype. An editor-to-API adapter may still need custom JS. Compare
against a single small Go/Fastify service rather than adding components by
default.

## Candidates

| Candidate | Reuse | Gaps / evaluation |
| --- | --- | --- |
| Terra Draw + MapLibre | MIT drawing engine and adapter; BSD map renderer. Draw/edit GeoJSON using library code. | A page, forms, API integration and auth remain ours. Compare upstream adapter with WaterGIS toolbar; test polygon editing and compatible versions. |
| MapLibre Geoman Free | MIT free editor; provides drawing and editing controls. | Pro functionality is commercial; verify every required feature is in the free package, plus maintenance and API compatibility. |
| Placemark | MIT complete map editing application, with GeoJSON authoring. | Investigate persistence, deployment, authentication and adaptation to our API; do not assume PostGIS or integration is ready. It is a larger JS/TS codebase to own if forked. |
| pg_featureserv | Apache-2.0 Go service provides PostGIS feature collections, GeoJSON, spatial filtering, standard OGC-style endpoints and basic viewing. | Evaluate read capabilities, functions, access controls and operational footprint. Its documented features do not establish the required editing workflow. A separate write API/editor may still be necessary; do not add a second service unless it reduces overall work. |
| Go + pgx + PostGIS | Existing Go driver, standard HTTP library and established spatial database; no custom geometry algorithms. | We must implement application API, authorization, validation policy, migrations, integration tests and UI wiring. |

Do not imply a mature all-in-one replacement has been established. A desktop
GIS editor with a feature server may reduce code but changes the browser-based
employee workflow; compare it only as an alternative, not an assumed fit.

## Spike and decision gate

1. Configure upstream Lizmap/QGIS Server + PostGIS using a sample polygon
   layer; use QGIS Server's documented standard feature API. Measure the full
   stack, and keep data and authorization safe. Compare on the LAN, not a
   production server.
2. Inspect exact releases, licenses and dependency trees, maintenance,
   compatibility and runnable examples. Record versions and repository links.
3. Build the same tiny prototype using Terra Draw and Geoman Free: navigate by
   coordinate, draw, edit vertices, export and reload GeoJSON, fit bounds.
   Investigate whether Placemark can provide the same workflow with a Go API
   and PostGIS without extensive modification.
4. Run pg_featureserv and separately PostgREST against a test PostGIS database. Verify reads by ID,
   GeoJSON export, point/bbox filtering, nearby function support, security and
   resources. Test any required writes separately.
5. Compare code to maintain, dependencies, startup/memory, accessibility,
   deployment, extension flexibility and license obligations. Record actual
   measurements, not guessed code percentages.
6. Select the smallest maintainable combination that covers the complete
   authoring and API flow. Keep the results and decision in this repository.

Use identical datasets and workload on both candidates. Record host/container
idle and peak RSS, CPU, disk, startup time, p50/p95 API latency, errors, and
backup/restore duration. Exercise a few editors, a realistic number of zones
and vertices, overlapping point/radius searches, API read bursts, and backup
under load. Include PostgreSQL, proxy, identity components and OS in the
measurement; browser CPU/RAM separately. Test initial 4 GiB and then a 2 GiB
limit only after a working secure deployment. Check OOM, swap, CPU credits,
headroom and recovery, not just whether it starts. Set concurrency/data
assumptions and acceptable latency with the user before treating a result as a
capacity guarantee.

## Reuse and ownership policy

Import maintained packages as pinned dependencies where possible. If copying
MIT/Apache code or examples is justified, record source URL, repository, commit,
file and changes; preserve copyright/license and any required NOTICE; inspect
the exact source and its dependencies. Add tests around our adaptations and
track upstream fixes. A repository's top-level license does not prove that
every asset, example or dependency has the same license.

We expect to write glue and product-specific code: API contracts and security,
database schema and migrations, configuration, map-to-API integration,
operational packaging, tests, and backup/restore procedures. The amount cannot
be responsibly quantified before the spike; no repository code has been copied
or integrated yet.

## References

- <https://github.com/JamesLMilner/terra-draw>
- <https://github.com/geoman-io/maplibre-geoman-docs>
- <https://github.com/placemark/placemark>
- <https://github.com/CrunchyData/pg_featureserv>
- <https://github.com/jackc/pgx>
- <https://docs.lizmap.com/current/en/publish/lizmap_plugin/editing.html>
- <https://docs.lizmap.com/next/en/publish/configuration/optimization.html>
- <https://docs.qgis.org/3.44/en/docs/server_manual/services/ogcapif.html>
- <https://docs.postgrest.org/en/stable/references/api.html>
- <https://docs.postgrest.org/en/latest/integrations/postgis.html>
- <https://maplibre.org/maplibre-gl-js/docs/examples/draw-geometries-with-terra-draw/>
