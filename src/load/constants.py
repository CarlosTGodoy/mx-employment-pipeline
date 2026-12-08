"""Constants for the load step (raw JSON -> PostgreSQL)."""
from src.extract.constants import PROJECT_ROOT

# --- DDL ---
SQL_DIR = PROJECT_ROOT / "sql"
DDL_FILES = [SQL_DIR / "00_schemas.sql", SQL_DIR / "raw" / "inegi_observations.sql"]

# --- Target table ---
RAW_SCHEMA = "raw"
RAW_TABLE = "inegi_observations"
PRIMARY_KEY = ["indicator_id", "geo_code", "time_period"]

# API field -> column name in raw.inegi_observations
OBSERVATION_COLUMNS = {
    "COBER_GEO": "geo_code",
    "TIME_PERIOD": "time_period",
    "OBS_VALUE": "obs_value",
    "OBS_EXCEPTION": "obs_exception",
    "OBS_STATUS": "obs_status",
}
SERIES_COLUMNS = {
    "INDICADOR": "indicator_id",
    "FREQ": "freq",
    "UNIT": "unit",
    "LASTUPDATE": "source_last_update",
}
TABLE_COLUMNS = [*PRIMARY_KEY, "obs_value", "obs_exception", "obs_status",
                 "freq", "unit", "source_last_update", "source_file"]
