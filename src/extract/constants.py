"""Constants for the INEGI extraction step."""
from pathlib import Path

# --- INEGI Indicators API ---
BASE_URL = "https://www.inegi.org.mx/app/api/indicadores/desarrolladores/jsonxml/INDICATOR"
API_VERSION = "2.0"
RECENT_ONLY = "false"  # "false" = full history; "true" = latest observation only
DEFAULT_AREA = "00"  # National total ("0" returns national + all 32 states)
DEFAULT_SOURCE = "BIE"
DEFAULT_LANGUAGE = "es"
TOKEN_ENV_VAR = "INEGI_TOKEN"

# --- HTTP ---
REQUEST_TIMEOUT_SECONDS = 30
RETRY_TOTAL = 3
RETRY_BACKOFF_FACTOR = 2
RETRY_STATUS_CODES = (429, 500, 502, 503, 504)

# --- Config validation ---
REQUIRED_INDICATOR_KEYS = ("id", "name", "label", "source")

# --- Paths ---
PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CONFIG_PATH = PROJECT_ROOT / "config" / "indicators.yml"
