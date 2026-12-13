"""Step 2: tag every review with simple, transparent rules (no black-box model).

Each rule is a regular expression you can read and change below.
Output: data/reviews_tagged.csv
"""
import os, re
import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
rv = pd.read_csv(os.path.join(ROOT, "data", "reviews.csv"))
# privacy: some replies greet the reviewer by full name ("Dear Jane Doe,"), so mask it
rv["reply_text"] = rv["reply_text"].str.replace(r"^(Dear|Hi|Hello|Hey)\s+[^,!.]{1,40}([,!.])", r"\1 [name]\2", regex=True)
text = rv["text"].fillna("").str.lower()
reply = rv["reply_text"].fillna("").str.lower()

# ---- complaint themes (a review can carry several)
THEMES = {
    "ads":            r"\bads?\b|\badds\b|advert|advertis|anuncio|commercial|إعلان|অ্যাড|विज्ञापन|temu",
    "paywall_price":  r"premium|subscri|\bpay|paid|money|price|expensive|charg|refund|trial|purchase|\bcost|billing|\$|euro|rupee|\brs\b|free.{0,25}(?:not|but|then)|asks? for (?:money|payment)|payment",
    "not_working":    r"not work|n'?t work|dont work|not working|no work|stopped|crash|bug|error|stuck|freez|not open|won'?t open|n'?t open|not respond|no respon|glitch|fail|unable|can'?t|cannot|doesn'?t|does not|nothing happen|black screen|no sound",
    "misleading":     r"fake|scam|mislead|\blie|liar|cheat|fraud|not what|n'?t do what|says it|clickbait|false|dishonest|hidden",
    "compatibility":  r"connect|pair|\bpin\b|my tv|\btv\b|brand|compatib|not support|n'?t support|samsung|\blg\b|roku|bluetooth|wi-?fi|\bac\b|device",
    "performance":    r"slow|lag|battery|heat|hang|loading|takes? (?:too )?long|forever",
}
for k, pat in THEMES.items():
    rv[f"t_{k}"] = text.str.contains(pat, regex=True)

# ---- rough text sentiment, used only to spot star/text mismatches and reply misfires
POS = r"\bgood\b|\bnice\b|great|best|excellent|love|super|awesome|amazing|perfect|useful|helpful|\bwow\b|fantastic|superb|cool|thank|👍|❤|😍|🥰|💯|gud|very nice|beautiful"
NEG = r"not good|no good|n'?t good|bad|worst|useless|waste|scam|fake|poor|terrible|horrible|hate|rubbish|trash|thrash|bekar|vekar|pathetic|disgust|lousy|suck|annoy|uninstall|ripoff|rip off|\bno use\b|not (?:work|useful|nice|great)|😡|🤬|🤮|👎|😔|💩"
pos, neg = text.str.contains(POS, regex=True), text.str.contains(NEG, regex=True)
complaint = rv[[f"t_{k}" for k in THEMES]].any(axis=1)
rv["text_sentiment"] = "unclear"
rv.loc[pos & ~neg & ~complaint, "text_sentiment"] = "positive"
rv.loc[neg | complaint, "text_sentiment"] = "negative"
rv["star_text_mismatch"] = (rv["stars"] <= 2) & (rv["text_sentiment"] == "positive")
rv["short_text"] = rv["text"].fillna("").str.split().str.len() <= 3

# ---- what kind of reply did the developer post?
rv["r_asks_5_stars"] = reply.str.contains(r"5 stars|⭐⭐⭐⭐⭐|five stars", regex=True)
rv["r_premium_upsell"] = reply.str.contains(r"premium|pro version", regex=True)
rv["r_apology"] = reply.str.contains(r"sorry|apolog|regret|that shouldn'?t have happened", regex=True)
rv["r_emoji_code"] = reply.str.contains(r":[a-z_]+:", regex=True)   # e.g. ":pray:" shown as text instead of the emoji
rv["r_package_leak"] = rv.apply(lambda r: isinstance(r["reply_text"], str) and r["package"].lower() in r["reply_text"].lower(), axis=1)
rv["r_non_latin"] = rv["reply_text"].fillna("").map(
    lambda s: bool(s) and sum(ch.isascii() for ch in s if ch.isalpha()) / max(1, sum(ch.isalpha() for ch in s)) < 0.5)
# a "misfire" = a reply asking for 5 stars posted under a negative 1-2 star review
rv["r_misfire"] = rv["replied"] & (rv["text_sentiment"] == "negative") & (rv["stars"] <= 2) & rv["r_asks_5_stars"]
# an "upsell-only" reply = a complaint answered with a Premium pitch and no apology
rv["r_upsell_only"] = rv["replied"] & (rv["stars"] <= 2) & rv["r_premium_upsell"] & ~rv["r_apology"]

rv.to_csv(os.path.join(ROOT, "data", "reviews_tagged.csv"), index=False)

low = rv[rv.stars <= 2]
print("reviews", len(rv), "| 1-2 star", len(low))
for k in THEMES:
    print(f"  {k:14s} share of 1-2 star: {low[f't_{k}'].mean():.1%}")
print("  positive text under 1-2 stars:", f"{low['star_text_mismatch'].mean():.1%}")
print("misfires", int(rv.r_misfire.sum()), "| upsell-only", int(rv.r_upsell_only.sum()), "| package leaks", int(rv.r_package_leak.sum()), "| asks 5 stars", int(rv.r_asks_5_stars.sum()))
