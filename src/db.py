"""Database connection helpers."""
import os

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, Engine


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise SystemExit(f"{name} is not set. Add it to your .env file.")
    return value


def get_engine() -> Engine:
    """Build a SQLAlchemy engine from the POSTGRES_* environment variables."""
    # URL.create escapes special characters in the password, unlike an f-string URL.
    url = URL.create(
        drivername="postgresql+psycopg2",
        username=_require_env("POSTGRES_USER"),
        password=_require_env("POSTGRES_PASSWORD"),
        host=os.getenv("POSTGRES_HOST") or "localhost",
        port=int(os.getenv("POSTGRES_PORT") or "5434"),
        database=_require_env("POSTGRES_DB"),
    )
    return create_engine(url)
