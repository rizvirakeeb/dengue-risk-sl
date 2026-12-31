"""Dengue risk API: predicts whether next week will be High or Low in a district.

Run locally from the project folder:  uvicorn api.main:app --reload
Interactive docs:                     http://127.0.0.1:8000/docs
"""
import json
import os
import sys
from datetime import date
from pathlib import Path
from typing import Annotated

import joblib
import numpy as np
import pandas as pd
import sklearn
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from features import FEATURES, add_features  # same code the notebook trains with

# ---------- Load once at start-up ----------
INFO = json.loads((ROOT / "models/model_info.json").read_text())
if INFO["scikit_learn"] != sklearn.__version__:
    raise RuntimeError(f"Model was saved with scikit-learn {INFO['scikit_learn']} but "
                       f"{sklearn.__version__} is installed. Install the matching version.")
MODEL = joblib.load(ROOT / "models/dengue_model.joblib")
if "n_jobs" in MODEL.named_steps["model"].get_params():
    MODEL.named_steps["model"].set_params(n_jobs=1)   # faster for single predictions

LIMITS = pd.Series(INFO["district_limits"])
CUTOFF = INFO["cutoff"]
DATA = add_features(
    pd.read_csv(ROOT / "data/processed/sri_lanka_dengue_weather.csv", parse_dates=["week_start"]),
    LIMITS,
)
WEEKS = DATA["week_start"].drop_duplicates().sort_values().reset_index(drop=True)
LATEST = WEEKS.iloc[-1]
# The model was trained on 2010-2024, so only later weeks are a fair demonstration.
FIRST_UNSEEN = pd.Timestamp("2024-12-28")
WEEK = pd.Timedelta(days=7)

GROUPS = {
    "Recent dengue cases": [f for f in FEATURES if f.startswith("case_level")],
    "Rainfall": [f for f in FEATURES if f.startswith("rain")],
    "Temperature and humidity": ["temp_4wk", "humidity_4wk"],
}
GROUP_FEATURES = sum(GROUPS.values(), [])
TYPICAL = (DATA[DATA["week_start"].between("2010-01-01", "2024-12-31")]
           .groupby("district")[GROUP_FEATURES].median())

