"""Run from the project folder:  python -m pytest"""
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.main import DATA, app

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_home_opens_the_docs():
    assert client.get("/", follow_redirects=False).headers["location"] == "/docs"


def test_all_districts_have_a_prediction():
    body = client.get("/predictions").json()
    assert len(body["predictions"]) == 25
    assert all(0 <= p["probability"] <= 1 for p in body["predictions"])


def test_list_and_single_prediction_agree():
    for p in client.get("/predictions").json()["predictions"]:
        single = client.get(f"/predictions/{p['district']}").json()
        assert single["probability"] == p["probability"] and single["risk"] == p["risk"]


def test_past_week_returns_real_outcome():
    body = client.get("/predictions/colombo", params={"week": "2026-06-03"}).json()
    assert body["based_on_week"] == "2026-06-01"
    assert body["actual"] == {"cases": 889, "risk": "High"}


def test_every_past_week_covers_all_districts():
    weeks = sorted(w for w in DATA["week_start"].unique() if w >= pd.Timestamp("2024-12-28"))
    for week in weeks:
        body = client.get("/predictions", params={"week": str(pd.Timestamp(week).date())}).json()
        assert len(body["predictions"]) == 25
        assert body["based_on_week"] == str(pd.Timestamp(week).date())


def test_typed_in_figures_match_stored_week():
    rows = DATA[(DATA["district"] == "Galle") & (DATA["week_start"] <= "2025-06-07")].tail(4)
    last = rows.iloc[-1]
    assert rows["cases"].notna().all()
    typed = client.post("/predict", json={
        "district": "Galle", "cases": [int(c) for c in rows["cases"]], "month": int(last["week_start"].month),
        **{f: float(last[f]) for f in ("rain_weeks_1_4", "rain_weeks_5_8", "rain_weeks_9_12", "temp_4wk", "humidity_4wk")},
    }).json()
    stored = client.get("/predictions/Galle", params={"week": str(last["week_start"].date())}).json()
    assert typed["probability"] == pytest.approx(stored["probability"], abs=0.002)


def test_history():
    body = client.get("/history/Nuwara Eliya", params={"weeks": 52}).json()
    assert len(body["weeks"]) == 52


@pytest.mark.parametrize("url", ["/predictions/London", "/history/London"])
def test_unknown_district(url):
    assert client.get(url).status_code == 404


@pytest.mark.parametrize("week", ["2020-01-01", "2030-01-01"])
def test_week_out_of_range(week):
    assert client.get("/predictions/Galle", params={"week": week}).status_code == 422


def test_bad_input_is_rejected():
    assert client.post("/predict", json={"district": "Galle", "cases": [-1, 2, 3, 4]}).status_code == 422
