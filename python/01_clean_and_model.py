
"""
01_clean_and_model.py
---------------------
Step 1 of the pipeline.

Cleans the source data, engineers customer features, trains a churn model,
estimates customer value and recommends a retention offer.

Outputs are written to data/processed/.
"""

import json

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import (
    StratifiedKFold,
    cross_val_predict,
    train_test_split,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

import config as cfg


SERVICE_COLS = [
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
]

NUMERIC = [
    "senior_citizen",
    "tenure_months",
    "monthly_charges",
    "num_addon_services",
]

CATEGORICAL = [
    "gender",
    "partner",
    "dependents",
    "phone_service",
    "multiple_lines",
    "internet_service",
    "online_security",
    "online_backup",
    "device_protection",
    "tech_support",
    "streaming_tv",
    "streaming_movies",
    "contract",
    "paperless_billing",
    "payment_method",
]


# 1. Data cleaning and feature engineering

def load_and_clean() -> pd.DataFrame:
    if not cfg.RAW_FILE.exists():
        raise FileNotFoundError(f"Raw dataset not found: {cfg.RAW_FILE}")

    df = pd.read_csv(cfg.RAW_FILE)
    print(f"Loaded raw data: {df.shape[0]:,} rows, {df.shape[1]} columns")

    required_columns = [
        "customerID", "Churn", "TotalCharges", "tenure",
        "MonthlyCharges", "SeniorCitizen", "gender", "Partner",
        "Dependents", "PhoneService", "MultipleLines",
        "InternetService", *SERVICE_COLS, "Contract",
        "PaperlessBilling", "PaymentMethod",
    ]

    missing_columns = sorted(set(required_columns) - set(df.columns))
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    # Remove leading and trailing spaces from text fields.
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].str.strip()

    # New customers with zero tenure have no TotalCharges yet.
    blank_charges = df["TotalCharges"].eq("").sum()
    df["TotalCharges"] = pd.to_numeric(
        df["TotalCharges"], errors="coerce"
    )

    new_customer_blanks = (
        df["TotalCharges"].isna() & (df["tenure"] == 0)
    )
    df.loc[new_customer_blanks, "TotalCharges"] = 0.0

    if df["TotalCharges"].isna().any():
        raise ValueError("TotalCharges contains missing or invalid values.")

    print(
        f"Filled {int(new_customer_blanks.sum())} blank TotalCharges "
        f"values for customers with zero tenure."
    )

    if not df["customerID"].is_unique:
        raise ValueError("Duplicate customer IDs found in the source data.")

    if df["Churn"].isna().any():
        raise ValueError("The Churn column contains missing values.")

    if not df["Churn"].isin(["Yes", "No"]).all():
        raise ValueError("Unexpected values found in the Churn column.")

    # Convert the target into a numeric flag.
    df["churn_flag"] = (df["Churn"] == "Yes").astype(int)

    # Create customer tenure and service features.
    df["tenure_band"] = pd.cut(
        df["tenure"],
        bins=[-1, 12, 24, 48, 72],
        labels=["0-12 mo", "13-24 mo", "25-48 mo", "49-72 mo"],
    ).astype(str)

    df["num_addon_services"] = (df[SERVICE_COLS] == "Yes").sum(axis=1)

    clean = df.rename(columns={
        "customerID": "customer_id",
        "SeniorCitizen": "senior_citizen",
        "Partner": "partner",
        "Dependents": "dependents",
        "tenure": "tenure_months",
        "PhoneService": "phone_service",
        "MultipleLines": "multiple_lines",
        "InternetService": "internet_service",
        "OnlineSecurity": "online_security",
        "OnlineBackup": "online_backup",
        "DeviceProtection": "device_protection",
        "TechSupport": "tech_support",
        "StreamingTV": "streaming_tv",
        "StreamingMovies": "streaming_movies",
        "Contract": "contract",
        "PaperlessBilling": "paperless_billing",
        "PaymentMethod": "payment_method",
        "MonthlyCharges": "monthly_charges",
        "TotalCharges": "total_charges",
    }).drop(columns=["Churn"])

    column_order = [
        "customer_id", "gender", "senior_citizen", "partner",
        "dependents", "tenure_months", "tenure_band",
        "phone_service", "multiple_lines", "internet_service",
        "online_security", "online_backup", "device_protection",
        "tech_support", "streaming_tv", "streaming_movies",
        "num_addon_services", "contract", "paperless_billing",
        "payment_method", "monthly_charges", "total_charges",
        "churn_flag",
    ]

    clean = clean[column_order]

    if clean[NUMERIC + CATEGORICAL].isna().any().any():
        raise ValueError("Missing values remain in the model features.")

    if not clean["tenure_months"].between(0, 72).all():
        raise ValueError("Unexpected tenure values found.")

    return clean


