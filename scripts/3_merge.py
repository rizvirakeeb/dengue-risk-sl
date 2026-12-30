"""Average the daily weather over each reporting week and join it to dengue counts.

Output: data/processed/sri_lanka_dengue_weather.csv
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
dengue = pd.read_csv(ROOT / "data/processed/dengue_clean.csv", parse_dates=["week_start"])
dengue["cases"] = dengue["cases"].astype("Int64")

parts = []
for district, group in dengue.groupby("district"):
    daily = pd.read_csv(ROOT / f"data/raw/weather/{district}.csv",
                        parse_dates=["date"], index_col="date")
    # A 7-day window ending on day d+6 covers the reporting week starting on day d.
    window = daily.rolling(7, min_periods=7)
    weekly = pd.DataFrame({
        "rainfall_mm": window["rainfall_mm"].sum(),
        "avg_temp_c": window["avg_temp_c"].mean(),
        "humidity_pct": window["humidity_pct"].mean(),
    }).shift(-6).round(2)
    parts.append(group.merge(weekly, left_on="week_start", right_index=True, how="left"))

data = pd.concat(parts).sort_values(["week_start", "district"])
data = data[["year", "week", "week_start", "district", "cases",
             "rainfall_mm", "avg_temp_c", "humidity_pct", "data_flag"]]
assert len(data) == len(dengue)

path = ROOT / "data/processed/sri_lanka_dengue_weather.csv"
data.to_csv(path, index=False)
print(f"Saved {len(data):,} rows to {path.relative_to(ROOT)}")
print("Blank values per column:")
print(data.isna().sum().to_string())
print(data[["cases", "rainfall_mm", "avg_temp_c", "humidity_pct"]].astype(float).describe().round(1).to_string())
