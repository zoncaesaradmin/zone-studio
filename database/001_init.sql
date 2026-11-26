CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA api;
CREATE ROLE zone_dev NOLOGIN;
CREATE ROLE zone_authenticator LOGIN NOINHERIT;
\getenv zone_password ZONE_AUTH_PASSWORD
SELECT format('ALTER ROLE zone_authenticator PASSWORD %L', :'zone_password') \gexec
GRANT zone_dev TO zone_authenticator;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA api TO zone_dev;
CREATE TABLE public.zones (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 120),
  description text NOT NULL DEFAULT '',
  boundary geometry(MultiPolygon, 4326) NOT NULL CHECK (NOT ST_IsEmpty(boundary) AND ST_IsValid(boundary)),
  revision integer NOT NULL DEFAULT 1,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX zones_boundary_gix ON public.zones USING gist(boundary);
CREATE INDEX zones_geography_gix ON public.zones USING gist((boundary::geography));
CREATE VIEW api.zones AS SELECT id, name, description, revision, created_at, updated_at,
  ST_AsGeoJSON(boundary)::json AS geometry,
  ST_AsGeoJSON(ST_Centroid(boundary))::json AS centroid,
  ST_AsGeoJSON(ST_PointOnSurface(boundary))::json AS representative_point,
  ST_Area(boundary::geography) AS area_sq_m,
  ST_Perimeter(boundary::geography) AS perimeter_m
FROM public.zones;
GRANT SELECT ON api.zones TO zone_dev;
CREATE FUNCTION api.save_zone(p_name text, p_description text, p_geometry jsonb, p_id uuid DEFAULT NULL, p_revision integer DEFAULT NULL)
RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, public AS $$
DECLARE shape geometry; result uuid;
BEGIN
  IF p_geometry->>'type' NOT IN ('Polygon', 'MultiPolygon') THEN RAISE EXCEPTION 'Boundary must be a Polygon or MultiPolygon'; END IF;
  shape := ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(p_geometry),4326));
  IF ST_NDims(shape) <> 2 OR ST_IsEmpty(shape) OR NOT ST_IsValid(shape) OR ST_NPoints(shape) > 10000 THEN RAISE EXCEPTION 'Invalid boundary: %', ST_IsValidReason(shape); END IF;
  IF ST_XMin(shape) < -180 OR ST_XMax(shape) > 180 OR ST_YMin(shape) < -90 OR ST_YMax(shape) > 90 THEN RAISE EXCEPTION 'Coordinates are out of range'; END IF;
  IF p_id IS NULL THEN
    INSERT INTO public.zones(name, description, boundary) VALUES(p_name, coalesce(p_description,''), shape) RETURNING id INTO result;
  ELSE
    UPDATE public.zones SET name=p_name, description=coalesce(p_description,''), boundary=shape, revision=revision+1, updated_at=now() WHERE id=p_id AND revision=p_revision RETURNING id INTO result;
    IF result IS NULL THEN RAISE EXCEPTION 'Zone not found or revision conflict'; END IF;
  END IF;
  RETURN result;
END $$;
CREATE FUNCTION api.identify(p_lat double precision, p_lon double precision) RETURNS SETOF api.zones LANGUAGE sql STABLE AS $$
  SELECT v.* FROM api.zones v JOIN public.zones z USING(id) WHERE p_lat BETWEEN -90 AND 90 AND p_lon BETWEEN -180 AND 180 AND ST_Covers(z.boundary, ST_SetSRID(ST_MakePoint(p_lon,p_lat),4326));
$$;
CREATE FUNCTION api.nearby(p_lat double precision, p_lon double precision, p_radius_m double precision) RETURNS SETOF api.zones LANGUAGE sql STABLE AS $$
  SELECT v.* FROM api.zones v JOIN public.zones z USING(id) WHERE p_lat BETWEEN -90 AND 90 AND p_lon BETWEEN -180 AND 180 AND p_radius_m BETWEEN 0 AND 50000 AND ST_DWithin(z.boundary::geography, ST_SetSRID(ST_MakePoint(p_lon,p_lat),4326)::geography, p_radius_m);
$$;
GRANT SELECT ON public.zones TO zone_dev;
REVOKE ALL ON FUNCTION api.save_zone(text,text,jsonb,uuid,integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION api.save_zone(text,text,jsonb,uuid,integer), api.identify(double precision,double precision), api.nearby(double precision,double precision,double precision) TO zone_dev;
