"""Load raw INEGI JSON files into PostgreSQL (raw schema)."""
import json
import logging
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import Engine, MetaData, Table, delete, func, text
from sqlalchemy.dialects.postgresql import insert

from src.db import get_engine
from src.extract.constants import CONFIG_PATH, DEFAULT_AREA, RAW_DIR
from src.extract.inegi_client import load_config
from src.load.constants import (
    DDL_FILES,
    OBSERVATION_COLUMNS,
    PRIMARY_KEY,
    RAW_SCHEMA,
    RAW_TABLE,
    SERIES_COLUMNS,
    TABLE_COLUMNS,
)

logger = logging.getLogger(__name__)


def configured_prefixes(config_path: Path) -> set[str]:
    """Filename prefixes (source_indicator_area) for every indicator/area in the config."""
    return {
        f"{indicator['source']}_{indicator['id']}_{area}"
        for indicator in load_config(config_path)
        for area in indicator.get("areas") or [DEFAULT_AREA]
    }


def latest_raw_files(raw_dir: Path, wanted: set[str]) -> list[Path]:
    """Return the newest file for each configured source/indicator/area.

    Filenames look like BISE_6200093973_0_20261125T205618Z.json, so sorting by name
    puts the most recent timestamp last for each prefix. Files whose prefix is not in
    `wanted` (indicators or areas removed from the config) are ignored.
    """
    latest: dict[str, Path] = {}
    for path in sorted(raw_dir.glob("*.json")):
        prefix = path.stem.rsplit("_", 1)[0]  # BISE_6200093973_0
        if prefix in wanted:
            latest[prefix] = path

    # Every configured indicator must have a file: the load replaces the whole table,
    # so a missing file would silently delete that indicator's rows.
    missing = sorted(wanted - latest.keys())
    if missing:
        raise SystemExit(
            f"No raw file for: {', '.join(missing)}. Run the extract step first."
        )
    return [latest[prefix] for prefix in sorted(latest)]


def parse_file(path: Path) -> pd.DataFrame:
    """Flatten one API response into one row per observation.

    Raises ValueError (naming the file) if the file has no usable observations
    or if any row is missing a primary-key value.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path.name}: invalid JSON ({exc})") from None

    series_list = data.get("Series") if isinstance(data, dict) else None
    if not isinstance(series_list, list) or not series_list:
        raise ValueError(f"{path.name}: no 'Series' list")

    frames = []
    for position, series in enumerate(series_list, start=1):
        observations = series.get("OBSERVATIONS") if isinstance(series, dict) else None
        if not isinstance(observations, list) or not observations:
            logger.warning("%s: series #%d has no observations, skipping", path.name, position)
            continue

        # reindex guarantees every expected column exists: a field the API left out
        # becomes NaN instead of raising KeyError further down.
        df = (
            pd.DataFrame(observations)
            .reindex(columns=list(OBSERVATION_COLUMNS))
            .rename(columns=OBSERVATION_COLUMNS)
        )
        for api_field, column in SERIES_COLUMNS.items():
            df[column] = series.get(api_field)
        frames.append(df)

    if not frames:
        raise ValueError(f"{path.name}: no series with observations")

    df = pd.concat(frames, ignore_index=True)
    df["source_file"] = path.name
    df = df[TABLE_COLUMNS]

    if df[PRIMARY_KEY].isna().any().any():
        raise ValueError(f"{path.name}: rows with empty key columns")
    if df.duplicated(subset=PRIMARY_KEY).any():
        raise ValueError(f"{path.name}: duplicated {PRIMARY_KEY} rows")

    # pandas represents missing values as NaN; the database needs None (NULL).
    return df.astype(object).where(df.notna(), None)


def run_ddl(engine: Engine, files: list[Path]) -> None:
    """Create schemas and tables if they don't exist yet."""
    with engine.begin() as conn:
        for path in files:
            conn.execute(text(path.read_text(encoding="utf-8")))


def replace_with_latest(engine: Engine, frames: dict[str, pd.DataFrame]) -> None:
    """Make the table match exactly the given files, in a single transaction.

    1. Upsert every row (insert new keys, update existing ones). Updated rows get
       the current file in `source_file`.
    2. Delete every row whose `source_file` is not one of the current files: those
       are keys the latest download no longer contains (revised or removed by INEGI,
       or indicators dropped from the config).

    If anything fails, the transaction rolls back and the table is left as it was.
    """
    table = Table(RAW_TABLE, MetaData(), schema=RAW_SCHEMA, autoload_with=engine)
    stmt = insert(table)
    updates = {col: stmt.excluded[col] for col in TABLE_COLUMNS if col not in PRIMARY_KEY}
    updates["loaded_at"] = func.now()
    stmt = stmt.on_conflict_do_update(index_elements=PRIMARY_KEY, set_=updates)

    with engine.begin() as conn:
        for file_name, df in frames.items():
            conn.execute(stmt, df.to_dict(orient="records"))
            logger.info("Upserted %d rows from %s", len(df), file_name)

        deleted = conn.execute(
            delete(table).where(table.c.source_file.not_in(list(frames)))
        ).rowcount
        logger.info("Deleted %d rows not present in the latest download", deleted)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    load_dotenv()

    files = latest_raw_files(RAW_DIR, configured_prefixes(CONFIG_PATH))

    # Parse everything before touching the database, so a bad file changes nothing.
    frames = {path.name: parse_file(path) for path in files}

    engine = get_engine()
    run_ddl(engine, DDL_FILES)
    replace_with_latest(engine, frames)


if __name__ == "__main__":
    main()
