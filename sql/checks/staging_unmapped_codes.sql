-- Rows whose indicator or geographic code is missing from the reference tables.
-- Expected result: 0 rows.
SELECT DISTINCT indicator_id, geo_code
FROM staging.stg_employment_observations
WHERE indicator_code IS NULL
   OR geo_name IS NULL;
