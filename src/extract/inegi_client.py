"""Client for INEGI's Indicators API. Downloads indicators and stores raw JSON."""
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.extract.constants import (
    API_VERSION,
    BASE_URL,
    CONFIG_PATH,
    DEFAULT_AREA,
    DEFAULT_LANGUAGE,
    DEFAULT_SOURCE,
    PROJECT_ROOT,
    RAW_DIR,
    RECENT_ONLY,
    REQUEST_TIMEOUT_SECONDS,
    REQUIRED_INDICATOR_KEYS,
    RETRY_BACKOFF_FACTOR,
    RETRY_STATUS_CODES,
    RETRY_TOTAL,
    TOKEN_ENV_VAR,
)

logger = logging.getLogger(__name__)


class InegiApiError(RuntimeError):
    """Raised when an INEGI request fails. Messages never include the token."""


def build_session() -> requests.Session:
    """HTTP session with automatic retries and exponential backoff."""
    retry = Retry(
        total=RETRY_TOTAL,
        backoff_factor=RETRY_BACKOFF_FACTOR,
        status_forcelist=RETRY_STATUS_CODES,
        allowed_methods=["GET"],
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def load_config(path: Path) -> list[dict]:
    """Load and validate the indicators list from the YAML config."""
    try:
        config = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except FileNotFoundError:
        raise SystemExit(f"Config file not found: {path}") from None
    except yaml.YAMLError as exc:
        raise SystemExit(f"{path.name}: invalid YAML: {exc}") from None

    indicators = config.get("indicators") if isinstance(config, dict) else None
    if not isinstance(indicators, list) or not indicators:
        raise SystemExit(f"{path.name}: expected a non-empty 'indicators' list.")

    for position, indicator in enumerate(indicators, start=1):
        if not isinstance(indicator, dict):
            raise SystemExit(f"{path.name}: indicator #{position} must be a mapping.")
        missing = [key for key in REQUIRED_INDICATOR_KEYS if not indicator.get(key)]
        if missing:
            raise SystemExit(
                f"{path.name}: indicator #{position} is missing: {', '.join(missing)}"
            )
    return indicators


def fetch_indicator(
    session: requests.Session,
    token: str,
    indicator_id: str,
    area: str = DEFAULT_AREA,
    source: str = DEFAULT_SOURCE,
    language: str = DEFAULT_LANGUAGE,
) -> dict:
    """Download one indicator series from INEGI and return the parsed JSON."""
    # INEGI requires the token in the URL path, so the URL must never be logged or raised.
    url = (
        f"{BASE_URL}/{indicator_id}/{language}/{area}/{RECENT_ONLY}"
        f"/{source}/{API_VERSION}/{token}"
    )
    context = f"indicator={indicator_id} area={area} source={source}"
    logger.info("Fetching %s", context)

    try:
        response = session.get(url, params={"type": "json"}, timeout=REQUEST_TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        # `from None` drops the original exception, whose message contains the URL.
        raise InegiApiError(f"Request failed for {context}: {type(exc).__name__}") from None

    if not response.ok:
        # Don't use raise_for_status(): its message includes the URL.
        raise InegiApiError(f"HTTP {response.status_code} for {context}")

    try:
        data = response.json()
    except ValueError:
        raise InegiApiError(f"Response is not valid JSON for {context}") from None

    if not isinstance(data, dict) or not data.get("Series"):
        raise InegiApiError(f"Response has no 'Series' data for {context}")
    return data


def save_raw(data: dict, indicator_id: str, area: str, source: str) -> Path:
    """Write the raw API response to data/raw with a UTC timestamp in the filename."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = RAW_DIR / f"{source}_{indicator_id}_{area}_{timestamp}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("Saved %s", path.relative_to(PROJECT_ROOT))
    return path


def main() -> None:
    """Download every indicator/area in the config; exit non-zero if any failed."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    # urllib3 logs the full URL (including the token) on retries.
    logging.getLogger("urllib3").setLevel(logging.ERROR)
    load_dotenv()

    token = os.getenv(TOKEN_ENV_VAR)
    if not token:
        raise SystemExit(f"{TOKEN_ENV_VAR} is not set. Add it to your .env file.")

    indicators = load_config(CONFIG_PATH)
    failures = []

    with build_session() as session:
        for indicator in indicators:
            indicator_id, source = str(indicator["id"]), str(indicator["source"])
            for area in indicator.get("areas") or [DEFAULT_AREA]:
                area = str(area)
                try:
                    data = fetch_indicator(session, token, indicator_id, area, source)
                    save_raw(data, indicator_id, area, source)
                except InegiApiError as exc:
                    logger.error("%s", exc)
                    failures.append(f"{indicator_id}/{area}")
                except OSError as exc:
                    # A failed write must not abort the remaining downloads.
                    logger.error("Could not save %s/%s: %s", indicator_id, area, exc)
                    failures.append(f"{indicator_id}/{area}")

    if failures:
        raise SystemExit(f"{len(failures)} download(s) failed: {', '.join(failures)}")
    logger.info("All downloads succeeded.")


if __name__ == "__main__":
    main()
