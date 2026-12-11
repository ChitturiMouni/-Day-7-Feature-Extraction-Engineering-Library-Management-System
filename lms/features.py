import json
from pathlib import Path
from datetime import timedelta
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor


def make_synthetic_loans(rows=1200, seed=42):
    if not isinstance(rows, int) or rows < 50:
        raise ValueError("rows must be an integer of at least 50.")
    rng = np.random.default_rng(seed)
    start = np.datetime64("2022-01-01")
    offsets = rng.integers(0, 1400, rows)
    checkout = start + offsets.astype("timedelta64[D]")
    ages = rng.integers(16, 76, rows)
    pages = rng.integers(80, 950, rows)
    prior = rng.poisson(8, rows)
    loan_days = rng.integers(7, 29, rows)
    weekend = pd.to_datetime(checkout).day_of_week.to_numpy() >= 5
    # Construct a learnable synthetic outcome with noise and nonlinear thresholds.
    late = np.maximum(0, np.round(
        (loan_days - 14) * 0.75 + (pages / 300) + (prior < 2) * 2.2
        + weekend * 0.8 + rng.normal(0, 2.0, rows)
    )).astype(int)
    due = checkout + loan_days.astype("timedelta64[D]")
    returned = due + late.astype("timedelta64[D]")
    return pd.DataFrame({
        "checkout_date": pd.to_datetime(checkout),
        "due_date": pd.to_datetime(due),
        "return_date": pd.to_datetime(returned),
        "member_age": ages,
        "page_count": pages,
        "prior_loans": prior,
        "loan_days": loan_days,
        "late_days": late,
    })


def engineer_features(frame):
    required = {"checkout_date", "due_date", "return_date", "member_age", "page_count", "prior_loans", "loan_days", "late_days"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    df = frame.copy()
    for col in ("checkout_date", "due_date", "return_date"):
        df[col] = pd.to_datetime(df[col], errors="coerce")
    if df[["checkout_date", "due_date", "return_date"]].isna().any().any():
        raise ValueError("Date columns contain invalid or missing dates.")
    if (df["member_age"] <= 0).any() or (df["page_count"] <= 0).any() or (df["loan_days"] <= 0).any():
        raise ValueError("Age, page count, and loan duration must be positive.")
    df["due_month"] = df["due_date"].dt.month
    df["due_weekday"] = df["due_date"].dt.day_of_week
    df["checkout_month"] = df["checkout_date"].dt.month
    df["checkout_weekday"] = df["checkout_date"].dt.day_of_week
    df["is_weekend_checkout"] = (df["checkout_weekday"] >= 5).astype(int)
    df["member_age_band"] = pd.cut(df["member_age"], bins=[0, 18, 30, 50, 120],
                                   labels=["youth", "young_adult", "adult", "senior"], include_lowest=True).astype(str)
    df["pages_per_loan_day"] = df["page_count"] / df["loan_days"].clip(lower=1)
    df["prior_loans_per_year"] = df["prior_loans"] / ((df["member_age"] - 15).clip(lower=1) / 10)
    df["page_count_x_prior_loans"] = df["page_count"] * df["prior_loans"]
    df["weekend_x_prior_loans"] = df["is_weekend_checkout"] * df["prior_loans"]
    df["late_days"] = (df["return_date"] - df["due_date"]).dt.days.clip(lower=0)
    df["is_late"] = (df["late_days"] > 0).astype(int)
    return df


def run_experiment(config, rows=None):
    n = rows if rows is not None else config["synthetic_rows"]
    raw = make_synthetic_loans(n, config["random_seed"])
    data = engineer_features(raw)
    data_path = Path(config["synthetic_data_path"])
    report_path = Path(config["model_report_path"])
    data_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(data_path, index=False)
    target = "late_days"
    numeric = ["member_age", "page_count", "prior_loans", "loan_days", "due_month",
               "due_weekday", "checkout_month", "checkout_weekday", "is_weekend_checkout",
               "pages_per_loan_day", "prior_loans_per_year", "page_count_x_prior_loans",
               "weekend_x_prior_loans"]
    categorical = ["member_age_band"]
    X = data[numeric + categorical]
    y = data[target]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=config["test_size"], random_state=config["random_seed"])
    preprocess = ColumnTransformer([
        ("numeric", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), numeric),
        ("categorical", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")),
                                  ("onehot", OneHotEncoder(handle_unknown="ignore"))]), categorical),
    ])
    model = Pipeline([("preprocess", preprocess),
                      ("regressor", DecisionTreeRegressor(max_depth=6, min_samples_leaf=5,
                                                          random_state=config["random_seed"]))])
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)
    metrics = {
        "rows": int(n),
        "features": numeric + categorical,
        "r_squared": round(float(r2_score(y_test, predictions)), 4),
        "mae_days": round(float(mean_absolute_error(y_test, predictions)), 4),
        "rmse_days": round(float(np.sqrt(mean_squared_error(y_test, predictions))), 4),
        "target": target,
        "note": "Synthetic demonstration only; metrics are not evidence of real borrower behavior."
    }
    report_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics
