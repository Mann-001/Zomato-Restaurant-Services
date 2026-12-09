"""
PartnerPulse - partner-facing prototype (Streamlit)
Run from the project root:   streamlit run app/streamlit_app.py
What a restaurant owner would see inside the Zomato Restaurant Partner app.
"""
import os, sys
import joblib
import numpy as np
import pandas as pd
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from partnerpulse import ASPECT_NAMES, analyse_review, latest_window_features

st.set_page_config(page_title="PartnerPulse", page_icon="📈", layout="wide")


@st.cache_data
def load():
    df = pd.read_csv(os.path.join(ROOT, "data", "reviews_scored.csv.gz"), parse_dates=["time"])
    sc = pd.read_csv(os.path.join(ROOT, "outputs", "restaurant_scorecard.csv"))
    return df, sc


@st.cache_resource
def models():
    return (joblib.load(os.path.join(ROOT, "models", "negative_review_model.joblib")),
            joblib.load(os.path.join(ROOT, "models", "early_warning_model.joblib")))


df, sc = load()
neg_model, ew_model = models()
city_cr = {a: df[f"neg_{a}"].mean() for a in ASPECT_NAMES}

st.title("📈 PartnerPulse")
st.caption("Why is my rating moving, and what should I fix first? Prototype built on public Zomato Hyderabad reviews.")

tab1, tab2 = st.tabs(["My restaurant", "Try a review"])

with tab1:
    name = st.selectbox("Restaurant", sc.sort_values("restaurant")["restaurant"])
    r = sc[sc.restaurant == name].iloc[0]
    g = df[df.restaurant == name].sort_values("time")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Health score", f"{r.health_score:.0f}/100")
    c2.metric("Recent rating (last 30)", f"{r.recent_rating:.2f}★", f"{r.trend:+.2f} vs earlier")
    c3.metric("Segment", r.segment)
    c4.metric("1–2★ share", f"{r.negative_share:.0%}")

    # --- Fix this first card ---
    if r.fix_first.startswith("None"):
        st.success("✅ In your last 30 reviews you're at or near the Hyderabad average on every aspect that moves ratings. Keep it up.")
    else:
        a = r.fix_first
        st.error(f"### 🔧 Fix this first: **{a}**\n"
                 f"{r.fix_first_your_rate:.0%} of your last 30 reviews complain about {a.lower()}, vs "
                 f"{r.fix_first_city_rate:.0%} across Hyderabad. Getting to the city average is worth about "
                 f"**{r.fix_first_gap_stars:.2f}★**.")
        ex = g.tail(30)[g.tail(30)[f"neg_{a}"] == 1].sort_values("time", ascending=False).head(3)
        with st.expander(f"What customers said about {a.lower()} (latest 3)"):
            for _, row in ex.iterrows():
                st.markdown(f"> {row.review[:350]}{'…' if len(row.review) > 350 else ''}  \n— {row.rating:.0f}★, {row.time:%d %b %Y}")

    # --- Aspect complaint rates vs city ---
    st.subheader("Where customers complain, vs the city")
    comp = pd.DataFrame({"You": [r[f"complaints_{a}"] for a in ASPECT_NAMES],
                         "Hyderabad avg": [city_cr[a] for a in ASPECT_NAMES]}, index=ASPECT_NAMES)
    st.bar_chart(comp * 100, y_label="% of reviews complaining", stack=False)

    # --- Trend + early warning ---
    left, right = st.columns([2, 1])
    with left:
        st.subheader("Rating trend (rolling 10 reviews)")
        st.line_chart(g.set_index("time")["rating"].rolling(10).mean().dropna(), y_label="stars")
    with right:
        st.subheader("Early warning")
        feats = latest_window_features(g)
        if feats is not None:
            p = ew_model.predict_proba(feats)[:, 1][0]          # scores the newest 10 reviews
            level = "🔴 High" if p >= 0.6 else ("🟠 Watch" if p >= 0.4 else "🟢 Low")
            st.metric("Risk of a ≥0.5★ drop in the next 10 reviews", f"{p:.0%}", level, delta_color="off")
            st.caption("Prototype model (ROC-AUC ≈0.71 on unseen restaurants). Shown as a soft 'watch' signal, not a verdict.")

    # --- Reply-now queue ---
    st.subheader("Reply-now queue: recent reviews flagged as negative")
    recent = g.tail(30).copy()
    recent["risk"] = neg_model.predict_proba(recent["review"])[:, 1]
    q = recent[recent.risk > 0.5].sort_values("time", ascending=False)
    if q.empty:
        st.write("No negative reviews in your last 30. 🎉")
    else:
        st.dataframe(q[["time", "rating", "risk", "review"]].rename(columns={"risk": "negative prob."}),
                     hide_index=True, width='stretch')

with tab2:
    st.write("Paste any review to see how PartnerPulse reads it.")
    text = st.text_area("Review", "Biryani was tasty but the waiter was rude and we waited 40 minutes. Way overpriced for the portion.")
    if text.strip():
        p = neg_model.predict_proba([text])[:, 1][0]
        res = analyse_review(text)
        st.metric("Probability this is a 1–2★ review", f"{p:.0%}")
        asp = {a: res[f"asp_{a}"] for a in ASPECT_NAMES if not np.isnan(res[f"asp_{a}"])}
        if asp:
            st.write("Aspect sentiment (−1 very negative … +1 very positive):")
            st.dataframe(pd.DataFrame({"sentiment": asp}).round(2))
        else:
            st.write("No aspect keywords found in this text.")
