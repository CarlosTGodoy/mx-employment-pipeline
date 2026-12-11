-- Clean, typed version of raw.inegi_observations. One row per indicator / area / quarter.
-- CREATE OR REPLACE keeps dependent views; columns can only be added at the end.
CREATE OR REPLACE VIEW staging.stg_employment_observations AS
WITH parsed AS (
    SELECT
        indicator_id,
        -- LPAD also truncates longer codes ('01001' -> '01'), so only pad short ones.
        CASE WHEN LENGTH(geo_code) < 2
             THEN LPAD(geo_code, 2, '0')
             ELSE geo_code END                         AS geo_code,
        CASE WHEN time_period ~ '^\d{4}/0[1-4]$'
             THEN SPLIT_PART(time_period, '/', 1)::INT END AS year,
        CASE WHEN time_period ~ '^\d{4}/0[1-4]$'
             THEN SPLIT_PART(time_period, '/', 2)::INT END AS quarter,
        time_period,
        NULLIF(TRIM(obs_value), '')                    AS obs_value,
        CASE WHEN TRIM(obs_value) ~ '^-?\d+(\.\d+)?$'
             THEN TRIM(obs_value)::NUMERIC END         AS obs_numeric,
        obs_exception,
        loaded_at
    FROM raw.inegi_observations
),
typed AS (
    SELECT
        parsed.*,
        -- Decimals become NULL instead of being rounded: only counts of persons belong here.
        CASE WHEN obs_numeric = TRUNC(obs_numeric)
             THEN obs_numeric::BIGINT END              AS persons
    FROM parsed
)
SELECT
    p.indicator_id,
    i.indicator_code,
    p.geo_code,
    g.geo_name,
    g.geo_level,
    p.year,
    p.quarter,
    MAKE_DATE(p.year, p.quarter * 3 - 2, 1)            AS period_start,
    p.persons,
    p.obs_value IS NULL                                AS is_missing,
    p.obs_exception,
    p.loaded_at,
    p.time_period                                      AS raw_time_period,
    p.obs_value                                        AS raw_obs_value
FROM typed AS p
LEFT JOIN staging.ref_indicators AS i ON i.indicator_id = p.indicator_id
LEFT JOIN staging.ref_geo_areas  AS g ON g.geo_code = p.geo_code;
