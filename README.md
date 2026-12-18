# PartnerPulse: telling Zomato restaurant partners *why* their rating is moving

> A product + data case study: sentiment and aspect analysis of ~10K real Zomato reviews, turned into a partner-facing feature with a PRD, success metrics, an A/B plan and a working prototype.

**[▶ Try the live demo](https://zomato-restaurant-services-gyizsnecb2xxfbtgpbstkb.streamlit.app/)** · [Read the PRD](docs/PRD.md)

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://zomato-restaurant-services-gyizsnecb2xxfbtgpbstkb.streamlit.app/)

A restaurant partner sees their rating slide from 4.1 to 3.6. The partner app shows the stars and the raw reviews, but a busy owner will not read 100 reviews to work out whether the problem is the **food, the staff, the packaging or the price**. Without a diagnosis they fix the wrong thing or nothing at all, ratings keep sliding, discovery and orders drop, and both the partner and Zomato lose GMV.

**PartnerPulse** reads every review, scores six aspects (Food, Service, Delivery, Ambience, Value, Hygiene) against the city, and gives the partner **one thing to fix first**, a **reply-now queue** of angry reviews, and a soft **early warning** before the rating drops.

![Which complaints cost the most stars](outputs/03_key_drivers.png)

---

## At a glance

| | |
|---|---|
| **User** | Restaurant owner/manager (primary); Zomato account manager (secondary) |
| **Job to be done** | "When my rating drops, tell me what to fix this week, in a way I trust." |
| **Data** | Kaggle *Zomato Restaurants Hyderabad*: 9,919 reviews, 100 restaurants, May 2016 to May 2019 (after cleaning) |
| **Stack** | Python, pandas, VADER (+ custom food lexicon), scikit-learn, matplotlib/seaborn, Streamlit |
| **Outputs** | Executed notebook, reusable pipeline module, 2 trained models, partner scorecard, [live Streamlit prototype](https://zomato-restaurant-services-gyizsnecb2xxfbtgpbstkb.streamlit.app/), PRD |

## Key results

All numbers below are produced by [`notebooks/PartnerPulse_Analysis.ipynb`](notebooks/PartnerPulse_Analysis.ipynb).

| Question | Answer |
|---|---|
| Can review text be trusted as a signal? | Yes. VADER sentiment (with a food-domain lexicon) correlates **0.73** with the star rating |
| How polarised are ratings? | **24.4%** of reviews are 1–2★, so one average hides an angry minority |
| What costs the most stars? | **Food** complaints: in 13.2% of reviews, **2.1★** lower when present, odds of a 1–2★ review **×11.4**. **Service** next (8.2% of reviews, odds ×6.2) |
| What doesn't matter? | **Ambience** complaints (odds ratio 0.6). The product never tells a partner to redecorate |
| Can angry reviews be caught automatically? | TF-IDF + logistic regression: **ROC-AUC 0.968, recall 0.89, precision 0.79** on 1–2★ reviews, vs recall 0.71 for a VADER rule |
| Does every partner get a clear action? | **63 of 100** restaurants get a "fix first" card (Service 26, Food 26, Hygiene 4, Value 4, Delivery 3) |
| Who needs proactive outreach? | **12 of 100** are *Slipping* (above-median rating, falling). Segments: Star 38, At Risk 35, Recovering 15, Slipping 12 |
| Can we see a drop coming? | Early-warning model: ROC-AUC **0.707** on unseen restaurants vs 0.656 naive baseline; **0.764** out-of-time. A v2 prototype, shipped as a soft "watch" signal |

## Product thinking (the docs)

| Doc | What's in it |
|---|---|
| [PRD](docs/PRD.md) | Problem, users, evidence, MVP scope and non-goals, metrics, A/B test, rollout, risks, roadmap |
| [Problem statement](docs/problem_statement.md) | The user problem, why it matters to Zomato, hypotheses, scope |
| [Metrics and experiment plan](docs/metrics_and_experiment.md) | North star, input, guardrail metrics, A/B design, model quality bars |
| [Insights memo](docs/insights.md) | What the data says and the product decision each finding drives |
| [Decision log](docs/decision_log.md) | Every judgement call and correction made while building, and why |

## How it works

```
raw reviews ─► clean ─► sentence-level sentiment ─► aspect sentiment (6 aspects)
            ─► key-driver analysis (star penalty + logistic regression odds)
            ─► Partner Health Score + segment ─► "fix this first" card
            ─► negative-review classifier (reply-now queue)
            ─► rating-drop early warning
```

1. **Clean**: 10,000 → 9,919 reviews (dropped a non-numeric "Like" rating, duplicates, rows missing text or time); reviewer metadata split into numbers.
2. **Sentiment**: VADER, extended with ~40 food words it scored as neutral (*stale, bland, tasty, overpriced…*). Validated against stars before building on it.
3. **Aspects**: each review is split into sentences; a sentence is tagged Food/Service/Delivery/Ambience/Value/Hygiene by keyword and scored. One review can love the food and hate the service.
4. **Key drivers**: average stars when an aspect is criticised vs not (the "star penalty") × how often it happens, plus a logistic regression on all aspects together to get odds ratios.
5. **Scorecard**: health score (50% recent rating, 30% non-negative share, 20% trend); segment (level × direction); *fix first* = aspect whose complaint rate in the **last 30 reviews** is furthest above the city rate, weighted by its star penalty. Shown only with ≥3 complaints, ≥1.2× city rate and ≥0.02★ at stake. Ambience is never recommended.
6. **Model A (reply-now queue)**: TF-IDF + logistic regression, class-balanced, 80/20 stratified split, VADER rule as baseline.
7. **Model B (early warning)**: each restaurant's reviews in time order, blocks of 10; features from block *t* predict a ≥0.5★ drop in block *t+1*. Validated with GroupKFold by restaurant and an out-of-time test.

## The prototype

`app/streamlit_app.py` shows what a partner would see: health score, segment, the fix-first card with the three latest reviews behind it, complaint rates vs city, rating trend, early-warning risk, and the reply-now queue. A second tab scores any review you paste in. **Try it live: [zomato-restaurant-services-gyizsnecb2xxfbtgpbstkb.streamlit.app](https://zomato-restaurant-services-gyizsnecb2xxfbtgpbstkb.streamlit.app/)**

## Run it

```bash
git clone https://github.com/Mann-001/Zomato-Restaurant-Services.git
cd Zomato-Restaurant-Services
pip install -r requirements.txt

jupyter notebook notebooks/PartnerPulse_Analysis.ipynb   # re-run the analysis
streamlit run app/streamlit_app.py                        # open the partner app
```

If loading a model gives a scikit-learn version error, re-run the notebook once: it retrains and re-saves both models in about a minute.

## Repo layout

```
app/         streamlit_app.py: partner-facing prototype
data/        Kaggle CSVs + reviews_scored.csv.gz (pipeline output the app reads)
docs/        PRD, problem statement, metrics, insights, decision log
models/      negative_review_model.joblib, early_warning_model.joblib
notebooks/   PartnerPulse_Analysis.ipynb: the full analysis, executed, with charts
outputs/     charts (PNG), restaurant_scorecard.csv, key_drivers.csv
src/         partnerpulse.py: cleaning, sentiment, aspects, scoring, early-warning features
```

## Running it on the Bangalore dataset

`src/partnerpulse.load_bangalore()` explodes the `reviews_list` column of the Kaggle *Zomato Bangalore Restaurants* `zomato.csv` into one row per review, so the sentiment, aspect, key-driver and scorecard steps run unchanged. That file has no review timestamps, so the early-warning model is trained on the Hyderabad data.

## Limitations (and what v2 would do)

- **Association, not causation.** The star penalties show what co-occurs with bad ratings; the A/B test in the PRD is how impact would be proven.
- **Keyword aspect tagging** misses words outside the list (e.g. "sizzler"). v2: a small fine-tuned aspect classifier.
- **One city, 100 restaurants, reviews up to May 2019**, English only. v2: multi-city, Hinglish support, cuisine/price peer benchmarks.
- **Early warning is weak-to-moderate** (~770 training windows) and much of its signal is regression to the mean. v2: daily rating snapshots, "last 3 days predict decline".

## Data and credits

- Analysis data: [Zomato Restaurants Hyderabad (Kaggle)](https://www.kaggle.com/datasets/batjoker/zomato-restaurants-hyderabad), public dataset used for educational purposes.
- Adapter data: [Zomato Bangalore Restaurants (Kaggle)](https://www.kaggle.com/datasets/himanshupoddar/zomato-bangalore-restaurants).
- Sentiment: [VADER](https://github.com/cjhutto/vaderSentiment).

This is an independent student project. It is not affiliated with or endorsed by Zomato or Eternal Ltd.
