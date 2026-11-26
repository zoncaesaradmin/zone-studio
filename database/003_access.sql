-- Separate the anonymous read role from the proxy-authenticated editor role.
DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'zone_reader') THEN
    CREATE ROLE zone_reader NOLOGIN;
  END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'zone_editor') THEN
    CREATE ROLE zone_editor NOLOGIN;
  END IF;
END $$;
GRANT zone_reader, zone_editor TO zone_authenticator;
GRANT zone_reader TO zone_editor;
REVOKE zone_dev FROM zone_authenticator;
GRANT USAGE ON SCHEMA api TO zone_reader, zone_editor;
GRANT SELECT ON public.zones, api.zones TO zone_reader;
REVOKE ALL ON FUNCTION api.identify(double precision,double precision),
  api.nearby(double precision,double precision,double precision),
  api.export_zones() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION api.identify(double precision,double precision),
  api.nearby(double precision,double precision,double precision),
  api.export_zones() TO zone_reader;
GRANT EXECUTE ON FUNCTION api.save_zone(text,text,jsonb,uuid,integer) TO zone_editor;
NOTIFY pgrst, 'reload schema';
