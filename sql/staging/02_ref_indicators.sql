-- Reference table: INEGI indicator IDs -> readable names.
-- Rows are seeded from config/indicators.yml by src/transform/run_sql.py.
-- New columns: add them here AND as ALTER TABLE ... ADD COLUMN IF NOT EXISTS below,
-- because CREATE TABLE IF NOT EXISTS skips tables that already exist.
CREATE TABLE IF NOT EXISTS staging.ref_indicators (
    indicator_id    TEXT PRIMARY KEY,
    indicator_code  TEXT NOT NULL UNIQUE,
    indicator_name  TEXT NOT NULL
);
