-- Funsol App Pulse: analysis queries (DuckDB).
-- Run with:  python scripts/run_analysis.py   (each "-- name:" block is saved to outputs/<name>.csv)
-- Tables are read straight from the CSVs in data/.

-- name: portfolio_by_account
-- How big is each Play developer account, and how is it rated?
SELECT account,
       any_value(confidence)                                   AS attribution,
       count(*)                                                AS apps,
       sum(installs_estimate)                                  AS install_estimate,
       count(rating_avg)                                       AS apps_with_rating,
       sum(rating_count)                                       AS ratings,
       round(sum(rating_avg * rating_count) / sum(rating_count), 2) AS rating_weighted
FROM read_csv('data/apps.csv', sample_size = -1)
GROUP BY account
ORDER BY install_estimate DESC;

-- name: app_scorecard
-- One row per app: size, rating health, peers, and what the review sample says.
WITH hist AS (
    SELECT package, h1 + h2 + h3 + h4 + h5 AS hist_total,
           h1 / (h1 + h2 + h3 + h4 + h5)        AS one_star_share
    FROM read_csv('data/apps.csv', sample_size = -1) WHERE h1 IS NOT NULL
), peer AS (
    SELECT funsol_package AS package, median(peer_rating) AS peer_median_rating, count(peer_rating) AS peers_rated
    FROM read_csv('data/peers.csv', sample_size = -1) WHERE peer_rating IS NOT NULL GROUP BY 1
), rv AS (
    SELECT package,
           count(*)                                         AS sample_reviews,
           round(avg(stars), 2)                             AS sample_avg_stars,
           avg(CASE WHEN stars <= 2 THEN 1 ELSE 0 END)      AS sample_low_share,
           avg(CASE WHEN replied THEN 1 ELSE 0 END)         AS reply_rate,
           median(reply_hours) FILTER (WHERE reply_hours >= 0) AS median_reply_hours,
           avg(CASE WHEN stars <= 2 AND t_ads THEN 1.0 WHEN stars <= 2 THEN 0 END) AS ads_share_of_low
    FROM read_csv('data/reviews_tagged.csv', sample_size = -1) GROUP BY package
)
SELECT a.title, a.account, a.category, a.installs_bucket, a.installs_estimate,
       round(a.rating_avg, 2) AS rating, a.rating_count, a.ratings_per_1k_installs,
       round(h.one_star_share, 4) AS one_star_share,
       round(p.peer_median_rating, 2) AS peer_median_rating,
       round(a.rating_avg - p.peer_median_rating, 2) AS gap_vs_peers,
       a.days_since_update, a.iap_max_usd,
       r.sample_reviews, r.sample_avg_stars, round(r.sample_low_share, 4) AS sample_low_share,
       round(r.reply_rate, 4) AS reply_rate, r.median_reply_hours, round(r.ads_share_of_low, 4) AS ads_share_of_low,
       a.package
FROM read_csv('data/apps.csv', sample_size = -1) a
LEFT JOIN hist h USING (package)
LEFT JOIN peer p USING (package)
LEFT JOIN rv r   USING (package)
ORDER BY a.installs_estimate DESC;

-- name: themes_overall
-- What do unhappy (1-2 star) reviews complain about?
WITH low AS (SELECT * FROM read_csv('data/reviews_tagged.csv', sample_size = -1) WHERE stars <= 2)
SELECT theme, n, round(n / (SELECT count(*) FROM low), 4) AS share_of_low_reviews
FROM (
    SELECT 'Too many ads' AS theme, count(*) FILTER (WHERE t_ads) AS n FROM low UNION ALL
    SELECT 'Does not work / bugs',  count(*) FILTER (WHERE t_not_working) FROM low UNION ALL
    SELECT 'Paywall / price / refund', count(*) FILTER (WHERE t_paywall_price) FROM low UNION ALL
    SELECT 'Positive words, low stars', count(*) FILTER (WHERE star_text_mismatch) FROM low UNION ALL
    SELECT 'Device / TV compatibility', count(*) FILTER (WHERE t_compatibility) FROM low UNION ALL
    SELECT 'Fake / misleading', count(*) FILTER (WHERE t_misleading) FROM low UNION ALL
    SELECT 'Slow / battery', count(*) FILTER (WHERE t_performance) FROM low
)
ORDER BY n DESC;

