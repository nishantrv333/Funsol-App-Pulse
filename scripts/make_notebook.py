"""Write notebooks/funsol_app_pulse.ipynb: a short walk-through of the analysis in DuckDB SQL."""
import os
import nbformat as nbf

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
nb = nbf.v4.new_notebook()
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
    md("# Funsol App Pulse: walk-through\n"
       "Public Google Play data for Funsol's apps, read 13 Dec 2026. Each cell answers one question with DuckDB SQL "
       "over the clean CSVs in `data/` (built by `scripts/build_tables.py` and `scripts/tag_reviews.py`)."),
    code("import duckdb, os\n"
         "os.chdir('..') if os.path.basename(os.getcwd()) == 'notebooks' else None\n"
         "apps = 'read_csv(\"data/apps.csv\", sample_size=-1)'\n"
         "reviews = 'read_csv(\"data/reviews_tagged.csv\", sample_size=-1)'"),
    md("## 1. How big is each developer account?"),
    code('duckdb.sql(f"""\n'
         'SELECT account, count(*) AS apps, sum(installs_estimate) AS installs,\n'
         '       round(sum(rating_avg * rating_count) / sum(rating_count), 2) AS rating\n'
         'FROM {apps} GROUP BY account ORDER BY installs DESC\n'
         '""").df()'),
    md("## 2. Which apps are being reviewed below their store rating? (last 90 days)"),
    code('duckdb.sql(f"""\n'
         'SELECT a.title, round(a.rating_avg, 2) AS store, count(*) AS reviews_90d,\n'
         '       round(avg(r.stars), 2) AS recent, round(avg(r.stars) - a.rating_avg, 2) AS gap\n'
         'FROM {reviews} r JOIN {apps} a USING (package)\n'
         "WHERE r.created_utc::TIMESTAMP >= TIMESTAMP '2026-12-13' - INTERVAL 90 DAY\n"
         'GROUP BY a.title, a.rating_avg HAVING count(*) >= 20 ORDER BY gap\n'
         '""").df()'),
    md("## 3. What do 1 and 2-star reviews complain about?"),
    code('duckdb.sql(f"""\n'
         'SELECT count(*) AS low_reviews,\n'
         '       round(avg(t_ads::DOUBLE), 3) AS ads, round(avg(t_not_working::DOUBLE), 3) AS not_working,\n'
         '       round(avg(t_paywall_price::DOUBLE), 3) AS paywall, round(avg(star_text_mismatch::DOUBLE), 3) AS positive_words\n'
         'FROM {reviews} WHERE stars <= 2\n'
         '""").df()'),
    md("## 4. Which release made things worse?"),
    code('duckdb.sql(f"""\n'
         'SELECT title, app_version, count(*) AS reviews, round(avg(stars), 2) AS avg_stars,\n'
         '       round(avg((stars = 1)::DOUBLE), 3) AS one_star_share, min(created_utc)::DATE AS first_review\n'
         "FROM {reviews} WHERE app_version IS NOT NULL AND title IN ('Phone Clone - Phone Switch', 'PDF Reader, Editor & Scanner')\n"
         'GROUP BY title, app_version HAVING count(*) >= 10 ORDER BY title, first_review\n'
         '""").df()'),
    md("## 5. Reply desk: rate, speed and misfires"),
    code('duckdb.sql(f"""\n'
         'SELECT title, round(avg(replied::DOUBLE), 3) AS reply_rate,\n'
         '       median(reply_hours) FILTER (WHERE reply_hours >= 0) AS median_hours,\n'
         '       count(*) FILTER (WHERE r_misfire) AS five_star_ask_on_complaint\n'
         'FROM {reviews} GROUP BY title ORDER BY reply_rate\n'
         '""").df()'),
    md("## 6. Data-quality checks\nThe full list is written by `scripts/run_analysis.py`."),
    code("import pandas as pd\npd.read_csv('outputs/data_quality.csv')[['check', 'status']]"),
]
nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
os.makedirs(os.path.join(ROOT, "notebooks"), exist_ok=True)
nbf.write(nb, os.path.join(ROOT, "notebooks", "funsol_app_pulse.ipynb"))
print("notebook written")
