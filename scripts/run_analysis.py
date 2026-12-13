"""Step 3: run every query in sql/analysis.sql, run the data-quality checks,
and write the results to outputs/ (CSV) plus docs/data.js for the web page (GitHub Pages serves docs/).

Run from the project root:  python scripts/run_analysis.py
"""
import json, os, re
import duckdb
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
os.makedirs("outputs", exist_ok=True)
SNAPSHOT_MS = 1797173600000  # 13 Dec 2026, when the store pages were read

# ------------------------------------------------------------------ SQL
sql = open("sql/analysis.sql").read()
blocks = re.split(r"^-- name: (\w+)\s*$", sql, flags=re.M)[1:]
results = {}
con = duckdb.connect()
for name, body in zip(blocks[::2], blocks[1::2]):
    df = con.execute(body.strip().rstrip(";")).df()
    df.to_csv(f"outputs/{name}.csv", index=False)
    results[name] = df
    print(f"{name:22s} {len(df):4d} rows")

# ------------------------------------------------------------------ data quality
apps = pd.read_csv("data/apps.csv")
rv = pd.read_csv("data/reviews_tagged.csv")
sf = pd.read_csv("data/storefronts.csv")
checks = []
def check(name, scope, passed, detail, level_if_fail="WARN"):
    checks.append(dict(check=name, scope=scope, status="PASS" if passed else level_if_fail, detail=detail))

dups = int((rv["raw_rows"] - 1).sum())
check("Duplicate reviews removed", "reviews", True,
      f"{int(rv['raw_rows'].sum())} raw rows -> {len(rv)} unique review IDs ({dups} duplicates dropped)")
check("Stars are whole numbers 1-5", "reviews", rv["stars"].between(1, 5).all(), "all stars inside 1-5", "FAIL")
created = pd.to_datetime(rv["created_utc"], utc=True, format="ISO8601").astype("int64") // 10**6
check("No review dated after the snapshot", "reviews", (created <= SNAPSHOT_MS).all(),
      f"latest review {rv['created_utc'].max()[:16]} UTC", "FAIL")
rep = rv[rv["replied"]]
early = rep[rep["reply_hours"] < 0]
check("Every reply comes after its review", "reviews", early.empty,
      f"{len(early)} of {len(rep)} replies are older than the review: the store dates a review by its last edit, so these users "
      f"edited after the developer answered (one says 'taking 3 stars from my review'); reply-time stats leave them out")
miss_v = rv["app_version"].isna().mean()
check("App version present on reviews", "reviews", miss_v < 0.10,
      f"{miss_v:.1%} of reviews carry no app version (user had uninstalled or hid it); version charts use the rest")
check("Review text present", "reviews", rv["text"].notna().all(), f"{rv['text'].isna().sum()} empty texts")
check("Reviews in non-Latin scripts", "reviews", True,
      f"{(~rv['latin_script']).mean():.1%} written in other scripts (Arabic, Bengali, Kannada...); English rules miss them, so theme shares are a floor")

def ver_tuple(v):
    try: return tuple(int(x) for x in str(v).split("."))
    except ValueError: return None
newer = []
for _, a in apps.dropna(subset=["version"]).iterrows():
    lv = ver_tuple(a["version"])
    vs = rv.loc[rv["package"] == a["package"], "app_version"].dropna().map(ver_tuple).dropna()
    n = sum(1 for t in vs if t > lv) if lv else 0
    if n: newer.append(f"{a['title']} ({n} reviews on a build newer than the listed {a['version']})")
check("Review versions no newer than the store listing", "reviews x apps", not newer,
      "; ".join(newer) + " - consistent with a staged rollout, so the listing version alone can mislead" if newer else "ok")

rated = apps.dropna(subset=["h1"]).copy()
rated["hist_total"] = rated[["h1", "h2", "h3", "h4", "h5"]].sum(axis=1)
rated["gap"] = (rated["rating_count"] - rated["hist_total"]).abs() / rated["rating_count"]
bad = rated[rated["gap"] > 0.005]
check("Histogram adds up to the rating count (within 0.5%)", "apps", bad.empty,
      f"largest gap {rated['gap'].max():.2%} ({rated.loc[rated['gap'].idxmax(), 'title']}): the bars are the storefront's percentages scaled to the global count, so small gaps are rounding; shares are taken from the bars, totals from the count")
rated["hist_avg"] = (rated["h1"] + 2*rated["h2"] + 3*rated["h3"] + 4*rated["h4"] + 5*rated["h5"]) / rated["hist_total"]
d = (rated["hist_avg"] - rated["rating_avg"]).abs()
check("Histogram average matches the shown rating (within 0.025)", "apps", (d <= 0.025).all(),
      f"largest difference {d.max():.3f} ({rated.loc[d.idxmax(), 'title']}, {int(rated.loc[d.idxmax(), 'rating_count']):,} ratings)")

