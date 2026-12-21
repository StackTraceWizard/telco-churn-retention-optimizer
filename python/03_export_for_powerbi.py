"""
03_export_for_powerbi.py
------------------------
Step 3 of the pipeline.

Reads the reporting views from MySQL and saves them as CSV files in
powerbi/data/. These are the exact tables the Power BI report uses, and the
Excel workbook is built from the same files.

(If you prefer, Power BI can also connect straight to MySQL. See
docs/powerbi_build_guide.md. The CSVs just make the project portable.)

Run:  python python/03_export_for_powerbi.py
"""
import json

import pandas as pd
from sqlalchemy import create_engine

import config as cfg

VIEWS = {
    "customer_360.csv":      "SELECT * FROM vw_customer_360 ORDER BY priority_rank",
    "segment_summary.csv":   "SELECT * FROM vw_segment_summary ORDER BY dimension, churn_rate_pct DESC",
    "tenure_curve.csv":      "SELECT * FROM vw_tenure_curve ORDER BY tenure_months",
    "risk_value_matrix.csv": "SELECT * FROM vw_risk_value_matrix ORDER BY risk_order, value_tier",
    "offer_summary.csv":     "SELECT * FROM vw_offer_summary ORDER BY net_benefit DESC",
}


def main():
    engine = create_engine(cfg.db_url())
    for filename, query in VIEWS.items():
        df = pd.read_sql(query, engine)
        df.to_csv(cfg.POWERBI_DATA_DIR / filename, index=False)
        print(f"  {filename:24s} {len(df):>6,} rows")

    # model diagnostics from step 1 (for the 'Model Trust' dashboard page)
    metrics = json.load(open(cfg.PROCESSED_DIR / "model_metrics.json"))
    pd.DataFrame(metrics["calibration_by_decile"]).to_csv(
        cfg.POWERBI_DATA_DIR / "model_calibration.csv", index=False)
    pd.read_csv(cfg.PROCESSED_DIR / "model_coefficients.csv").to_csv(
        cfg.POWERBI_DATA_DIR / "model_coefficients.csv", index=False)
    print("  model_calibration.csv    10 rows")
    print("  model_coefficients.csv   (feature drivers)")
    print(f"\nSaved to {cfg.POWERBI_DATA_DIR}")


if __name__ == "__main__":
    main()
