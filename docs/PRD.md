# PartnerPulse — PRD

Author: Mann · Nov 2026 · Status: Concept + working prototype

## TL;DR

PartnerPulse is a module in the Zomato Restaurant Partner app that reads every review, scores six aspects (Food, Service, Delivery, Ambience, Value, Hygiene) against the city, and tells the partner the **one thing to fix first** — plus a soft **early warning** before the rating drops. On 9,919 real Hyderabad reviews, 63 of 100 restaurants get a clear fix-first card, and a text model catches 89% of 1–2★ reviews for a reply queue.

## Problem

Partners see *that* their rating moved, not *why*. The partner app already shows ratings, reviews and business trends, but an owner will not read 100 reviews to work out whether the food, the staff, the packaging or the price is the problem. Without a diagnosis the rating keeps sliding, discovery and orders drop, and both the partner and Zomato lose GMV.

- **Who hurts:** small and mid-size restaurant partners without an analytics team; Zomato account managers who cover hundreds of partners each.
- **Why now:** Zomato already invests in partner data tools (e.g. its public Food Trends platform), and ratings are the main lever on discovery. A review-level diagnosis is the missing step between "your rating is 3.4" and "do this".
- **Problem statement:** *Restaurant partners whose ratings are falling cannot tell which part of their experience is causing it, so they either do nothing or fix the wrong thing.*

## Users and evidence

**Primary user — the restaurant owner/manager.** Job to be done: *"When my rating drops, tell me what to fix this week, in a way I trust."* **Secondary user — the Zomato account manager.** Job: *"Show me which of my partners are slipping before they churn or complain."*

Evidence from the analysis (Kaggle Zomato Hyderabad reviews: 9,919 reviews, 100 restaurants, May 2016–May 2019):

| Finding | Number | What it means for the product |
| --- | --- | --- |
| Review text tracks the stars | Sentiment vs rating correlation 0.73 | Text is a trustworthy signal to build on |
| Ratings are polarised | 24.4% of reviews are 1–2★ | One average hides the angry minority; partners need a breakdown |
| Food complaints cost the most stars | In 13.2% of reviews; 2.1★ lower when present; odds of a 1–2★ review ×11.4 | Food is the default lens, but not the only one |
| Service is second | In 8.2% of reviews; odds ×6.2 | Staff training is a cheap, high-impact fix |
| Ambience barely matters | Odds ratio 0.6 | Never tell a partner to redecorate |
| New reviewers are harshest | Avg 3.52★ vs 3.75★ for power reviewers; 54% of reviews | Fast replies to first-time reviewers matter |
| Most partners have a clear weak spot | 63 of 100 get a fix-first card (Service 26, Food 26) | The core feature applies to most of the base |
| 12 of 100 are "Slipping" | High rating, −0.47★ average recent trend | Best target for proactive account-manager outreach |

Caveat: these are associations from one city's public data, not causal effects. The experiment below is how we would prove impact.

## Solution and MVP scope

The MVP is four surfaces inside the existing partner app's insights tab, all fed by one weekly batch pipeline.

| Feature | What the partner sees | Model / logic | MVP? |
| --- | --- | --- | --- |
| Health score | 0–100 score + segment (Star, Slipping, Recovering, At Risk) | 50% recent rating, 30% non-negative share, 20% trend | Yes |
| Fix this first | "53% of your last 30 reviews complain about food vs 13% in Hyderabad — worth ~0.8★" + 3 example reviews | Recent complaint rate vs city, weighted by star penalty; shown only with ≥3 complaints and ≥1.2× city rate | Yes |
| Aspect breakdown | Complaint rate per aspect, you vs city | Sentence-level VADER + food-domain lexicon | Yes |
| Reply-now queue | Fresh reviews likely to be 1–2★, newest first | TF-IDF + logistic regression (ROC-AUC 0.97, recall 0.89) | Yes |
| Early warning | Low / Watch / High risk of a ≥0.5★ drop in the next 10 reviews | Windowed logistic regression (ROC-AUC ~0.71) | Behind a flag, account managers first |

**Non-goals for v1:** auto-replies to reviews; menu or pricing recommendations; dine-in vs delivery split; languages other than English; changing how Zomato computes public ratings.

**Design principles:** one action, not a dashboard; always show the reviews behind a claim so partners trust it; never recommend aspects that don't move ratings (Ambience); thresholds so one angry review can't trigger advice.

A working prototype (Streamlit) is in this repo: `streamlit run app/streamlit_app.py`. Supporting docs: [problem statement](problem_statement.md), [metrics and experiment plan](metrics_and_experiment.md), [insights memo](insights.md), [decision log](decision_log.md).

## Metrics and experiment

**North-star metric:** average rating change of partners 30 days after they first view a fix-first card.

| Type | Metric | Target (hypothesis) |
| --- | --- | --- |
| Adoption | % of eligible partners who open PartnerPulse weekly | 40% by week 8 |
| Engagement | % of fix-first cards expanded to read example reviews | 60% |
| Outcome | 30-day rating change, treatment vs control | +0.1★ or better |
| Outcome | Share of 1–2★ reviews replied to within 24 h | +20 points |
| Business | Orders per partner, treatment vs control | +2% |
| Guardrail | Partner support tickets about ratings | No increase |
| Guardrail | Partner-reported "recommendation was wrong" | < 10% of cards |

**Experiment design**

1. Unit: restaurant partner, randomised 50/50 within each city and segment (stratified, so Slipping partners are balanced).
2. Treatment sees PartnerPulse; control sees today's insights tab.
3. Run 6 weeks. Partner-level outcomes are noisy, so size the test on rating variance before launch; expect thousands of partners per arm, which only a multi-city launch provides.
4. Primary readout: difference in 30-day rating change; check novelty effects by comparing weeks 1–2 with weeks 5–6.

**Rollout:** Hyderabad pilot with account managers → partner-facing A/B in 3 cities → all cities, early warning switched on last.

## Risks and roadmap

| Risk | Mitigation |
| --- | --- |
| Wrong advice erodes partner trust | Show the 3 reviews behind each card; thresholds (≥3 complaints, ≥1.2× city); "Was this useful?" feedback |
| Correlation mistaken for cause | Frame cards as "customers mention", validate with the A/B test |
| Keyword aspect tagging misses words | v2: fine-tuned aspect classifier; monitor untagged negative reviews |
| Hinglish and regional-language reviews | Start English-only; add multilingual model in v2 |
| Early-warning false alarms | Ship as a soft "Watch" signal to account managers first; retrain on daily data |
| Partners gaming reviews | Out of scope here; rely on Zomato's existing review-integrity systems |

**Open questions**

- Should the card compare to the city, or to similar restaurants (same cuisine and price band)?
- Weekly batch or near-real-time for the reply queue?
- Does showing a health score that differs from the public rating confuse partners?

**Roadmap**

- v1 (MVP): health score, fix-first, aspect breakdown, reply queue.
- v2: early warning trained on daily rating snapshots (use the last 3 days to predict decline), cuisine/price peer benchmarks, Hinglish support.
- v3: link fixes to outcomes ("partners who fixed Service gained X★"), dine-in vs delivery split.

Data: Kaggle "Zomato Restaurants Hyderabad" — https://www.kaggle.com/datasets/batjoker/zomato-restaurants-hyderabad (copy used from https://github.com/juicebocks27/Zomato_Restaurant_EDA_And_Sentiment_Analysis). Context: [Zomato Restaurant Partner app](https://apps.apple.com/in/app/id1515073489), [Zomato Food Trends launch](https://indiantelevision.com/mam/zomato-introduces-zomato-food-trends/).
