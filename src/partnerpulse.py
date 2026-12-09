"""
PartnerPulse - core pipeline
============================
Turns raw Zomato reviews into restaurant-partner diagnostics:

    raw reviews -> clean -> sentence-level sentiment -> aspect sentiment
                -> key-driver (penalty) analysis -> Partner Health Score
                -> "fix this first" recommendation -> rating-drop early warning

Every function is small and commented so you can explain it line by line.
"""
import re
import ast
import numpy as np
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_vader = SentimentIntensityAnalyzer()

# VADER was built for social media, so it doesn't know food words like "stale",
# "bland" or "tasty" (they score 0). We add a small restaurant-domain lexicon
# (scale -4..+4, same as VADER). This one change noticeably improves agreement
# with star ratings - a good example of adapting an off-the-shelf model to a domain.
FOOD_LEXICON = {
    "tasty": 2.0, "flavourful": 2.0, "flavorful": 2.0, "crispy": 1.2, "juicy": 1.5,
    "succulent": 2.0, "hygienic": 1.5, "affordable": 1.2, "prompt": 1.2, "courteous": 1.8,
    "bland": -1.8, "tasteless": -2.2, "stale": -2.3, "soggy": -1.6, "undercooked": -2.0,
    "uncooked": -2.0, "overcooked": -1.5, "burnt": -1.6, "oily": -1.2, "greasy": -1.2,
    "cold": -1.0, "lukewarm": -1.0, "raw": -1.0, "smelly": -2.0, "smelling": -1.5,
    "unhygienic": -2.6, "overpriced": -2.0, "slow": -1.2, "late": -1.0, "delayed": -1.3,
    "spilled": -1.5, "spilt": -1.5, "missing": -1.2, "salty": -1.0, "watery": -1.2,
    "hair": -1.5, "cockroach": -3.0, "insect": -2.5,
}
_vader.lexicon.update(FOOD_LEXICON)

# ---------------------------------------------------------------------------
# 1. ASPECT LEXICON
# A review rarely talks about one thing. We split each review into sentences
# and tag a sentence with an aspect if it contains one of these keywords.
# This is "lexicon-based aspect extraction" - transparent and explainable,
# which matters more for a partner-facing product than a black-box model.
# ---------------------------------------------------------------------------
ASPECTS = {
    "Food":     ["food", "taste", "tasty", "tasted", "delicious", "biryani", "dish", "dishes",
                 "flavour", "flavor", "spicy", "chicken", "starter", "starters", "dessert",
                 "curry", "fresh", "cooked", "bland", "salty", "menu", "mutton", "paneer",
                 "pizza", "burger", "soup", "rice", "veg", "yummy", "oily"],
    "Service":  ["service", "staff", "waiter", "waiters", "served", "serve", "serving", "manager",
                 "rude", "polite", "attentive", "courteous", "hospitality", "hospitable",
                 "friendly", "behaviour", "behavior", "waited", "waiting", "slow"],
    "Delivery": ["delivery", "delivered", "deliver", "packaging", "packed", "package", "parcel",
                 "rider", "spilled", "spilt", "leaked", "late", "delay", "delayed", "missing",
                 "cold", "swiggy", "takeaway"],
    "Ambience": ["ambience", "ambiance", "atmosphere", "decor", "music", "interior", "interiors",
                 "seating", "vibe", "vibes", "lighting", "view", "crowd", "noisy", "cozy", "cosy"],
    "Value":    ["price", "prices", "priced", "cost", "costly", "expensive", "cheap", "value",
                 "worth", "overpriced", "money", "pricey", "affordable", "portion", "portions",
                 "quantity", "reasonable"],
    "Hygiene":  ["hygiene", "hygienic", "unhygienic", "clean", "cleanliness", "dirty", "hair",
                 "cockroach", "insect", "fly", "flies", "stale", "smell", "smelly", "washroom",
                 "sick", "vomit", "food poisoning"],
}
ASPECT_NAMES = list(ASPECTS)
_ASPECT_RX = {a: re.compile(r"\b(" + "|".join(map(re.escape, kws)) + r")\b", re.I)
              for a, kws in ASPECTS.items()}
