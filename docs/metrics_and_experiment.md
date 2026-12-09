# Metrics, success criteria and experiment plan

Targets below are **hypotheses to be sized before launch**, not results. The model numbers in the last section are measured in the [notebook](../notebooks/PartnerPulse_Analysis.ipynb).

## Metric tree

```
North star: avg rating change of partners 30 days after first viewing a fix-first card
 ├─ Adoption:    % of eligible partners opening PartnerPulse weekly
 ├─ Engagement:  % of fix-first cards expanded to read the example reviews
 ├─ Action:      share of 1–2★ reviews replied to within 24 h
 └─ Business:    orders per partner (treatment vs control)
Guardrails: rating-related support tickets · "recommendation was wrong" feedback
```

## Success criteria

| Type | Metric | Target (hypothesis) | Why this one |
|---|---|---|---|
| North star | 30-day rating change, treatment vs control | +0.1★ or better | Directly measures whether the diagnosis helps partners recover |
| Adoption | Weekly open rate among eligible partners | 40% by week 8 | A diagnosis nobody opens can't move ratings |
| Engagement | Fix-first cards expanded | 60% | Shows partners want to see the evidence, a proxy for trust |
| Action | 1–2★ reviews replied to within 24 h | +20 points | Fast replies to first-time reviewers (the harshest group) are cheap and visible |
| Business | Orders per partner | +2% | Links partner health to Zomato GMV |
| Guardrail | Partner support tickets about ratings | No increase | The feature must not create confusion or disputes |
| Guardrail | "Recommendation was wrong" feedback | < 10% of cards | Wrong advice erodes trust fastest |

## A/B test design

1. **Unit:** restaurant partner (not user or session, because the outcome is the partner's rating).
2. **Randomisation:** 50/50, stratified by city and segment so Slipping and At Risk partners are balanced across arms.
3. **Treatment:** PartnerPulse in the partner app's insights area. **Control:** today's experience.
4. **Duration:** 6 weeks, to give ratings time to respond to operational changes.
5. **Sizing:** partner-level ratings are noisy, so compute sample size from observed rating variance before launch. Expect thousands of partners per arm, which needs a multi-city launch.
6. **Readout:** difference in 30-day rating change; compare weeks 1–2 with weeks 5–6 to check for novelty effects; segment cuts (Slipping vs others).
7. **Risks to validity:** spillover through shared account managers (randomise by account-manager book if needed); seasonality (both arms run in the same weeks).

## Rollout

1. Hyderabad pilot with account managers only (qualitative feedback, tune thresholds).
2. Partner-facing A/B in 3 cities.
3. All cities; early warning switched on last.

## Model quality bars (measured)

| Model | Metric | Result | Bar for launch |
|---|---|---|---|
| Sentiment (VADER + food lexicon) | Correlation with stars | 0.73 | ≥ 0.6, so text agrees with stars |
| Negative-review classifier | ROC-AUC / recall / precision on 1–2★ (held-out 20%) | 0.968 / 0.89 / 0.79 | Recall ≥ 0.85 ("never miss an angry customer") at precision ≥ 0.75 |
| Early warning | ROC-AUC on unseen restaurants (GroupKFold) | 0.707 (LR), 0.721 (RF) vs 0.656 naive | Beats naive baseline; ship only as a soft "watch" signal |
| Early warning | Out-of-time ROC-AUC (latest window) | 0.764 (n=100) | Holds up on future data |
| Early warning | PR-AUC | 0.464 vs 0.254 base rate | Better than random at the positive class |