BUCKETS = [1, 5, 10, 50, 100, 500, 1_000, 5_000, 10_000, 50_000, 100_000, 500_000, 1_000_000,
           5_000_000, 10_000_000, 50_000_000, 100_000_000, 500_000_000]
def in_bucket(r):
    nxt = next((b for b in BUCKETS if b > r["installs_min"]), None)
    return r["installs_min"] <= r["installs_estimate"] < (nxt or float("inf"))
ok = apps.apply(in_bucket, axis=1)
check("Install estimate sits inside its public bucket", "apps", ok.all(),
      "all estimates inside their bucket" if ok.all() else "; ".join(apps.loc[~ok, "title"]))

no_rating = apps[apps["rating_avg"].isna() & (apps["installs_min"] >= 10_000)]
check("Apps with 10K+ installs show a rating", "apps", no_rating.empty,
      ", ".join(f"{t} ({b})" for t, b in zip(no_rating["title"], no_rating["installs_bucket"])) +
      " show no US rating; ratings are now shown per country, so these need a check in their main markets")
no_mail = apps[apps["contact_email"].isna()]
check("Listing shows a support email", "apps", no_mail.empty, f"{len(no_mail)} of {len(apps)} listings returned no email: " + ", ".join(no_mail["title"].head(6)) + ("..." if len(no_mail) > 6 else ""))
dup_titles = apps[apps.duplicated("title", keep=False)]["title"].unique()
check("App titles are unique", "apps", len(dup_titles) == 0,
      f"'{', '.join(dup_titles)}' is used by two different packages; all joins use the package name, never the title")
titles = sf["title"].nunique()
check("One app = one title across storefronts", "storefronts", titles == 1,
      f"PDF Reader is listed under {titles} titles ({' / '.join(sf['title'].unique())}) - another reason to key on package")
sf["hist_total"] = sf[["h1", "h2", "h3", "h4", "h5"]].sum(axis=1)
check("Star histograms can be added across storefronts", "storefronts", False,
      "same rating count (173,062) in US, GB, PK and AE but a different star mix in each: the store scales a country's mix to the global count, so never sum histograms across countries", "INFO")

dq = pd.DataFrame(checks)
dq.to_csv("outputs/data_quality.csv", index=False)
print("\n", dq["status"].value_counts().to_dict())

# ------------------------------------------------------------------ data for the dashboard
def records(df):
    return json.loads(df.to_json(orient="records", date_format="iso"))

low = rv[rv["stars"] <= 2]
quotes = []
for theme, col in [("Too many ads", "t_ads"), ("Does not work / bugs", "t_not_working"),
                   ("Paywall / price / refund", "t_paywall_price"), ("Fake / misleading", "t_misleading")]:
    q = low[low[col] & low["text"].str.len().between(40, 170) & low["latin_script"]].sort_values("helpful", ascending=False)
    for _, r in q.head(3).iterrows():
        quotes.append(dict(theme=theme, app=r["title"], stars=int(r["stars"]), text=r["text"], helpful=int(r["helpful"]),
                           date=r["created_utc"][:10], review_id=r["review_id"], package=r["package"]))
cut = lambda s, n: s if len(s) <= n else s[:n].rsplit(" ", 1)[0].rstrip(" ,.!-") + "…"
misfires = [dict(app=r["title"], stars=int(r["stars"]), text=cut(r["text"], 150), reply=cut(r["reply_text"], 150))
            for _, r in rv[rv["r_misfire"]].iterrows()]

stars_dist = rv.groupby(["package", "stars"]).size().unstack(fill_value=0).reset_index()
payload = dict(
    snapshot="13 Dec 2026",
    totals=dict(apps=len(apps), accounts=apps["account"].nunique(),
                installs_all=int(apps["installs_estimate"].sum()),
                installs_confirmed=int(apps.loc[apps["confidence"] == "confirmed", "installs_estimate"].sum()),
                ratings=int(apps["rating_count"].sum()), reviews=len(rv), low_reviews=len(low),
                review_apps=int(rv["package"].nunique()),
                reply_rate=round(float(rv["replied"].mean()), 3),
                median_reply_h=float(rv.loc[rv["reply_hours"] >= 0, "reply_hours"].median()),
                emoji_code_replies=int(rv["r_emoji_code"].sum()), package_leak_replies=int(rv["r_package_leak"].sum())),
    apps=records(apps), **{k: records(v) for k, v in results.items()},
    data_quality=records(dq), quotes=quotes, misfires=misfires,
    stars_dist=records(stars_dist),
    peers=records(pd.read_csv("data/peers.csv")),
)
os.makedirs("docs", exist_ok=True)
with open("docs/data.js", "w") as f:
    f.write("window.PULSE = " + json.dumps(payload, ensure_ascii=False) + ";\n")
print("docs/data.js", os.path.getsize("docs/data.js") // 1024, "KB")
