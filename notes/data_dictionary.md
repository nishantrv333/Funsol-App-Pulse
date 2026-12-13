# Data dictionary

## data/apps.csv (one row per app, US storefront)
| Column | Meaning |
|---|---|
| package | Android package name, the key used in every join |
| title, account, category | Store title, Play developer account, store category |
| confidence, attribution_evidence | How the account is tied to Funsol (see notes/attribution.md) |
| installs_bucket, installs_min, installs_estimate | Public install bucket, its lower bound, and Google's estimate behind it |
| rating_avg, rating_count | Rating and number of ratings the store shows |
| h1 … h5 | Star histogram as shown (a country's mix scaled to the global count) |
| written_reviews | Store-reported written review count for this storefront |
| version, released, updated, days_since_update | Listing version and dates; days counted to 13 Dec 2026 |
| iap_range, iap_max_usd | In-app purchase price range and its top price |
| contact_email, whats_new | Support email on the listing, latest release notes |
| ratings_per_1k_installs | rating_count / installs_estimate × 1000 |

## data/reviews_tagged.csv (one row per unique review)
| Column | Meaning |
|---|---|
| review_id, package, title, account | Google's review ID and the app it belongs to |
| stars, created_utc | Star rating and timestamp (Google uses the last edit time) |
| app_version, helpful | Build the reviewer used; "helpful" votes |
| text, text_len, latin_script | Review text, its length, and whether it is mostly Latin script |
| replied, reply_utc, reply_hours, reply_text | Developer reply (names in greetings masked) and hours from review to reply |
| t_ads, t_not_working, t_paywall_price, t_misleading, t_compatibility, t_performance | Theme flags from keyword rules |
| text_sentiment, star_text_mismatch, short_text | Rough text sentiment; 1–2★ review with positive words; 3 words or fewer |
| r_asks_5_stars, r_premium_upsell, r_apology, r_package_leak, r_non_latin | What the reply does |
| r_misfire, r_upsell_only | Reply asked a 1–2★ complainer for 5 stars; complaint answered only with a Premium pitch |
| source_file, raw_rows | Raw export the row came from; how many raw rows shared the ID |

## data/peers.csv
Competitor cards from each app's "Similar apps" cluster: funsol_package, peer_package, peer_title, peer_developer, peer_genre, peer_installs, peer_rating.

## data/storefronts.csv
PDF Reader, Editor & Scanner read in the US, UK, Pakistan and UAE storefronts: rating, count and histogram per storefront.
