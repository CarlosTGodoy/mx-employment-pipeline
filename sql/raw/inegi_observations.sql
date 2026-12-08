CREATE TABLE IF NOT EXISTS raw.inegi_observations (
    indicator_id        TEXT        NOT NULL,
    geo_code            TEXT        NOT NULL,
    time_period         TEXT        NOT NULL,
    obs_value           TEXT,
    obs_exception       TEXT,
    obs_status          TEXT,
    freq                TEXT,
    unit                TEXT,
    source_last_update  TEXT,
    source_file         TEXT        NOT NULL,
    loaded_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (indicator_id, geo_code, time_period)
);
