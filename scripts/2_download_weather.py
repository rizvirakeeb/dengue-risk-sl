"""Download daily weather for each district from NASA POWER (free, no API key).

Output: data/raw/weather/<district>.csv
Safe to re-run: districts already downloaded are skipped.
"""
from pathlib import Path
import time
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/raw/weather"
OUT.mkdir(parents=True, exist_ok=True)

URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
VARIABLES = {
    "PRECTOTCORR": "rainfall_mm",
    "T2M": "avg_temp_c",
    "RH2M": "humidity_pct",
}

dengue = pd.read_csv(ROOT / "data/processed/dengue_clean.csv", parse_dates=["week_start"])
start = dengue["week_start"].min()
end = dengue["week_start"].max() + pd.Timedelta(days=6)


def download(lat, lon):
    params = {
        "parameters": ",".join(VARIABLES), "community": "AG", "format": "JSON",
        "latitude": lat, "longitude": lon,
        "start": f"{start:%Y%m%d}", "end": f"{end:%Y%m%d}",
    }
    for attempt in range(1, 5):
        try:
            response = requests.get(URL, params=params, timeout=180)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as error:
            if attempt == 4:
                raise
            print(f"  attempt {attempt} failed ({error}); retrying")
            time.sleep(10 * attempt)


for row in pd.read_csv(ROOT / "data/district_coordinates.csv").itertuples():
    path = OUT / f"{row.district}.csv"
    if path.exists():
        print(f"{row.district}: already downloaded")
        continue
    print(f"{row.district}: downloading...")
    daily = pd.DataFrame(download(row.latitude, row.longitude)["properties"]["parameter"])
    daily = daily.rename(columns=VARIABLES)[list(VARIABLES.values())]
    daily.index = pd.to_datetime(daily.index, format="%Y%m%d")
    daily = daily.mask(daily <= -990)          # NASA marks missing values as -999
    expected = (end - start).days + 1
    if len(daily) != expected:
        raise RuntimeError(f"{row.district}: got {len(daily)} days, expected {expected}")
    daily.rename_axis("date").to_csv(path)
    time.sleep(2)
print("Weather download complete.")
