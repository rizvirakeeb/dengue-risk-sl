"""Clean the raw weekly dengue counts and reduce 26 health divisions to 25 districts.

Input : data/raw/dengue_weekly_raw.csv
Output: data/processed/dengue_clean.csv
Every change is recorded in the data_flag column.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# Weeks whose counts were published in alphabetical district order against the
# usual (Colombo, Gampaha, Kalutara...) row labels, so they sit on wrong districts.
SCRAMBLED_WEEKS = ["2026-03-30", "2026-06-08", "2026-09-07"]
# Only three divisions have a number this week; the rest are zero.
INCOMPLETE_WEEKS = ["2022-09-10"]

df = pd.read_csv(ROOT / "data/raw/dengue_weekly_raw.csv")
# The source mixes 1/13/2007 and 2026-05-18 date styles.
df["week_start"] = pd.to_datetime(df["start.date"], format="mixed")
report_order = list(df["district"].iloc[:26])

# One week starting 20 Dec 2025 is labelled 2026 week 53; it belongs to 2025.
df.loc[df["week_start"] == "2025-12-20", "year"] = 2025
labels = df.drop_duplicates("week_start").set_index("week_start")[["year", "week"]]

counts = df.pivot(index="week_start", columns="district", values="cases")[report_order]
flags = pd.DataFrame("", index=counts.index, columns=counts.columns)
flags[counts.isna()] = "missing"

# 1. Put scrambled weeks back on the right districts.
for week in pd.to_datetime(SCRAMBLED_WEEKS):
    counts.loc[week, sorted(report_order)] = counts.loc[week, report_order].to_numpy()
    flags.loc[week] = "reordered"

# 2. Blank weeks that exactly repeat the week before.
repeated = (counts == counts.shift(1)).all(axis=1)
counts.loc[repeated] = np.nan
flags.loc[repeated] = "repeated_week"

# 3. Blank incomplete weeks.
incomplete = pd.to_datetime(INCOMPLETE_WEEKS)
counts.loc[incomplete] = np.nan
flags.loc[incomplete] = "incomplete_week"

# 4. Blank zeros where the surrounding 9 weeks normally have 15+ cases.
typical = counts.rolling(9, center=True, min_periods=3).median()
false_zero = (counts == 0) & (typical >= 15)
counts = counts.mask(false_zero)
flags = flags.mask(false_zero, "implausible_zero")

# 5. Flag (but keep) one-week spikes far above both neighbouring weeks.
neighbour = np.maximum(counts.shift(1), counts.shift(-1))
spike = (counts > 60) & (counts > 6 * (neighbour + 5))
flags = flags.mask(spike, "suspect_spike")

# 6. Kalmune is a health division inside Ampara district, so add it to Ampara.
counts["Ampara"] = counts["Ampara"] + counts["Kalmune"]   # blank if either is blank
flags["Ampara"] = flags["Ampara"].where(flags["Ampara"] != "", flags["Kalmune"])
counts, flags = counts.drop(columns="Kalmune"), flags.drop(columns="Kalmune")

out = counts.stack(future_stack=True).rename("cases").to_frame()
out["data_flag"] = flags.stack(future_stack=True).replace("", "ok")
out = out.reset_index().merge(labels, left_on="week_start", right_index=True)
out["district"] = out["district"].replace({
    "NuwaraEliya": "Nuwara Eliya", "Hambanthota": "Hambantota"})
out["cases"] = out["cases"].astype("Int64")
out = out[["year", "week", "week_start", "district", "cases", "data_flag"]]
out = out.sort_values(["week_start", "district"])

known = set(pd.read_csv(ROOT / "data/district_coordinates.csv")["district"])
assert set(out["district"]) == known and len(known) == 25
assert not out.duplicated(["week_start", "district"]).any()
assert not out.duplicated(["year", "week", "district"]).any()

path = ROOT / "data/processed/dengue_clean.csv"
out.to_csv(path, index=False)
print(f"Saved {len(out):,} rows to {path.relative_to(ROOT)}")
print(out["data_flag"].value_counts().to_string())
