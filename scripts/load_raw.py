"""Read every raw Firecrawl / Alexandria export in raw/ into plain Python rows.

Two shapes exist on disk:
  * compact exports made with jq in Firecrawl's workspace (short keys)
  * full responses saved straight from the API (long keys)
Both are normalised to the same review row here.
"""
import json, glob, os

RAW = os.path.join(os.path.dirname(__file__), "..", "raw")

def _open(path):
    t = json.load(open(path))
    if isinstance(t, list):            # tool envelope [{type,text}]
        t = json.loads(t[0]["text"])
    return t

def _compact_stdout(t):
    d = t["data"]["alexandria"][0]["data"]
    return json.loads(d["stdout"]) if "stdout" in d else None

def review_rows():
    """Yield one dict per review, tagged with the file it came from."""
    for f in sorted(glob.glob(os.path.join(RAW, "*.json"))):
        t = _open(f)
        name = os.path.basename(f)
        if name.startswith("reviews_"):                    # compact shape
            j = _compact_stdout(t)
            pages = j["rev"] if isinstance(j, dict) else j
            for p in pages:
                for r in p["r"]:
                    yield dict(package=p["p"], review_id=r["id"], stars=r["s"],
                               created_ms=r["t"], app_version=r["v"], helpful=r["h"],
                               reply_ms=r["ra"], reply_text=r["rt"] or None,
                               text=r["x"], source_file=name)
        elif name.startswith("full_"):                     # full shape
            for c in t["data"]["alexandria"]:
                if c.get("capability") != "media/app_reviews" or not c.get("data"):
                    continue
                d = c["data"]
                for r in d["reviews"]:
                    yield dict(package=d["package"], review_id=r["review_id"], stars=r["stars"],
                               created_ms=r["created_at_ms"], app_version=r["app_version"],
                               helpful=r["helpful_count"], reply_ms=r["reply_at_ms"],
                               reply_text=(r["reply_text"] or "")[:200] or None,
                               text=r["text"], source_file=name)

def last_tokens():
    """Latest continuation token per package (from the newest file that has one)."""
    tok = {}
    for f in sorted(glob.glob(os.path.join(RAW, "*.json"))):
        t = _open(f); name = os.path.basename(f)
        if name.startswith("reviews_"):
            j = _compact_stdout(t); pages = j["rev"] if isinstance(j, dict) else j
            for p in pages: tok.setdefault(("p1", p["p"]), p["c"])
        elif name.startswith("full_"):
            for c in t["data"]["alexandria"]:
                if c.get("capability") == "media/app_reviews" and c.get("data"):
                    tok[(name, c["data"]["package"])] = c["data"]["continuation"]
    return tok
