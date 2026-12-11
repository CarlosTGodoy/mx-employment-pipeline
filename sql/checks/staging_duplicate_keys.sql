-- More than one row for the same indicator / area / quarter.
-- Invalid periods (quarter IS NULL) are reported by staging_invalid_values instead.
-- Expected result: 0 rows.
SELECT indicator_id, geo_code, year, quarter, COUNT(*) AS row_count
FROM staging.stg_employment_observations
WHERE quarter IS NOT NULL
GROUP BY indicator_id, geo_code, year, quarter
HAVING COUNT(*) > 1;