_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+|\.{2,}")


# ---------------------------------------------------------------------------
# 2. LOADING + CLEANING
# ---------------------------------------------------------------------------
def load_hyderabad(reviews_csv, meta_csv=None):
    """Load the Kaggle 'Zomato Restaurant Reviews' (Hyderabad) dataset.
    One row = one review, with its own star rating and timestamp."""
    df = pd.read_csv(reviews_csv)
    df = df.rename(columns=str.lower)
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")       # 'Like' -> NaN
    df["time"] = pd.to_datetime(df["time"], errors="coerce")
    # Metadata looks like "3 Reviews , 12 Followers" -> two numeric columns
    meta = df["metadata"].fillna("")
    df["reviewer_reviews"] = meta.str.extract(r"(\d+)\s*Review")[0].astype(float).fillna(0)
    df["reviewer_followers"] = meta.str.extract(r"(\d+)\s*Follower")[0].astype(float).fillna(0)
    before = len(df)
    df = df.drop_duplicates().dropna(subset=["review", "rating", "time"])
    df = df[df["review"].str.strip().str.len() > 2].reset_index(drop=True)
    dropped = before - len(df)
    if meta_csv:
        m = pd.read_csv(meta_csv).rename(columns={"Name": "restaurant", "Cost": "cost",
                                                  "Cuisines": "cuisines"})
        m["cost"] = pd.to_numeric(m["cost"].astype(str).str.replace(",", ""), errors="coerce")
        df = df.merge(m[["restaurant", "cost", "cuisines"]], on="restaurant", how="left")
    df.attrs["dropped_rows"] = dropped
    return df[[c for c in ["restaurant", "reviewer", "review", "rating", "time",
                           "reviewer_reviews", "reviewer_followers", "pictures",
                           "cost", "cuisines"] if c in df.columns]]


def load_bangalore(zomato_csv, nrows=None):
    """Adapter for the Kaggle 'Zomato Bangalore Restaurants' zomato.csv
    (the file in Mann's original notebook). Its `reviews_list` column is a
    string like "[('Rated 4.0', 'RATED\\n  Great food...'), ...]".
    We explode it into one row per review so the SAME pipeline runs on it.
    Note: this file has no review timestamps, so the early-warning model
    cannot be trained on it - that is why the Hyderabad file is used for that part."""
    raw = pd.read_csv(zomato_csv, usecols=["name", "reviews_list"], nrows=nrows)
    raw = raw.drop_duplicates()
    rows = []
    for name, rl in zip(raw["name"], raw["reviews_list"]):
        try:
            items = ast.literal_eval(rl)
        except (ValueError, SyntaxError):
            continue
        for rated, text in items:
            m = re.search(r"([\d.]+)", str(rated))
            txt = re.sub(r"^RATED\s*", "", str(text)).strip()
            if m and txt:
                rows.append((name, txt, float(m.group(1))))
    out = pd.DataFrame(rows, columns=["restaurant", "review", "rating"]).drop_duplicates()
    return out.reset_index(drop=True)


# ---------------------------------------------------------------------------
# 3. SENTIMENT + ASPECTS
# ---------------------------------------------------------------------------
def split_sentences(text):
    return [s.strip() for s in _SENT_SPLIT.split(str(text)) if len(s.strip()) > 2]


def analyse_review(text):
    """Return overall VADER compound + per-aspect sentiment for one review.
    Aspect sentiment = mean VADER compound of the sentences that mention it.
    NaN means 'this review does not talk about that aspect'."""
    sents = split_sentences(text)
    out = {"sentiment": _vader.polarity_scores(str(text))["compound"]}
    scores = {a: [] for a in ASPECT_NAMES}
    for s in sents:
        c = None
        for a, rx in _ASPECT_RX.items():
            if rx.search(s):
                if c is None:
                    c = _vader.polarity_scores(s)["compound"]
                scores[a].append(c)
    for a in ASPECT_NAMES:
        out[f"asp_{a}"] = float(np.mean(scores[a])) if scores[a] else np.nan
    return out


