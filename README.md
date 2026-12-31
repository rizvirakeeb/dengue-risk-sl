# Sri Lanka dengue + weather dataset

**Live app:** https://dengue-risk-sl-vpru.vercel.app · **API:** https://dengue-risk-sl.vercel.app/docs · **Dataset:** [Kaggle](https://www.kaggle.com/datasets/rakeebrizvi/sri-lanka-weekly-dengue-and-weather-20062026)

Weekly dengue cases and weather for the 25 districts of Sri Lanka, 23 Dec 2006 to 13 Sep 2026.

## Build it

```bash
bash build_dataset.sh
```

Output: `data/processed/sri_lanka_dengue_weather.csv`

| Column | Meaning |
|---|---|
| `year`, `week` | Reporting year and week used by the Epidemiology Unit |
| `week_start` | First day of the 7-day reporting week |
| `district` | One of 25 districts (Kalmune is added to Ampara) |
| `cases` | Notified dengue cases; blank if missing or unreliable |
| `rainfall_mm` | Total rainfall over the week |
| `avg_temp_c` | Mean temperature over the week |
| `humidity_pct` | Mean relative humidity over the week |
| `data_flag` | What was changed or doubted (below) |

## Cleaning

| `data_flag` | Action |
|---|---|
| `ok` | Unchanged |
| `reordered` | Three 2026 weeks (starting 30 Mar, 8 Jun, 7 Sep) had counts in alphabetical district order under the usual labels. Moved back to the right districts. This is inferred from neighbouring weeks, not an official correction. |
| `repeated_week` | All districts repeat the previous week exactly. Blanked. |
| `incomplete_week` | Only three divisions had a number. Blanked. |
| `implausible_zero` | Zero where the surrounding 9 weeks have a median of 15 or more. Blanked. |
| `suspect_spike` | One-week jump far above both neighbouring weeks. Kept, needs a manual check. |
| `missing` | Not in the source. |

## Assumptions

- One weather point near the main town represents the whole district.
- NASA POWER's grid is coarse, so the 25 districts have only 18 distinct weather series. These groups have identical weather: Kandy, Kegalle, Kurunegala and Matale; Colombo and Gampaha; Ampara and Batticaloa; Badulla and Monaragala; Kilinochchi and Mullaitivu. We assume the grid average is close enough to each district's real weekly weather. This is weakest in the hills and the dry south: Nuwara Eliya probably reads too warm and Hambantota too wet.
- Notified cases follow the real trend in dengue, even though not every case is reported.
- The three reordered 2026 weeks were published in alphabetical district order.

## Limitations

- Notified cases are not all cases.
- The two days 27 and 28 Dec 2025 fall outside any reporting week.
- Cleaning uses later weeks to judge a value. Build model features from past weeks only.

## Model

`notebooks/dengue_risk_model.ipynb` predicts whether next week's cases in a district will be High (above that district's 2010–2022 75th percentile). Features are in `src/features.py`.

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/jupyter lab notebooks/dengue_risk_model.ipynb
```

Test results, 2025–2026:

| | PR-AUC | F1 | Recall | Precision | Outbreak starts caught |
|---|---|---|---|---|---|
| Random Forest (chosen) | 0.880 | 0.814 | 0.846 | 0.785 | 32% |
| Naive Bayes (baseline) | 0.864 | 0.793 | 0.891 | 0.714 | 59% |
| Rule: same as this week | 0.869 | 0.799 | 0.803 | 0.795 | 0% |

The model beats the simple rule only slightly overall. Its main advantage is catching some weeks where a district moves from Low to High.

The model assumes this week's count is available when predicting. Official reports are published later than that, so a live version would run behind.

## API

```bash
.venv/bin/python -m uvicorn api.main:app --reload   # then open http://127.0.0.1:8000/docs
.venv/bin/python -m pytest                          # tests
```

| Endpoint | Returns |
|---|---|
| `GET /health` | Status and latest data week |
| `GET /model` | Model name, cutoff and test scores |
| `GET /districts` | Districts and their High limits |
| `GET /predictions?week=2026-06-03` | Risk for all 25 districts, with real outcomes for past weeks |
| `GET /predictions/{district}?week=2026-06-03` | One district, with main reasons and the real outcome if known |
| `GET /history/{district}?weeks=104` | Weekly cases and weather for charts |
| `POST /predict` | Risk from figures you type in |

Past weeks are limited to 28 Dec 2024 onwards, because the model was trained on earlier ones. The API deploys on Vercel using `pyproject.toml` (packages) and `vercel.json` (settings).

Live API: https://dengue-risk-sl.vercel.app/docs

## Front end

A Next.js app in `web/`. It passes `/api/...` requests on to the live API; set `API_URL` to use a different one.

```bash
cd web
npm install
npm run dev   # then open http://localhost:3000
```

On Vercel it is a second project with **Root Directory** set to `web`.

## Sources

- Dengue: Weekly Epidemiological Reports, Epidemiology Unit, Ministry of Health, Sri Lanka, obtained through the [denguedatahub](https://github.com/thiyangt/denguedatahub) R package (GPL-3), commit `6fd04ff`.
- Map: [svg-maps](https://github.com/VictorCazanave/svg-maps/tree/master/packages/sri-lanka) (CC BY 4.0), recoloured.
- Weather: [NASA POWER](https://power.larc.nasa.gov/) daily API.
