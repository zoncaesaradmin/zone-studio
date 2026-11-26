CREATE FUNCTION api.export_zones() RETURNS jsonb
LANGUAGE sql STABLE AS $$
  SELECT jsonb_build_object(
    'type', 'FeatureCollection',
    'features', COALESCE(jsonb_agg(jsonb_build_object(
      'type', 'Feature',
      'id', z.id,
      'geometry', ST_AsGeoJSON(z.boundary)::jsonb,
      'properties', jsonb_build_object('name', z.name, 'description', z.description,
        'revision', z.revision, 'area_sq_m', ST_Area(z.boundary::geography),
        'perimeter_m', ST_Perimeter(z.boundary::geography))
    ) ORDER BY z.name, z.id), '[]'::jsonb)
  ) FROM public.zones z;
$$;
GRANT EXECUTE ON FUNCTION api.export_zones() TO zone_dev;
