# Generic package catalog (YAML document; filename intentionally product-neutral).
# Keep product variants and their exact component sets here rather than in
# deployment code. A profile's component list is the package/deployment set;
# there is no per-component enabled flag.
schema: catalog/v1
service_id: geo-zone
install_dir: ~/.geo-zone

components:
  editor:
    description: Browser editor and geographic API service
  spatial-database:
    description: PostgreSQL with PostGIS spatial storage
  data-api:
    description: Database-backed HTTP API service
  ingress:
    description: Kubernetes ingress, routing and TLS entry point
  auth-service:
    description: Self-hosted SuperTokens authentication service
  backups:
    description: Local PostgreSQL backup service and timer

profiles:
  standalone:
    description: Self-contained Kubernetes deployment with local authentication
    components:
      - editor
      - spatial-database
      - data-api
      - ingress
      - auth-service
      - backups