# 2. Churn prediction model

def build_pipeline() -> Pipeline:
    preprocessor = ColumnTransformer([
        ("num", StandardScaler(), NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    ])

    return Pipeline([
        ("prep", preprocessor),
        ("model", LogisticRegression(max_iter=2000)),
    ])


def train_and_score(clean: pd.DataFrame):
    X = clean[NUMERIC + CATEGORICAL]
    y = clean["churn_flag"]

    if y.nunique() != 2:
        raise ValueError("The churn target must contain both Yes and No classes.")

    if y.value_counts().min() < cfg.CV_FOLDS:
        raise ValueError(
            "There are not enough examples in the minority class "
            f"for {cfg.CV_FOLDS}-fold cross-validation."
        )

    # Holdout test set for reporting model performance.
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=cfg.TEST_SIZE,
        stratify=y,
        random_state=cfg.RANDOM_STATE,
    )

    test_model = build_pipeline().fit(X_train, y_train)
    test_probabilities = test_model.predict_proba(X_test)[:, 1]
    test_predictions = (test_probabilities >= 0.5).astype(int)

    metrics = {
        "test_rows": int(len(y_test)),
        "roc_auc": round(float(roc_auc_score(y_test, test_probabilities)), 4),
        "accuracy_at_0.5": round(
            float(accuracy_score(y_test, test_predictions)), 4
        ),
        "precision_at_0.5": round(
            float(precision_score(
                y_test, test_predictions, zero_division=0
            )), 4
        ),
        "recall_at_0.5": round(
            float(recall_score(
                y_test, test_predictions, zero_division=0
            )), 4
        ),
        "baseline_churn_rate": round(float(y.mean()), 4),
    }

    # Out-of-fold probabilities give every customer a prediction from a
    # model that did not train on that customer's record.
    cv = StratifiedKFold(
        n_splits=cfg.CV_FOLDS,
        shuffle=True,
        random_state=cfg.RANDOM_STATE,
    )

    probabilities = cross_val_predict(
        build_pipeline(),
        X,
        y,
        cv=cv,
        method="predict_proba",
    )[:, 1]

    metrics["cv_roc_auc_all_customers"] = round(
        float(roc_auc_score(y, probabilities)), 4
    )

    # Compare average predicted churn probability with actual churn by
    # probability group. Duplicate probability boundaries are handled.
    calibration = pd.DataFrame({
        "predicted_probability": probabilities,
        "actual_churn": y.to_numpy(),
    })

    calibration["decile"] = (
        pd.qcut(
            calibration["predicted_probability"],
            q=10,
            labels=False,
            duplicates="drop",
        ) + 1
    )

    calibration_summary = (
        calibration.groupby("decile", observed=True)
        .agg(
            customers=("actual_churn", "size"),
            avg_predicted=("predicted_probability", "mean"),
            actual_churn_rate=("actual_churn", "mean"),
        )
        .round(4)
        .reset_index()
    )

    metrics["calibration_by_decile"] = (
        calibration_summary.to_dict(orient="records")
    )

    # Fit on all customers for model coefficient interpretation.
    full_model = build_pipeline().fit(X, y)
    feature_names = (
        full_model.named_steps["prep"].get_feature_names_out()
    )

    coefficients = pd.DataFrame({
        "feature": [
            name.split("__", 1)[1] for name in feature_names
        ],
        "coefficient": full_model.named_steps["model"].coef_[0],
    })

    coefficients["odds_ratio"] = np.exp(coefficients["coefficient"])

    coefficients = coefficients.reindex(
        coefficients["coefficient"]
        .abs()
        .sort_values(ascending=False)
        .index
    )

    return probabilities, metrics, coefficients.round(4)


# 3. Customer value, risk segments and retention offers

def eligible_offers(row) -> list:
    """Return the offers that match the customer's profile."""
    offer_ids = [5]

    if (
        row.internet_service != "No"
        and row.tech_support == "No"
        and row.online_security == "No"
    ):
        offer_ids.append(1)

    if (
        row.contract == "Month-to-month"
        and row.tenure_months <= 12
    ):
        offer_ids.append(2)

    if row.monthly_charges >= 80:
        offer_ids.append(3)

    if row.payment_method == "Electronic check":
        offer_ids.append(4)

    return offer_ids