-- name: themes_by_app
-- Same themes, per app (apps with at least 15 unhappy reviews in the sample).
SELECT title, package,
       count(*)                                        AS low_reviews,
       round(avg(CASE WHEN t_ads THEN 1.0 ELSE 0 END), 4)                       AS ads,
       round(avg(CASE WHEN t_not_working THEN 1.0 ELSE 0 END), 4)               AS not_working,
       round(avg(CASE WHEN t_paywall_price THEN 1.0 ELSE 0 END), 4)             AS paywall_price,
       round(avg(CASE WHEN star_text_mismatch THEN 1.0 ELSE 0 END), 4)          AS positive_words_low_stars,
       round(avg(CASE WHEN t_compatibility THEN 1.0 ELSE 0 END), 4)             AS compatibility,
       round(avg(CASE WHEN t_misleading THEN 1.0 ELSE 0 END), 4)                AS misleading
FROM read_csv('data/reviews_tagged.csv', sample_size = -1)
WHERE stars <= 2
GROUP BY title, package
HAVING count(*) >= 15
ORDER BY low_reviews DESC;

-- name: reply_quality
-- Who answers reviews, how fast, and with what kind of reply?
SELECT title, package,
       count(*)                                                     AS reviews,
       round(avg(CASE WHEN replied THEN 1.0 ELSE 0 END), 4)                                  AS reply_rate,
       round(avg(CASE WHEN replied THEN 1.0 ELSE 0 END) FILTER (WHERE stars <= 2), 3)        AS reply_rate_low,
       median(reply_hours) FILTER (WHERE reply_hours >= 0)         AS median_reply_hours,
       count(*) FILTER (WHERE r_asks_5_stars)                       AS asks_for_5_stars,
       count(*) FILTER (WHERE r_misfire)                            AS misfires_5_star_ask_on_complaint,
       count(*) FILTER (WHERE r_upsell_only)                        AS upsell_only_on_complaint,
       count(*) FILTER (WHERE r_package_leak)                       AS package_name_in_reply,
       count(*) FILTER (WHERE r_emoji_code)                         AS emoji_code_in_reply
FROM read_csv('data/reviews_tagged.csv', sample_size = -1)
GROUP BY title, package
ORDER BY reviews DESC;

-- name: version_health
-- Stars by app version (versions with at least 10 reviews), compared with the app's sample average.
WITH base AS (
    SELECT title, package, app_version, stars, created_utc,
           avg(stars) OVER (PARTITION BY package) AS app_avg
    FROM read_csv('data/reviews_tagged.csv', sample_size = -1) WHERE app_version IS NOT NULL
)
SELECT title, app_version, count(*) AS reviews,
       round(avg(stars), 2) AS avg_stars,
       round(avg(CASE WHEN stars = 1 THEN 1.0 ELSE 0 END), 4) AS one_star_share,
       round(avg(stars) - any_value(app_avg), 2) AS vs_app_avg,
       min(created_utc)::DATE AS first_review, max(created_utc)::DATE AS last_review
FROM base
GROUP BY title, package, app_version
HAVING count(*) >= 10
ORDER BY title, first_review;

-- name: weekly_trend
-- Weekly average stars for apps with a dense review stream.
SELECT title, date_trunc('week', created_utc::TIMESTAMP)::DATE AS week,
       count(*) AS reviews, round(avg(stars), 2) AS avg_stars,
       round(avg(CASE WHEN stars <= 2 THEN 1.0 ELSE 0 END), 4) AS low_share
FROM read_csv('data/reviews_tagged.csv', sample_size = -1)
WHERE package IN (SELECT package FROM read_csv('data/reviews_tagged.csv', sample_size = -1) GROUP BY package HAVING count(*) >= 100)
GROUP BY title, week
ORDER BY title, week;

