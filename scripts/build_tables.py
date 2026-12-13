"""Step 1: turn the raw Google Play exports in raw/ into clean tables in data/.

Run from the project root:  python scripts/build_tables.py
Outputs (all CSV, UTF-8):
  data/apps.csv          one row per Funsol app (listing metrics, US storefront)
  data/reviews.csv       one row per unique review (newest-first sample, US storefront)
  data/peers.csv         competitor cards from each app's "Similar apps" cluster
  data/storefronts.csv   PDF Reader listing read in four storefronts (US, GB, PK, AE)
"""
import json, os, re, sys
from datetime import datetime, timezone
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from load_raw import _open, _compact_stdout, review_rows, RAW

ROOT = os.path.join(os.path.dirname(__file__), "..")
DATA = os.path.join(ROOT, "data")
os.makedirs(DATA, exist_ok=True)
SNAPSHOT = "2026-12-13"

# ---------------------------------------------------------------- listings
def listing_records():
    recs = []
    t = _open(os.path.join(RAW, "listings_batch1.json"))
    for c in t["data"]["alexandria"]:
        if c.get("data"):
            recs.append(("US", c["data"]))
    for a in _compact_stdout(_open(os.path.join(RAW, "listings_batch2_compact.json"))):
        recs.append(("US", a))
    for a in _compact_stdout(_open(os.path.join(RAW, "reviews_p1_C_and_listings3.json")))["apps"]:
        recs.append(("US", a))
    for a in _compact_stdout(_open(os.path.join(RAW, "reviews_p3_B_markets.json")))["markets"]:
        cc = re.search(r"gl=([A-Z]{2})", a["source_url"]).group(1)
        recs.append((cc, a))
    return recs

# How each Play developer account is tied to Funsol (checked by hand, see docs/attribution.md)
ACCOUNTS = {
    "Utility Spark": ("confirmed", "Support email publishing@apps.funsol.ai on its listings; Ajman Media City address used by Funsol Technologies FZE LLC"),
    "BrightWave Apps": ("confirmed", "Support email developer@pub.funsoltech.com; privacy pages named funsol-tech"),
    "FUNSOL TECHNOLOGIES LLC": ("confirmed", "Account is in Funsol's own name"),
    "Global Private Networks": ("linked", "Shares app-ads.txt host j1cc89633.app-ads-txt.com with FUNSOL TECHNOLOGIES LLC; its developer page features GeoVPN; its review replies use the same templates as Funsol's accounts"),
}

def iap_max(s):
    if not s: return None
    nums = [float(x.replace(",", "")) for x in re.findall(r"[\d,]+\.\d+", s)]
    return max(nums) if nums else None

apps, store = [], []
for cc, a in listing_records():
    r = a.get("rating") or {}
    h = r.get("histogram") or {}
    row = dict(
        package=a["package"], title=a["title"], account=a.get("developer_name"),
        category=(a.get("cat") or [c["name"] for c in a.get("categories") or []] or [None])[0],
        installs_bucket=a.get("installs_display"), installs_min=a.get("installs_min"),
        installs_estimate=a.get("installs_estimate"),
        rating_avg=r.get("average"), rating_count=r.get("count"), written_reviews=r.get("review_count"),
        h1=h.get("1"), h2=h.get("2"), h3=h.get("3"), h4=h.get("4"), h5=h.get("5"),
        version=a.get("version"), released=a.get("released"), updated=a.get("updated"),
        updated_ms=a.get("updated_at_ms"), released_ms=a.get("released_at_ms"),
        iap_range=a.get("in_app_purchases"), contact_email=a.get("developer_email"),
        whats_new=re.sub(r"<[^>]+>", " ", a.get("recent_changes_html") or "").strip() or None,
        storefront=cc,
    )
    if cc == "US":
        apps.append((row, a))
    store.append(row)

app_df = pd.DataFrame([r for r, _ in apps]).drop_duplicates("package")
app_df["confidence"] = app_df["account"].map(lambda x: ACCOUNTS[x][0])
app_df["attribution_evidence"] = app_df["account"].map(lambda x: ACCOUNTS[x][1])
app_df["iap_max_usd"] = app_df["iap_range"].map(iap_max)
for col in ["updated_ms", "released_ms"]:
    app_df[col.replace("_ms", "_date")] = pd.to_datetime(app_df[col], unit="ms", utc=True).dt.date
app_df["days_since_update"] = (pd.Timestamp(SNAPSHOT) - pd.to_datetime(app_df["updated_date"])).dt.days
app_df["ratings_per_1k_installs"] = (app_df["rating_count"] / app_df["installs_estimate"] * 1000).round(2)
app_df = app_df.drop(columns=["updated_ms", "released_ms", "storefront"])
app_df = app_df.sort_values("installs_estimate", ascending=False)
app_df.to_csv(os.path.join(DATA, "apps.csv"), index=False)

pdf = "com.pdfviewer.pdfreader.eagle.apps"
sf = pd.DataFrame([r for r in store if r["package"] == pdf]).drop_duplicates("storefront")
sf[["package", "title", "storefront", "rating_avg", "rating_count", "h1", "h2", "h3", "h4", "h5", "iap_range"]] \
    .to_csv(os.path.join(DATA, "storefronts.csv"), index=False)

# ---------------------------------------------------------------- peers
peer_rows = []
for row, a in apps:
    for cl in a.get("similar") or []:
        if cl["name"].startswith("More by"):
            continue
        for it in cl["items"]:
            peer_rows.append(dict(funsol_package=row["package"], peer_package=it["package"],
                                  peer_title=it["title"], peer_developer=it["developer"],
                                  peer_genre=it["genre"], peer_installs=it["installs_display"],
                                  peer_rating=it["rating"]))
peers = pd.DataFrame(peer_rows).drop_duplicates(["funsol_package", "peer_package"])
peers.to_csv(os.path.join(DATA, "peers.csv"), index=False)

# ---------------------------------------------------------------- reviews
rv = pd.DataFrame(review_rows())
rv["raw_rows"] = rv.groupby("review_id")["review_id"].transform("size")   # >1 = duplicate across exports
rv = rv.drop_duplicates("review_id")
rv["created_utc"] = pd.to_datetime(rv["created_ms"], unit="ms", utc=True)
rv["reply_utc"] = pd.to_datetime(rv["reply_ms"], unit="ms", utc=True)
rv["replied"] = rv["reply_ms"].notna()
rv["reply_hours"] = ((rv["reply_ms"] - rv["created_ms"]) / 3.6e6).round(1)
rv["text_len"] = rv["text"].fillna("").str.len()
rv["latin_script"] = rv["text"].fillna("").map(
    lambda s: (sum(ch.isascii() for ch in s if ch.isalpha()) / max(1, sum(ch.isalpha() for ch in s))) >= 0.8)
rv = rv.merge(app_df[["package", "title", "account"]], on="package", how="left")
rv = rv.sort_values(["package", "created_ms"], ascending=[True, False])
cols = ["review_id", "package", "title", "account", "stars", "created_utc", "app_version", "helpful",
        "text", "text_len", "latin_script", "replied", "reply_utc", "reply_hours", "reply_text",
        "source_file", "raw_rows"]
rv[cols].to_csv(os.path.join(DATA, "reviews.csv"), index=False)

print(f"apps {len(app_df)} | reviews {len(rv)} (from {int(rv['raw_rows'].sum())} raw rows) | peers {len(peers)} | storefront rows {len(sf)}")
