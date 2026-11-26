CREATE TABLE IF NOT EXISTS public.zone_schema_migrations (
  version text PRIMARY KEY,
  applied_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO public.zone_schema_migrations(version)
VALUES ('001_init.sql'), ('002_export.sql'), ('003_access.sql'), ('004_migration_history.sql')
ON CONFLICT DO NOTHING;
REVOKE ALL ON public.zone_schema_migrations FROM PUBLIC;