def add_sentiment(df):
    feats = pd.DataFrame([analyse_review(t) for t in df["review"]], index=df.index)
    df = pd.concat([df, feats], axis=1)
    # Simple labels used throughout
    df["is_negative"] = (df["rating"] <= 2).astype(int)        # what partners fear
    df["sent_label"] = pd.cut(df["sentiment"], [-1.01, -0.05, 0.05, 1.01],
                              labels=["negative", "neutral", "positive"])
    for a in ASPECT_NAMES:
        df[f"neg_{a}"] = (df[f"asp_{a}"] <= -0.05).astype(int)  # aspect complained about
    return df


# ---------------------------------------------------------------------------
# 4. KEY-DRIVER (PENALTY) ANALYSIS
# "When customers complain about X, how many stars does the restaurant lose?"
# For each aspect: avg rating of reviews that complain about it vs reviews
# that don't. Multiply by how often it happens -> total impact.
# ---------------------------------------------------------------------------
def penalty_analysis(df):
    rows = []
    for a in ASPECT_NAMES:
        mentioned = df[f"asp_{a}"].notna()
        neg = df[f"neg_{a}"] == 1
        rows.append({
            "aspect": a,
            "mention_rate": mentioned.mean(),
            "complaint_rate": neg.mean(),
            "avg_rating_when_complained": df.loc[neg, "rating"].mean(),
            "avg_rating_otherwise": df.loc[~neg, "rating"].mean(),
        })
    p = pd.DataFrame(rows)
    p["star_penalty"] = p["avg_rating_otherwise"] - p["avg_rating_when_complained"]
    # impact = how much the platform-wide avg rating would rise if this complaint vanished
    p["impact_on_avg_rating"] = p["star_penalty"] * p["complaint_rate"]
    return p.sort_values("impact_on_avg_rating", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 5. PARTNER HEALTH SCORE + "FIX THIS FIRST"
# ---------------------------------------------------------------------------
def restaurant_scorecard(df, penalty, recent_n=30, skip_aspects=()):
    """One row per restaurant: health score, trend, weakest aspect vs city.
    skip_aspects: aspects never recommended as "fix first" (e.g. ones whose
    complaints don't actually lower ratings - Ambience in our data)."""
    df = df.sort_values("time")
    city_cr = {a: df[f"neg_{a}"].mean() for a in ASPECT_NAMES}       # city complaint-rate benchmark
    weight = penalty.set_index("aspect")["star_penalty"].to_dict()   # importance
    recs = []
    for name, g in df.groupby("restaurant"):
        recent, older = g.tail(recent_n), g.head(len(g) - recent_n)
        r = {"restaurant": name, "reviews": len(g),
             "avg_rating": g["rating"].mean(),
             "recent_rating": recent["rating"].mean(),
             "older_rating": older["rating"].mean() if len(older) else np.nan,
             "negative_share": g["is_negative"].mean()}
        r["trend"] = r["recent_rating"] - r["older_rating"]
        gaps = {}
        for a in ASPECT_NAMES:
            r[f"score_{a}"] = g[f"asp_{a}"].mean()                 # avg aspect sentiment
            r[f"complaints_{a}"] = g[f"neg_{a}"].mean()             # share of ALL reviews complaining
            r[f"recent_complaints_{a}"] = recent[f"neg_{a}"].mean()  # share of the LAST 30 complaining
            # Recommendation uses RECENT reviews (what's going wrong now), compared with the city,
            # weighted by how many stars that aspect costs
            if a not in skip_aspects:
                gaps[a] = (r[f"recent_complaints_{a}"] - city_cr[a]) * weight[a]
        best = max(gaps, key=gaps.get)
        # only recommend when the gap is meaningful: >= 0.02 stars, >= 1.2x the city rate,
        # and at least 3 actual complaints (so one angry review can't trigger advice)
        n_complaints = recent[f"neg_{best}"].sum()
        meaningful = (gaps[best] >= 0.02 and r[f"recent_complaints_{best}"] >= 1.2 * city_cr[best]
                      and n_complaints >= 3)
        r["fix_first"] = best if meaningful else "None (at/above city on all)"
        r["fix_first_gap_stars"] = max(gaps[best], 0)            # est. stars recoverable
        r["fix_first_your_rate"] = r[f"recent_complaints_{best}"]
        r["fix_first_city_rate"] = city_cr[best]
        recs.append(r)
    sc = pd.DataFrame(recs)
    # Health score 0-100: 50% recent rating, 30% (1 - negative share), 20% trend
    rr = (sc["recent_rating"] - 1) / 4
    ns = 1 - sc["negative_share"]
    tr = ((sc["trend"].clip(-1.5, 1.5) + 1.5) / 3).fillna(0.5)
    sc["health_score"] = (100 * (0.5 * rr + 0.3 * ns + 0.2 * tr)).round(1)
    # Segment on two axes PMs love: level (is it good?) x direction (is it moving?)
    # (a +/-0.2 star dead-band so tiny wobbles don't flip a restaurant's segment)
    hi = sc["avg_rating"] >= sc["avg_rating"].median()
    sc["segment"] = np.select([hi & (sc["trend"] > -0.2), hi & (sc["trend"] <= -0.2),
                               ~hi & (sc["trend"] >= 0.2), ~hi & (sc["trend"] < 0.2)],
                              ["Star", "Slipping", "Recovering", "At Risk"], default="Unknown")
    return sc.sort_values("health_score", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 6. EARLY-WARNING FEATURES (rating-drop prediction)
# Order each restaurant's reviews by time, cut into windows of `win` reviews.
# Features from window t -> label: does window t+1 average drop by >= `drop`?
# ---------------------------------------------------------------------------
def make_windows(df, win=10, drop=0.5):
    rows = []
    for name, g in df.sort_values("time").groupby("restaurant"):
        g = g.reset_index(drop=True)
        n = len(g) // win
        for i in range(1, n - 1):              # need a previous AND a next window
            prev = g.iloc[(i - 1) * win: i * win]
            cur = g.iloc[i * win:(i + 1) * win]
            nxt = g.iloc[(i + 1) * win:(i + 2) * win]
            f = {"restaurant": name, "window": i, "window_end": cur["time"].max(),
                 "avg_rating": cur["rating"].mean(),
                 "rating_change": cur["rating"].mean() - prev["rating"].mean(),
                 "neg_share": cur["is_negative"].mean(),
                 "avg_sentiment": cur["sentiment"].mean(),
                 "sentiment_change": cur["sentiment"].mean() - prev["sentiment"].mean(),
                 "rating_std": cur["rating"].std(),
                 "days_span": (cur["time"].max() - cur["time"].min()).days,
                 "avg_reviewer_reviews": np.log1p(cur["reviewer_reviews"]).mean()}
            for a in ASPECT_NAMES:
                f[f"complaints_{a}"] = cur[f"neg_{a}"].mean()
            f["target_drop"] = int(nxt["rating"].mean() <= cur["rating"].mean() - drop)
            f["next_avg_rating"] = nxt["rating"].mean()
            rows.append(f)
    return pd.DataFrame(rows)


EW_FEATURES = (["avg_rating", "rating_change", "neg_share", "avg_sentiment", "sentiment_change",
                "rating_std", "days_span", "avg_reviewer_reviews"]
               + [f"complaints_{a}" for a in ASPECT_NAMES])


def latest_window_features(g, win=10):
    """Features for a restaurant's NEWEST `win` reviews (no label yet) -
    this is what the early-warning model scores in production."""
    g = g.sort_values("time")
    if len(g) < 2 * win:
        return None
    prev, cur = g.iloc[-2 * win:-win], g.iloc[-win:]
    f = {"avg_rating": cur["rating"].mean(),
         "rating_change": cur["rating"].mean() - prev["rating"].mean(),
         "neg_share": cur["is_negative"].mean(),
         "avg_sentiment": cur["sentiment"].mean(),
         "sentiment_change": cur["sentiment"].mean() - prev["sentiment"].mean(),
         "rating_std": cur["rating"].std(),
         "days_span": (cur["time"].max() - cur["time"].min()).days,
         "avg_reviewer_reviews": np.log1p(cur["reviewer_reviews"]).mean()}
    for a in ASPECT_NAMES:
        f[f"complaints_{a}"] = cur[f"neg_{a}"].mean()
    return pd.DataFrame([f])[EW_FEATURES]
