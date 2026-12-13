#!/usr/bin/env bash
# Rebuild everything from the raw Google Play exports in raw/.
set -euo pipefail
cd "$(dirname "$0")"
python3 scripts/build_tables.py      # raw/ -> data/apps.csv, reviews.csv, peers.csv, storefronts.csv
python3 scripts/tag_reviews.py       # data/reviews.csv -> data/reviews_tagged.csv (themes, sentiment, reply types)
python3 scripts/run_analysis.py      # sql/analysis.sql + 16 data checks -> outputs/*.csv, docs/data.js
python3 scripts/build_workbook.py    # -> excel/funsol_app_pulse.xlsx (live formulas)
