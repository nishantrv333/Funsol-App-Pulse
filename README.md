# Funsol App Pulse

An app performance and user behaviour review of Funsol Technologies' Google Play portfolio, built on public data only. I made it for the **Associate Data Analyst** role at Funsol to show the work the job describes: explore app performance, understand user behaviour, investigate issues, check the data, and explain what it means in plain English.

**Live dashboard:** https://nishantrv333.github.io/funsol-app-pulse/ (served from `docs/`)

Data read from Google Play on **13 Dec 2026**: 28 store listings across 4 developer accounts, 1,224 unique recent reviews for 13 apps, 132 competitor cards, and one app read in 4 country storefronts.

## What I found

| | Finding | Number |
|---|---|---|
| 1 | Three apps are being reviewed far below the rating the store shows | Music Player & MP3 Player −1.59, Recover Deleted Messages −1.11, Phone Clone −0.84 (last 90 days vs store rating) |
| 2 | Ads are the top reason for unhappy reviews, about twice as common as bugs | 24.5% of 1–2★ reviews mention ads (50% for Auto Clicker, 39% for Universal TV Remote) vs 12.8% for "doesn't work" |
| 3 | Two recent releases were received worse than the build before | Phone Clone 1.30: 2.85★, 38% one-star (1.27: 3.72★). PDF Reader 4.0.40: 3.65★ (4.0.33: 4.73★) |
| 4 | The reply desk is fast, but the auto-replies misfire | 76% of reviews answered, median 21 h; 11 complaints were asked for 5 stars; 4 replies show the raw package name; Recover Deleted Messages left 93 of 120 sampled reviews unanswered until December |
| 5 | One in eight unhappy reviews has positive words ("good", "nice") | 12.2% of 1–2★ reviews: likely mis-taps worth a polite reply |
| 6 | Ratings differ by country, and the histogram is a country mix scaled to the global count | PDF Reader one-star share: US 11.4%, UAE 11.0%, Pakistan 7.4%, UK 6.9%, all on the same 173,062 ratings |
| 7 | The portfolio is much bigger than the company website says | ~110M installs (Google's estimates) on the three confirmed accounts; funsoltech.com says 22M+ |

What I'd do first: an A/B test capping interstitial ads on Auto Clicker and Universal TV Remote; a staged-rollout alarm on per-build one-star share; fix the reply templates; show prices before the paywall; report ratings per market. Details, owners and success metrics are on the dashboard.

## Review it in two minutes

1. Open the dashboard (link above) and read the title, the four key figures and the first chart.
2. Open `sql/analysis.sql`: 11 DuckDB queries, one question each.
3. Open `outputs/data_quality.csv`: 16 checks, including what each warning changed.
4. Open `excel/funsol_app_pulse.xlsx`: the same summary rebuilt with COUNTIFS, AVERAGEIFS and INDEX/MATCH.

## How it works

```
raw/  (Google Play exports, unchanged except reviewer names removed)
  └─ scripts/build_tables.py   → data/apps.csv, reviews.csv, peers.csv, storefronts.csv
      └─ scripts/tag_reviews.py → data/reviews_tagged.csv  (keyword rules for themes, text sentiment, reply types)
          └─ scripts/run_analysis.py → runs sql/analysis.sql + 16 data checks → outputs/*.csv, docs/data.js
              └─ scripts/build_workbook.py → excel/funsol_app_pulse.xlsx
```

Run everything again with:

```bash
pip install -r requirements.txt
./run_all.sh
```

`notebooks/funsol_app_pulse.ipynb` walks through the main questions with `duckdb.sql(...)`.

## Data checks that changed the analysis

- **40 duplicate reviews** across exports, removed by review ID.
- **11 replies dated before their review:** Google dates a review by its last edit, so these users changed their review after Funsol replied. Reply-time figures leave them out.
- **Builds newer than the store listing** on 6 apps (for example PDF Reader reviews on 4.0.38–4.0.40 while the listing says 4.0.36): a staged rollout, so version analysis uses the review's own version.
- **Titles are not unique** ("TV Cast - Screen Mirroring" is two different apps, and PDF Reader has another title in Pakistan), so every join uses the package name.
- **Edge Lighting has 10M+ installs but no US rating**, while US reviews keep arriving; ratings are now shown per country.
- **17.6% of reviews carry no app version**; version charts use the rest.

## Who published what

Funsol publishes under several Play developer names. `notes/attribution.md` lists the evidence for each. Three accounts are confirmed from Funsol email domains or name (Utility Spark, BrightWave Apps, FUNSOL TECHNOLOGIES LLC); Global Private Networks is marked **linked**, not confirmed, and is shown separately in the totals.

## Limits

- Reviews are the US storefront's newest 24–120 per app, so they show recent experience, not all-time opinion. People who write reviews are harsher than people who only tap stars, so the "recent vs store" gap is best read app against app.
- Keyword rules read English; 3.9% of reviews are in other scripts, so theme shares are a floor.
- Install figures are Google's estimates behind the public install buckets.
- No internal data was used. With Play Console and analytics access, the same queries would run on retention, crash rate, ad revenue and refunds.

## Skills shown

| Funsol job description | Where in this project |
|---|---|
| Explore user behaviour and app/game performance | Recent-vs-store rating, review velocity, ratings per 1K installs, weekly trends |
| Identify trends and investigate performance issues | Version health per build; Phone Clone 1.30 and PDF Reader 4.0.40 flagged |
| Ask the right questions, look beyond the obvious | Edited-after-reply reviews, staged rollouts, country-specific histograms, misfiring auto-replies |
| Suggest improvements from evidence | Five actions with owner, metric and stop rule |
| Explain findings simply | Dashboard written as findings, not charts |
| Attention to detail, check data accuracy | 16 data-quality checks in `outputs/data_quality.csv` |
| Excel / Google Sheets and SQL | `excel/funsol_app_pulse.xlsx` (262 formulas), `sql/analysis.sql` (DuckDB) |

## Sources

Public Google Play store listings and user reviews (play.google.com), collected 13 Dec 2026 through Firecrawl's Google Play reader. Funsol company facts from funsoltech.com and the job post at hiring.funsoltech.com. Reviewer names are not stored; names inside developer replies are masked.

---
Nishant Vatnal · [linkedin.com/in/nishant-vatnal](https://www.linkedin.com/in/nishant-vatnal) · [github.com/nishantrv333](https://github.com/nishantrv333) · Not affiliated with Funsol Technologies.