-- name: review_velocity
-- How quickly new US-storefront reviews arrive (sample size / days covered).
SELECT title, package, count(*) AS sample_reviews,
       min(created_utc)::DATE AS oldest, max(created_utc)::DATE AS newest,
       greatest(1, date_diff('day', min(created_utc::TIMESTAMP), max(created_utc::TIMESTAMP))) AS days_covered,
       round(count(*) / greatest(1, date_diff('day', min(created_utc::TIMESTAMP), max(created_utc::TIMESTAMP))), 2) AS reviews_per_day
FROM read_csv('data/reviews_tagged.csv', sample_size = -1)
GROUP BY title, package
ORDER BY reviews_per_day DESC, title;

-- name: rating_what_if
-- How many new 5-star ratings would lift each rated app by 0.1 (or to its peer median)?
-- Uses the plain histogram average; Google weights recent ratings more, so treat this as an upper bound.
WITH h AS (
    SELECT a.package, a.title, a.h1, a.h2, a.h3, a.h4, a.h5,
           a.h1 + a.h2 + a.h3 + a.h4 + a.h5 AS n,
           (a.h1 + 2*a.h2 + 3*a.h3 + 4*a.h4 + 5*a.h5) / (a.h1 + a.h2 + a.h3 + a.h4 + a.h5) AS hist_avg
    FROM read_csv('data/apps.csv', sample_size = -1) a WHERE a.h1 IS NOT NULL
), p AS (
    SELECT funsol_package AS package, median(peer_rating) AS peer_median
    FROM read_csv('data/peers.csv', sample_size = -1) WHERE peer_rating IS NOT NULL GROUP BY 1
)
SELECT title, n AS ratings, round(hist_avg, 3) AS hist_avg,
       round(h1 / n, 4) AS one_star_share,
       ceil((n * (hist_avg + 0.1) - n * hist_avg) / (5 - (hist_avg + 0.1)))::BIGINT AS five_stars_for_plus_0_1,
       round(p.peer_median, 2) AS peer_median,
       CASE WHEN p.peer_median > hist_avg
            THEN ceil((n * p.peer_median - n * hist_avg) / (5 - p.peer_median))::BIGINT END AS five_stars_to_reach_peers
FROM h LEFT JOIN p USING (package)
ORDER BY n DESC;

-- name: storefront_check
-- The same app read in four storefronts: one global count, four different star mixes.
SELECT storefront, round(rating_avg, 3) AS rating, rating_count,
       h1 + h2 + h3 + h4 + h5 AS histogram_total,
       rating_count - (h1 + h2 + h3 + h4 + h5) AS count_minus_histogram,
       round(h1 / (h1 + h2 + h3 + h4 + h5), 4) AS one_star_share,
       round(h5 / (h1 + h2 + h3 + h4 + h5), 4) AS five_star_share,
       round((h1 + 2*h2 + 3*h3 + 4*h4 + 5*h5) / (h1 + h2 + h3 + h4 + h5), 3) AS histogram_avg
FROM read_csv('data/storefronts.csv', sample_size = -1)
ORDER BY storefront;

-- name: recent_vs_store
-- Early warning: average stars of reviews written in the last 90 days vs the rating the store shows.
-- (People who write reviews are harsher than people who only tap stars, so compare apps with each other,
--  not with zero: the gap is a signal to look closer, not a forecast.)
WITH recent AS (
    SELECT package, count(*) AS reviews_90d, avg(stars) AS avg_90d,
           avg(CASE WHEN stars <= 2 THEN 1.0 ELSE 0 END) AS low_share_90d
    FROM read_csv('data/reviews_tagged.csv', sample_size = -1)
    WHERE created_utc::TIMESTAMP >= TIMESTAMP '2026-12-13' - INTERVAL 90 DAY
    GROUP BY package HAVING count(*) >= 20
)
SELECT a.title, a.package, round(a.rating_avg, 2) AS store_rating, r.reviews_90d,
       round(r.avg_90d, 2) AS recent_avg, round(r.avg_90d - a.rating_avg, 2) AS gap,
       round(r.low_share_90d, 4) AS recent_low_share
FROM recent r JOIN read_csv('data/apps.csv', sample_size = -1) a USING (package)
ORDER BY gap;
