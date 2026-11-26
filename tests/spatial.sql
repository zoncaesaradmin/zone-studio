-- Run in a disposable or development database. Changes are rolled back.
BEGIN;
DO $$
DECLARE
  zone_id uuid;
  bad_rejected boolean := false;
  conflict_rejected boolean := false;
  zone_shape jsonb := '{"type":"Polygon","coordinates":[[[73.0,18.0],[73.01,18.0],[73.01,18.01],[73.0,18.01],[73.0,18.0]]]}'::jsonb;
BEGIN
  zone_id := api.save_zone('Test polygon', '', zone_shape);
  IF NOT EXISTS (SELECT 1 FROM api.identify(18.005, 73.005) WHERE id = zone_id) THEN
    RAISE EXCEPTION 'inside point did not match';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM api.identify(18.0, 73.0) WHERE id = zone_id) THEN
    RAISE EXCEPTION 'boundary point did not match';
  END IF;
  IF EXISTS (SELECT 1 FROM api.identify(19.0, 74.0) WHERE id = zone_id) THEN
    RAISE EXCEPTION 'outside point unexpectedly matched';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM api.nearby(18.005, 73.005, 100) WHERE id = zone_id) THEN
    RAISE EXCEPTION 'nearby query did not match';
  END IF;
  BEGIN
    PERFORM api.save_zone('Bad', '', '{"type":"Polygon","coordinates":[[[0,0],[1,1],[1,0],[0,1],[0,0]]]}'::jsonb);
  EXCEPTION WHEN OTHERS THEN bad_rejected := true;
  END;
  IF NOT bad_rejected THEN RAISE EXCEPTION 'self-intersecting polygon accepted'; END IF;
  BEGIN
    PERFORM api.save_zone('Conflict', '', zone_shape, zone_id, 99);
  EXCEPTION WHEN OTHERS THEN conflict_rejected := true;
  END;
  IF NOT conflict_rejected THEN RAISE EXCEPTION 'stale revision accepted'; END IF;
  IF api.export_zones()->>'type' <> 'FeatureCollection' THEN
    RAISE EXCEPTION 'export was not GeoJSON';
  END IF;
END $$;
ROLLBACK;