app = FastAPI(title="Sri Lanka Dengue Risk API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# ---------- Helpers ----------
def find_district(name: str) -> str:
    matches = {d.lower(): d for d in LIMITS.index}
    if name.strip().lower() not in matches:
        raise HTTPException(404, f"Unknown district '{name}'. See /districts.")
    return matches[name.strip().lower()]


def find_week(week: date | None) -> tuple[pd.Timestamp, pd.Timestamp]:
    """The reporting week containing `week`, and the week after it (the one we predict)."""
    day = pd.Timestamp(week) if week else LATEST
    if not FIRST_UNSEEN <= day < LATEST + WEEK:
        raise HTTPException(422, f"Choose a date from {FIRST_UNSEEN.date()} to {(LATEST + WEEK).date() - pd.Timedelta(days=1)}.")
    position = int(WEEKS.searchsorted(day, side="right")) - 1
    based_on = WEEKS[position]
    return based_on, WEEKS[position + 1] if position + 1 < len(WEEKS) else based_on + WEEK


def actual_result(district: str, week_start: pd.Timestamp) -> dict | None:
    """What really happened, if that week is in the data."""
    row = DATA[(DATA["district"] == district) & (DATA["week_start"] == week_start)]
    if row.empty or row["cases"].isna().all():
        return None
    cases = int(row["cases"].iloc[0])
    return {"cases": cases, "risk": "High" if cases > LIMITS[district] else "Low"}


def predict(rows: pd.DataFrame) -> np.ndarray:
    return MODEL.predict_proba(rows[FEATURES])[:, 1]


def label(probability: float) -> str:
    return "High" if probability >= CUTOFF else "Low"


def explain(row: pd.DataFrame, probability: float) -> list[dict]:
    """How far does the probability move if one group had been typical for the district?"""
    typical = TYPICAL.loc[row["district"].iloc[0]]
    result = []
    for name, columns in GROUPS.items():
        changed = row[FEATURES].copy()
        changed[columns] = typical[columns].to_numpy()
        effect = probability - predict(changed)[0]
        result.append({"factor": name, "effect": round(float(effect), 3)})
    return sorted(result, key=lambda r: -abs(r["effect"]))


def count(value) -> int | None:
    return None if pd.isna(value) else int(value)


# ---------- Endpoints ----------
@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/docs")


@app.get("/health")
def health():
    return {"status": "ok", "model": INFO["model"], "latest_data_week": LATEST.date()}


@app.get("/model")
def model_details():
    return {k: INFO[k] for k in ("model", "cutoff", "features", "trained_on", "test_scores")}


@app.get("/districts")
def districts():
    return [{"district": d, "high_limit": limit} for d, limit in LIMITS.items()]


WeekQuery = Annotated[date | None, Query(description="Any date from 28 Dec 2024. Default: latest week.")]


@app.get("/predictions")
def all_predictions(week: WeekQuery = None):
    """Risk for every district in the week after `week`, highest first."""
    based_on, predicted = find_week(week)
    rows = DATA[DATA["week_start"] == based_on].dropna(subset=FEATURES)
    result = [{"district": d, "risk": label(p), "probability": round(float(p), 3), "cases": count(c),
               "actual": actual_result(d, predicted)}
              for d, p, c in zip(rows["district"], predict(rows), rows["cases"])]
    return {"based_on_week": based_on.date(), "predicted_week": predicted.date(),
            "predictions": sorted(result, key=lambda r: -r["probability"])}


@app.get("/predictions/{district}")
def district_prediction(district: str, week: WeekQuery = None):
    """Risk in the week after `week`, with the main reasons and the real outcome if known."""
    name = find_district(district)
    based_on, predicted = find_week(week)
    row = DATA[(DATA["district"] == name) & (DATA["week_start"] == based_on)]
    if row[FEATURES].isna().any(axis=None):
        raise HTTPException(422, "Not enough recent data for this week.")
    probability = float(predict(row)[0])
    return {
        "district": name, "based_on_week": based_on.date(), "predicted_week": predicted.date(),
        "risk": label(probability), "probability": round(probability, 3), "cutoff": round(CUTOFF, 3),
        "cases_this_week": count(row["cases"].iloc[0]), "high_limit": float(LIMITS[name]),
        "reasons": explain(row, probability), "actual": actual_result(name, predicted),
    }


@app.get("/history/{district}")
def history(district: str, weeks: Annotated[int, Query(ge=4, le=1100)] = 104):
    """Weekly cases and weather for charts."""
    name = find_district(district)
    rows = DATA[DATA["district"] == name].sort_values("week_start").tail(weeks)
    return {"district": name, "high_limit": float(LIMITS[name]), "weeks": [
        {"week_start": r.week_start.date(), "cases": count(r.cases), "rainfall_mm": r.rainfall_mm,
         "avg_temp_c": r.avg_temp_c, "humidity_pct": r.humidity_pct, "data_flag": r.data_flag}
        for r in rows.itertuples()]}


Cases = Annotated[int, Field(ge=0, le=20000)]
Rain = Annotated[float, Field(ge=0, le=4000)]


class NewWeek(BaseModel):
    """Newer figures typed in by the user."""
    district: str
    cases: Annotated[list[Cases], Field(min_length=4, max_length=4, description="Last 4 weeks, oldest first")]
    rain_weeks_1_4: Annotated[Rain, Field(description="Total mm in the latest 4 weeks")]
    rain_weeks_5_8: Annotated[Rain, Field(description="Total mm in the 4 weeks before that")]
    rain_weeks_9_12: Annotated[Rain, Field(description="Total mm in the 4 weeks before that")]
    temp_4wk: Annotated[float, Field(ge=5, le=45, description="Average C, latest 4 weeks")]
    humidity_4wk: Annotated[float, Field(ge=0, le=100, description="Average %, latest 4 weeks")]
    month: Annotated[int, Field(ge=1, le=12, description="Month of the latest week")]


@app.post("/predict")
def predict_new(new: NewWeek):
    name = find_district(new.district)
    newest_first = new.cases[::-1]
    angle = 2 * np.pi * (new.month - 1) / 12
    row = pd.DataFrame([{
        **{f"case_level_{k}": np.log1p(c) - np.log1p(LIMITS[name]) for k, c in enumerate(newest_first)},
        **new.model_dump(include={"rain_weeks_1_4", "rain_weeks_5_8", "rain_weeks_9_12", "temp_4wk", "humidity_4wk"}),
        "month_sin": np.sin(angle), "month_cos": np.cos(angle), "district": name,
    }])
    probability = float(predict(row)[0])
    return {"district": name, "risk": label(probability), "probability": round(probability, 3),
            "cutoff": round(CUTOFF, 3), "high_limit": float(LIMITS[name]), "reasons": explain(row, probability)}
