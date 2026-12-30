"""Feature engineering shared by the training notebook and, later, the API.

Every feature for week t uses only week t and earlier weeks.
"""
import numpy as np
import pandas as pd

CASE_LAGS = range(4)                              # this week and the 3 before it
RAIN_WINDOWS = {"1_4": 0, "5_8": 4, "9_12": 8}    # 4-week totals, shifted back

NUMERIC = (
    [f"case_level_{k}" for k in CASE_LAGS]
    + [f"rain_weeks_{name}" for name in RAIN_WINDOWS]
    + ["temp_4wk", "humidity_4wk", "month_sin", "month_cos"]
)
CATEGORICAL = ["district"]
FEATURES = NUMERIC + CATEGORICAL


def add_features(data: pd.DataFrame, limits: pd.Series) -> pd.DataFrame:
    """Add model features. `limits` holds each district's High-risk case limit."""
    df = data.sort_values(["district", "week_start"]).copy()
    by_district = df.groupby("district")

    # A blank week takes the last known count (at most 2 weeks old).
    known = by_district["cases"].ffill(limit=2).astype(float)
    limit = df["district"].map(limits)

    # Cases relative to the district's own limit, on a log scale:
    # 0 = exactly at the limit, positive = above it. This makes Colombo and
    # Mullaitivu comparable even though their case counts are very different.
    df["case_level_0"] = np.log1p(known) - np.log1p(limit)
    for k in CASE_LAGS:
        df[f"case_level_{k}"] = by_district_shift(df, "case_level_0", k)

    for name, shift in RAIN_WINDOWS.items():
        total = by_district["rainfall_mm"].transform(lambda s: s.rolling(4).sum())
        df[f"rain_weeks_{name}"] = total.groupby(df["district"]).shift(shift)
    df["temp_4wk"] = by_district["avg_temp_c"].transform(lambda s: s.rolling(4).mean())
    df["humidity_4wk"] = by_district["humidity_pct"].transform(lambda s: s.rolling(4).mean())

    # Sine and cosine put December next to January.
    angle = 2 * np.pi * (df["week_start"].dt.month - 1) / 12
    df["month_sin"], df["month_cos"] = np.sin(angle), np.cos(angle)
    return df


def by_district_shift(df: pd.DataFrame, column: str, k: int) -> pd.Series:
    return df.groupby("district")[column].shift(k)
