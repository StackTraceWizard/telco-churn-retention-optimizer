
"""
02_load_to_mysql.py

Loads processed customer data into MySQL and creates reporting views.

Run:
    python python/02_load_to_mysql.py
"""

import re
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

import config as cfg


SQL_DIR = cfg.ROOT / "sql"

SCHEMA_FILE = SQL_DIR / "01_schema.sql"
VIEWS_FILE = SQL_DIR / "03_views.sql"

CUSTOMERS_FILE = cfg.PROCESSED_DIR / "customers_clean.csv"
SCORES_FILE = cfg.PROCESSED_DIR / "customer_scores.csv"
OFFERS_FILE = cfg.PROCESSED_DIR / "offers.csv"


CUSTOMER_COLUMNS = [
    "customer_id",
    "gender",
    "senior_citizen",
    "partner",
    "dependents",
    "tenure_months",
    "tenure_band",
    "contract",
    "paperless_billing",
    "payment_method",
    "monthly_charges",
    "total_charges",
    "churn_flag",
]

SERVICE_COLUMNS = [
    "customer_id",
    "phone_service",
    "multiple_lines",
    "internet_service",
    "online_security",
    "online_backup",
    "device_protection",
    "tech_support",
    "streaming_tv",
    "streaming_movies",
    "num_addon_services",
]

SCORE_COLUMNS = [
    "customer_id",
    "churn_probability",
    "risk_tier",
    "value_12m",
    "value_tier",
    "segment",
    "expected_loss_12m",
    "offer_id",
]

OFFER_COLUMNS = [
    "offer_id",
    "offer_name",
    "driver",
    "cost_per_customer",
    "assumed_save_rate",
]


def run_sql_file(engine, path: Path) -> None:
    """Execute statements from a project SQL file."""

    if not path.exists():
        raise FileNotFoundError(f"SQL file not found: {path}")

    raw_sql = path.read_text(encoding="utf-8")

    # Remove full-line SQL comments before splitting statements.
    raw_sql = re.sub(
        r"(?m)^\s*--.*$",
        "",
        raw_sql,
    )

    statements = [
        statement.strip()
        for statement in raw_sql.split(";")
        if statement.strip()
    ]

    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))

    print(f"Executed {path.name} ({len(statements)} statements).")


def load_csv_files() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Read and validate the processed CSV files."""

    files = [CUSTOMERS_FILE, SCORES_FILE, OFFERS_FILE]

    for file_path in files:
        if not file_path.exists():
            raise FileNotFoundError(
                f"Required processed file not found: {file_path}"
            )

    customers = pd.read_csv(CUSTOMERS_FILE)
    scores = pd.read_csv(SCORES_FILE)
    offers = pd.read_csv(OFFERS_FILE)

    required_columns = {
        "customers": (customers, CUSTOMER_COLUMNS + SERVICE_COLUMNS),
        "customer_scores": (scores, SCORE_COLUMNS),
        "offers": (offers, OFFER_COLUMNS),
    }

    for table_name, (data, columns) in required_columns.items():
        missing = sorted(set(columns) - set(data.columns))

        if missing:
            raise ValueError(
                f"{table_name} CSV is missing columns: {missing}"
            )

    if customers.empty or scores.empty or offers.empty:
        raise ValueError("One or more processed CSV files are empty.")

    return customers, scores, offers


def validate_data(
    customers: pd.DataFrame,
    scores: pd.DataFrame,
    offers: pd.DataFrame,
) -> None:
    """Check keys, relationships and important data constraints."""

    customer_ids = customers["customer_id"]
    score_ids = scores["customer_id"]

    if customer_ids.isna().any() or score_ids.isna().any():
        raise ValueError("Customer IDs cannot be missing.")

    if customer_ids.duplicated().any():
        raise ValueError("Duplicate customer IDs found.")

    if score_ids.duplicated().any():
        raise ValueError("Duplicate customer IDs found in scores.")

    if offers["offer_id"].isna().any():
        raise ValueError("Offer IDs cannot be missing.")

    if offers["offer_id"].duplicated().any():
        raise ValueError("Duplicate offer IDs found.")

    for table_name, data, columns in [
        ("customers", customers, CUSTOMER_COLUMNS + SERVICE_COLUMNS),
        ("customer_scores", scores, SCORE_COLUMNS),
        ("offers", offers, OFFER_COLUMNS),
    ]:
        if data[columns].isna().any().any():
            raise ValueError(
                f"{table_name} contains missing values."
            )

    if set(customer_ids) != set(score_ids):
        raise ValueError(
            "Customer IDs in customers and scores do not match."
        )

    if not scores["offer_id"].isin(offers["offer_id"]).all():
        raise ValueError("Customer scores contain invalid offer IDs.")

    if not customers["senior_citizen"].isin([0, 1]).all():
        raise ValueError("Invalid senior_citizen values.")

    if not customers["churn_flag"].isin([0, 1]).all():
        raise ValueError("Invalid churn_flag values.")

    if not customers["tenure_months"].between(0, 72).all():
        raise ValueError("Customer tenure must be between 0 and 72.")

    if not customers["num_addon_services"].between(0, 6).all():
        raise ValueError("Invalid number of add-on services.")

    if not scores["churn_probability"].between(0, 1).all():
        raise ValueError("Invalid churn probabilities.")

    if not scores["value_12m"].ge(0).all():
        raise ValueError("Customer values cannot be negative.")

    if not scores["expected_loss_12m"].ge(0).all():
        raise ValueError("Expected loss cannot be negative.")

    if not offers["assumed_save_rate"].between(0, 1).all():
        raise ValueError("Invalid offer save rates.")

    if not offers["cost_per_customer"].ge(0).all():
        raise ValueError("Offer costs cannot be negative.")

    print("Pre-load data validation passed.")


def load_tables(
    engine,
    customers: pd.DataFrame,
    scores: pd.DataFrame,
    offers: pd.DataFrame,
) -> None:
    """Load tables in foreign-key dependency order."""

    load_options = {
        "if_exists": "append",
        "index": False,
        "chunksize": 1000,
        "method": "multi",
    }

    print("\nLoading data into MySQL...")

    with engine.begin() as connection:
        offers[OFFER_COLUMNS].to_sql(
            "offers",
            connection,
            **load_options,
        )

        customers[CUSTOMER_COLUMNS].to_sql(
            "customers",
            connection,
            **load_options,
        )

        customers[SERVICE_COLUMNS].to_sql(
            "services",
            connection,
            **load_options,
        )

        scores[SCORE_COLUMNS].to_sql(
            "customer_scores",
            connection,
            **load_options,
        )

    print("All four tables loaded successfully.")


def verify_database(
    engine,
    customers: pd.DataFrame,
    scores: pd.DataFrame,
    offers: pd.DataFrame,
) -> None:
    """Verify row counts and relationships after loading."""

    expected_counts = {
        "offers": len(offers),
        "customers": len(customers),
        "services": len(customers),
        "customer_scores": len(scores),
    }

    print("\nDatabase verification:")

    with engine.connect() as connection:
        for table_name, expected_count in expected_counts.items():
            actual_count = connection.execute(
                text(f"SELECT COUNT(*) FROM {table_name}")
            ).scalar_one()

            print(f"{table_name:18s} {actual_count:>8,} rows")

            if actual_count != expected_count:
                raise ValueError(
                    f"Row count mismatch in {table_name}. "
                    f"Expected {expected_count}, got {actual_count}."
                )

        checks = {
            "orphan service rows": """
                SELECT COUNT(*)
                FROM services s
                LEFT JOIN customers c
                    ON s.customer_id = c.customer_id
                WHERE c.customer_id IS NULL
            """,
            "orphan score rows": """
                SELECT COUNT(*)
                FROM customer_scores s
                LEFT JOIN customers c
                    ON s.customer_id = c.customer_id
                WHERE c.customer_id IS NULL
            """,
            "orphan offer references": """
                SELECT COUNT(*)
                FROM customer_scores s
                LEFT JOIN offers o
                    ON s.offer_id = o.offer_id
                WHERE o.offer_id IS NULL
            """,
            "customers missing services": """
                SELECT COUNT(*)
                FROM customers c
                LEFT JOIN services s
                    ON c.customer_id = s.customer_id
                WHERE s.customer_id IS NULL
            """,
            "customers missing scores": """
                SELECT COUNT(*)
                FROM customers c
                LEFT JOIN customer_scores s
                    ON c.customer_id = s.customer_id
                WHERE s.customer_id IS NULL
            """,
        }

        print("\nIntegrity checks:")

        for check_name, query in checks.items():
            count = connection.execute(text(query)).scalar_one()

            print(f"{check_name:30s} {count:>6,}")

            if count != 0:
                raise ValueError(
                    f"Database integrity check failed: {check_name}"
                )

    print("\nDatabase verification passed.")


def main() -> None:
    """Run the MySQL loading process."""

    server_engine = None
    engine = None

    try:
        print("Reading processed CSV files...")

        customers, scores, offers = load_csv_files()
        validate_data(customers, scores, offers)

        server_engine = create_engine(
            cfg.db_url(with_database=False),
            pool_pre_ping=True,
        )

        print("\nCreating database schema...")
        run_sql_file(server_engine, SCHEMA_FILE)

        engine = create_engine(
            cfg.db_url(),
            pool_pre_ping=True,
        )

        load_tables(engine, customers, scores, offers)

        print("\nCreating reporting views...")
        run_sql_file(engine, VIEWS_FILE)

        verify_database(engine, customers, scores, offers)

        print("\nMySQL loading completed successfully.")
        print(
            "Next: run sql/02_analysis_queries.sql "
            "in MySQL Workbench."
        )

    except Exception as error:
        print(f"\nPipeline loading failed: {error}")
        raise

    finally:
        if engine is not None:
            engine.dispose()

        if server_engine is not None:
            server_engine.dispose()


if __name__ == "__main__":
    main()
