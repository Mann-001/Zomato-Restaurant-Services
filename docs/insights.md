# Insights memo: what the reviews say, and what to build

**Data:** 9,919 Zomato reviews, 100 Hyderabad restaurants, May 2016 to May 2019. Every number here comes from the [notebook](../notebooks/PartnerPulse_Analysis.ipynb). These are associations from one city's public data, not causal effects.

## 1. Food and Service complaints drive most of the lost stars

| Aspect | Mentioned in | Complained about in | Avg ★ when complained | Avg ★ otherwise | Star penalty | Odds of 1–2★ |
|---|---|---|---|---|---|---|
| Food | 74.8% | 13.2% | 1.77 | 3.87 | 2.10 | ×11.4 |
| Service | 44.5% | 8.2% | 1.90 | 3.75 | 1.85 | ×6.2 |
| Value | 22.4% | 4.1% | 1.94 | 3.67 | 1.73 | ×4.4 |
| Delivery | 13.5% | 4.8% | 2.22 | 3.67 | 1.45 | ×2.8 |
| Hygiene | 4.2% | 2.5% | 1.76 | 3.64 | 1.89 | ×4.9 |
| Ambience | 30.7% | 1.8% | 2.74 | 3.61 | 0.87 | ×0.6 |

**Decision:** Food and Service are the default lenses of the fix-first card. Weight every recommendation by its star penalty so frequent-but-cheap complaints don't crowd out expensive ones.

## 2. Ambience complaints barely matter

Once other complaints are controlled for, an ambience complaint does not raise the odds of a bad review (odds ratio 0.6). People grumble about the music and still give 4★.

**Decision:** never recommend Ambience as a fix. Telling a partner to spend on décor that won't move their rating would cost trust.

## 3. Hygiene is rare but severe

Hygiene complaints appear in only 2.5% of reviews but cost about 1.9★ each.

**Decision:** a low-volume, high-severity alert. Even a few hygiene complaints deserve attention.

## 4. Ratings are polarised, and new reviewers are harshest

24.4% of reviews are 1–2★. Reviewers with 5 or fewer reviews average 3.52★ vs 3.75★ for power reviewers (50+), and they write 54% of all reviews.

**Decision:** a reply-now queue. A fast, well-written reply to a first-time customer is the cheapest lever a partner has. The text classifier catches 89% of 1–2★ reviews (vs 71% for a rule-based baseline), so the queue rarely misses an angry customer.

## 5. Most partners have one clear weak spot right now

Using each restaurant's last 30 reviews vs the city rate, 63 of 100 get a fix-first card: Service 26, Food 26, Hygiene 4, Value 4, Delivery 3. Example: one restaurant had 53% of its last 30 reviews complaining about food vs 13% across Hyderabad, worth about 0.84★ if it reached the city average.

**Decision:** the core feature applies to most of the partner base. Show one action, with the three reviews behind it.

## 6. A "Slipping" segment is the best outreach target

Segmenting by level (above/below median rating) and direction (trend over recent reviews): Star 38, At Risk 35, Recovering 15, Slipping 12. Slipping partners still look healthy on their all-time average, so they are easy to miss.

**Decision:** give account managers a Slipping list and the early-warning signal first, before partners see it.

## 7. Price matters, but experience matters more

Restaurant cost correlates 0.42 with average rating (r² ≈ 0.18), so price explains under a fifth of the variation.

**Decision:** don't build pricing advice into v1; focus on experience aspects partners can change this week.

## Insight → product → metric

| Insight | Product decision | Metric to move |
|---|---|---|
| Food & Service drive most lost stars | Aspect scores vs city benchmark | Weekly open rate |
| Partners need one action, not a dashboard | Fix-first card with 3 example reviews | 30-day rating change |
| Ambience complaints barely matter | Never recommend Ambience | "Recommendation was wrong" rate |
| New reviewers are harshest | Reply-now queue | 1–2★ replied within 24 h |
| Slipping partners are easy to miss | Early warning to account managers | Drops caught before they happen |
