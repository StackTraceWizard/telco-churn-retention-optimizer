
"""
config.py
---------
Central configuration for project paths, business assumptions and database settings.

All monetary values are in USD, matching the IBM Telco Customer Churn dataset.
"""

import os
from pathlib import Path
from urllib.parse import quote_plus


# Project paths
ROOT = Path(__file__).resolve().parents[1]

RAW_FILE = ROOT / "data" / "raw" / "Telco-Customer-Churn.csv"
PROCESSED_DIR = ROOT / "data" / "processed"
POWERBI_DATA_DIR = ROOT / "powerbi" / "data"
FIGURES_DIR = ROOT / "reports" / "figures"
EXCEL_FILE = ROOT / "excel" / "Retention_Budget_Optimizer.xlsx"

for directory in (PROCESSED_DIR, POWERBI_DATA_DIR, FIGURES_DIR):
    directory.mkdir(parents=True, exist_ok=True)


# Business assumptions
# These values are assumptions, not measured campaign results.
GROSS_MARGIN = 0.60
HORIZON_MONTHS = 12

HIGH_RISK_CUTOFF = 0.50
MEDIUM_RISK_CUTOFF = 0.25

# Offer format: offer_id, name, targeting driver, cost, assumed save rate
OFFERS = [
    (1, "Free Tech Support + Security (6 months)",
     "No tech support or online security", 30.0, 0.25),

    (2, "1-Year Contract with 10% Discount",
     "Short tenure on month-to-month plan", 45.0, 0.30),

    (3, "Price Lock + Loyalty Discount",
     "High monthly bill", 35.0, 0.30),

    (4, "Autopay Switch Credit",
     "Pays by electronic check", 10.0, 0.15),

    (5, "Courtesy Check-in Call",
     "General churn risk", 5.0, 0.08),
]


# Model settings
RANDOM_STATE = 42
TEST_SIZE = 0.20
CV_FOLDS = 5


# MySQL connection settings
# Set these as environment variables before running the pipeline.
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "churn_retention")

if not 1 <= DB_PORT <= 65535:
    raise ValueError("DB_PORT must be between 1 and 65535.")


def db_url(with_database: bool = True) -> str:
    """Build a SQLAlchemy connection URL for MySQL via PyMySQL."""
    username = quote_plus(DB_USER)
    password = quote_plus(DB_PASSWORD)

    base = f"mysql+pymysql://{username}:{password}@{DB_HOST}:{DB_PORT}"

    if with_database:
        return f"{base}/{quote_plus(DB_NAME)}"

    return base
