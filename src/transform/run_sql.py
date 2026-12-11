"""Run the SQL transformations layer by layer, then the data quality checks."""
import logging
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import Connection, Engine, text

from src.db import get_engine
from src.extract.constants import CONFIG_PATH
from src.extract.inegi_client import load_config
from src.load.constants import RAW_SCHEMA, RAW_TABLE
from src.transform.constants import (
    CHECKS_DIR,
    LAYERS,
    REF_INDICATORS_LAYER,
    REF_INDICATORS_TABLE,
    SQL_DIR,
)

logger = logging.getLogger(__name__)


def require_raw_data(engine: Engine) -> None:
    """Exit with a clear message if the load step hasn't populated the raw table yet."""
    raw_table = f"{RAW_SCHEMA}.{RAW_TABLE}"
    with engine.connect() as conn:
        exists = conn.execute(text("SELECT to_regclass(:t)"), {"t": raw_table}).scalar()
        has_rows = exists is not None and conn.execute(
            text(f"SELECT EXISTS (SELECT 1 FROM {raw_table})")
        ).scalar()

    if not has_rows:
        reason = "does not exist" if exists is None else "is empty"
        raise SystemExit(
            f"{raw_table} {reason}. Run the load step first: python -m src.load.to_postgres"
        )


def sql_files(folder: Path) -> list[Path]:
    """SQL files in a folder, in name order (01_, 02_, 10_...)."""
    files = sorted(folder.glob("*.sql"))
    if not files:
        raise SystemExit(f"No .sql files found in {folder}")
    return files


def seed_ref_indicators(conn: Connection, indicators: list[dict]) -> None:
    """Replace ref_indicators with the indicators in config/indicators.yml."""
    rows = [
        {
            "indicator_id": str(indicator["id"]),
            "indicator_code": indicator["name"],
            "indicator_name": indicator["label"],
        }
        for indicator in indicators
    ]
    conn.execute(text(f"DELETE FROM {REF_INDICATORS_TABLE}"))
    conn.execute(
        text(
            f"INSERT INTO {REF_INDICATORS_TABLE} (indicator_id, indicator_code, indicator_name) "
            "VALUES (:indicator_id, :indicator_code, :indicator_name)"
        ),
        rows,
    )
    logger.info("Seeded %s with %d indicator(s) from config", REF_INDICATORS_TABLE, len(rows))


def run_layer(engine: Engine, layer: str, indicators: list[dict]) -> None:
    """Run every file of a layer in a single transaction: all succeed or nothing changes."""
    with engine.begin() as conn:
        for path in sql_files(SQL_DIR / layer):
            logger.info("Running %s/%s", layer, path.name)
            conn.execute(text(path.read_text(encoding="utf-8")))
        if layer == REF_INDICATORS_LAYER:
            seed_ref_indicators(conn, indicators)


def run_checks(engine: Engine) -> None:
    """Each check returns the rows that break a rule. Any row means the check failed."""
    failed = []
    with engine.connect() as conn:
        for path in sql_files(CHECKS_DIR):
            rows = conn.execute(text(path.read_text(encoding="utf-8"))).fetchall()
            if rows:
                logger.error(
                    "Check %s failed with %d row(s). First: %s", path.stem, len(rows), rows[0]
                )
                failed.append(path.stem)
            else:
                logger.info("Check %s passed", path.stem)

    if failed:
        raise SystemExit(f"{len(failed)} data quality check(s) failed: {', '.join(failed)}")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    load_dotenv()

    indicators = load_config(CONFIG_PATH)
    engine = get_engine()
    require_raw_data(engine)
    for layer in LAYERS:
        run_layer(engine, layer, indicators)
    run_checks(engine)
    logger.info("Transformations finished.")


if __name__ == "__main__":
    main()
