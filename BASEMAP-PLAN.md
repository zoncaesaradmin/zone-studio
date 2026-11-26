# Self-hosted India basemap plan

> Status, 2026-11-26: deferred. Use the existing OpenFreeMap hosted basemap
> for development and the initial connected deployment. No self-hosted map
> archive, update job or tile infrastructure is planned now. Revisit only for
> an explicit offline, availability or customer requirement. The remainder of
> this document is a future option, not an active implementation plan.

## Decision and current state

Use a self-hosted, OpenStreetMap-derived India-area vector basemap for Zone
Studio. The intended source is a recent Protomaps daily basemap, extracted to
PMTiles. Serve the archive, compatible style, fonts and icons from the
Kubernetes ingress/static asset service; use MapLibre and the PMTiles browser
adapter. The browser should
need no third-party connection to render the map.

This is a plan, not the current implementation. The prototype still requests
OpenFreeMap over the internet. No archive has been downloaded or installed.
The existing microzone database and API are separate from the basemap archive.

## Package and compatibility

Prepare an India-region extract from a specific Protomaps daily build using
the supported PMTiles CLI. Define and record the geographic extent explicitly,
including necessary border and coastal context. A bounding box can include
neighboring areas; a polygon-based extraction is tile-granular. Check coverage
of intended operating locations and low-zoom context rather than assume exact
country-boundary clipping.

Bundle as one versioned basemap release:

- PMTiles archive, with all available source zoom levels initially;
- compatible pinned Protomaps style/schema version, style JSON, fonts/glyphs,
  sprites/icons and any other assets needed for the configured languages;
- metadata: source/build URL and date, OSM source timestamp when present,
  extraction extent and zoom levels, tool versions, archive size and digest;
- component and data licenses, attribution and any required notices.

The current OpenFreeMap Bright style must not be blindly pointed at a
Protomaps archive: styles and tile schemas must match. Host every referenced
resource locally. Keep the attribution visible and test it on desktop and
mobile. Protomaps reports incomplete MapLibre support for some Indian scripts;
verify chosen languages, glyphs and sample labels before claiming support.

The source is community-mapped data, not satellite imagery. A newer archive
does not guarantee a given street, building or business exists in the source.
Compare a few representative locations for coverage and enough polygon-editing
detail before selecting the first release. Record size and actual quality;
do not claim Google Maps parity.

## Serving and consistency

Keep the first operational model simple: the operator prepares and verifies a
replacement archive, then installs it in a planned maintenance window. Stop
map editing during replacement and check the map after restarting. A
versioned file and a retained previous archive are still useful for safe
rollback, but no live-switch mechanism is required initially.

The ingress/static asset service serves immutable, version-addressed archives
with HTTP Range support.
The PMTiles browser adapter reads the needed byte ranges. Serve the style,
fonts and sprites from the same deployment. Map configuration is read at
runtime so changes do not require rebuilding the application.

A future zero-downtime option is a current-release manifest that points to the approved archive and its
matching assets. When a map page loads it resolves a single release and keeps
using that version for its lifetime. Publish a fully staged, validated release
before atomically switching the manifest. Never overwrite an archive in place:
mixing cached byte ranges from two versions can corrupt map reads. Use
immutable cache headers for versioned files and short/no-cache for the
manifest. Existing sessions continue on the old release; retain it for a
documented grace period and until rollback is no longer needed.

The LAN and EC2 environments are independent installations. Promoting the same
archive and asset release, identified by digest, makes their basemaps
consistent; an update to one does not automatically alter the other or its
microzone database.

## Monthly update workflow

Start with an operator-initiated monthly refresh, plus an on-demand update.
There is no automatic monthly scheduler in the initial implementation. A
connected preparation environment can:

1. Select a recent compatible daily source build and record the actual data
   timestamp; verify the available source metadata and published integrity
   information. The provider's whole-planet checksum cannot by itself verify
   a partial range-based extract. Record and verify the resulting regional
   archive's digest separately.
2. Extract the same agreed region and zoom levels, package the matching
   assets, and stage under a new version. Check free disk space for old and
   new releases plus temporary extraction data.
3. Run PMTiles structural verification, inspect metadata and coverage, test
   representative areas and labels, and verify requests remain local when
   network access is blocked.
4. During a maintenance window, replace the configured archive, restart or
   reload as needed and confirm the map works. Record the source timestamp,
   installed version and status. Retain the previous release for rollback.
   Never discard the active copy before the replacement is verified.
5. For air-gapped deployment, prepare and verify the same release on a
   connected machine, transfer it by approved media and import locally. No
   runtime network access or automatic online download is required.

Scheduling, if added later, uses an operator-configured monthly job. Account for
upstream availability and download/storage costs; a new release may not be
available on schedule. A failed refresh leaves the current map in place.

## API and UI trigger

Plan a small operator-only update interface after the manual workflow works:

- show active version, source data timestamp, last check/update and status;
- trigger one controlled job to check, prepare and stage a new release;
- show progress/failure, and require an explicit activation action after
  checks; offer rollback to the previous installed release;
- prevent concurrent updates, make retries safe, and record who triggered and
  activated a release;
- enforce administrator authorization on the server, restrict download sources
  and output paths, limit disk use and never accept arbitrary URLs or shell
  commands.

The update worker, scheduler and admin API/UI are future implementation work,
not current features. Exact interface and authorization will be designed with
the existing application security work. Manual offline import must remain
available.

## Implementation sequence

1. Choose and document India coverage, intended languages, source version and
   compatible style. Review source/asset licenses and provenance.
2. Acquire one regional extract on a connected preparation host, verify it,
   record size/digest and compare representative locations.
3. Package archive, local style, fonts and icons; wire MapLibre PMTiles support
   and ingress range requests. Remove public map resources from the offline
   configuration.
4. Verify the full map and editing flow on Ubuntu amd64 with public egress
   blocked, including API, map labels, zoom, attribution and restart. Confirm
   fresh browsers do not rely on cached external resources.
5. Implement versioned releases, a staged manual update and rollback, then
   document transfer and consistency between LAN, EC2 and offline servers.
6. Add an authorized UI/API trigger and optional monthly scheduler only after
   access control and the safe manual update flow exist.

## Sources

- <https://docs.protomaps.com/basemaps/downloads>
- <https://docs.protomaps.com/pmtiles/cli>
- <https://docs.protomaps.com/basemaps/maplibre>
- <https://docs.protomaps.com/basemaps/localization>
- <https://docs.protomaps.com/guide/security-privacy>