def build_scores(
    clean: pd.DataFrame,
    probabilities: np.ndarray,
) -> tuple[pd.DataFrame, pd.DataFrame]:

    offers = pd.DataFrame(
        cfg.OFFERS,
        columns=[
            "offer_id",
            "offer_name",
            "driver",
            "cost_per_customer",
            "assumed_save_rate",
        ],
    )

    offer_lookup = offers.set_index("offer_id")

    scores = pd.DataFrame({
        "customer_id": clean["customer_id"],
        "churn_probability": probabilities.round(4),
    })

    # Assign risk tiers using the configured probability thresholds.
    scores["risk_tier"] = np.select(
        [
            scores["churn_probability"] >= cfg.HIGH_RISK_CUTOFF,
            scores["churn_probability"] >= cfg.MEDIUM_RISK_CUTOFF,
        ],
        ["High", "Medium"],
        default="Low",
    )

    # Estimated 12-month gross profit contribution.
    scores["value_12m"] = (
        clean["monthly_charges"]
        * cfg.GROSS_MARGIN
        * cfg.HORIZON_MONTHS
    ).round(2)

    median_value = scores["value_12m"].median()

    scores["value_tier"] = np.where(
        scores["value_12m"] >= median_value,
        "High",
        "Low",
    )

    scores["segment"] = (
        scores["risk_tier"] + " Risk / " + scores["value_tier"] + " Value"
    )

    scores["expected_loss_12m"] = (
        scores["churn_probability"] * scores["value_12m"]
    ).round(2)

    # Select the eligible offer with the highest estimated net benefit.
    # A negative result means none of the eligible offers is profitable
    # under the current assumptions.
    best_offer_ids = []

    for row, probability, customer_value in zip(
        clean.itertuples(index=False),
        scores["churn_probability"],
        scores["value_12m"],
    ):
        eligible_ids = eligible_offers(row)

        net_benefits = {
            offer_id: (
                probability
                * offer_lookup.loc[offer_id, "assumed_save_rate"]
                * customer_value
                - offer_lookup.loc[offer_id, "cost_per_customer"]
            )
            for offer_id in eligible_ids
        }

        best_offer_ids.append(
            max(net_benefits, key=net_benefits.get)
        )

    scores["offer_id"] = best_offer_ids
    scores["primary_driver"] = scores["offer_id"].map(
        offer_lookup["driver"]
    )
    scores["offer_name"] = scores["offer_id"].map(
        offer_lookup["offer_name"]
    )
    scores["offer_cost"] = scores["offer_id"].map(
        offer_lookup["cost_per_customer"]
    )
    scores["offer_save_rate"] = scores["offer_id"].map(
        offer_lookup["assumed_save_rate"]
    )

    scores["expected_gross_profit_saved"] = (
        scores["churn_probability"]
        * scores["offer_save_rate"]
        * scores["value_12m"]
    ).round(2)

    scores["net_benefit"] = (
        scores["expected_gross_profit_saved"] - scores["offer_cost"]
    ).round(2)

    return scores, offers


# 4. Run the pipeline

def main():
    clean = load_and_clean()

    probabilities, metrics, coefficients = train_and_score(clean)

    scores, offers = build_scores(clean, probabilities)

    cfg.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    clean.to_csv(
        cfg.PROCESSED_DIR / "customers_clean.csv",
        index=False,
    )

    scores.to_csv(
        cfg.PROCESSED_DIR / "customer_scores.csv",
        index=False,
    )

    offers.to_csv(
        cfg.PROCESSED_DIR / "offers.csv",
        index=False,
    )

    coefficients.to_csv(
        cfg.PROCESSED_DIR / "model_coefficients.csv",
        index=False,
    )

    with open(
        cfg.PROCESSED_DIR / "model_metrics.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(metrics, file, indent=2)

    print("\nModel quality (holdout test set):")

    for metric in (
        "roc_auc",
        "accuracy_at_0.5",
        "precision_at_0.5",
        "recall_at_0.5",
    ):
        print(f"  {metric:22s} {metrics[metric]}")

    print(
        f"  {'Cross-validated AUC':22s} "
        f"{metrics['cv_roc_auc_all_customers']}"
    )

    print("\nCustomers by segment:")
    print(scores["segment"].value_counts().to_string())

    print(f"\nFiles written to {cfg.PROCESSED_DIR}")


if __name__ == "__main__":
    main()
