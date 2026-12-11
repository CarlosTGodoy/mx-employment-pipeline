-- Negative counts, non-quarterly periods, non-integer values, or missing values
-- outside Q2 2020 (ENOE fieldwork was suspended during COVID-19).
-- Expected result: 0 rows.
SELECT indicator_id, geo_code, raw_time_period, raw_obs_value, year, quarter, persons
FROM staging.stg_employment_observations
WHERE persons < 0
   OR quarter IS NULL
   OR (NOT is_missing AND persons IS NULL)
   OR (is_missing AND NOT (year = 2020 AND quarter = 2));
