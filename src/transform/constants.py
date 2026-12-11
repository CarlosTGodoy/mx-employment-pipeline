"""Constants for the transform step (SQL layers and data quality checks)."""
from src.extract.constants import PROJECT_ROOT

# --- SQL ---
SQL_DIR = PROJECT_ROOT / "sql"
LAYERS = ["staging"]  # "marts" is added in the next step
CHECKS_DIR = SQL_DIR / "checks"

# --- Reference data seeded from config/indicators.yml ---
REF_INDICATORS_LAYER = "staging"  # Seeded in the same transaction as this layer
REF_INDICATORS_TABLE = "staging.ref_indicators"
