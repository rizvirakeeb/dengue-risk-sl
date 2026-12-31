#!/bin/bash
# Builds the full dataset. Run: bash build_dataset.sh
set -e
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -m pip install -q -r requirements-dev.txt
.venv/bin/python scripts/1_clean_dengue.py
.venv/bin/python scripts/2_download_weather.py
.venv/bin/python scripts/3_merge.py
