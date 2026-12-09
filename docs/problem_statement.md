# Problem statement

## One line

**Restaurant partners whose ratings are falling cannot tell which part of their experience is causing it, so they either do nothing or fix the wrong thing.**

## Who has the problem

| User | Situation | What they need |
|---|---|---|
| Small and mid-size restaurant owner/manager | No analytics team; sees a rating and a stream of reviews in the partner app | One clear, trustworthy action for this week |
| Zomato account manager | Covers hundreds of partners | To know which partners are slipping *before* they churn or escalate |

## Why it matters

- **For the partner:** ratings drive discovery on the consumer app. A falling rating means fewer impressions, fewer orders, lower revenue.
- **For Zomato:** partner ratings feed customer trust, conversion and GMV. Partners who can't recover leave or lose volume, and account managers spend time on reactive firefighting.
- **The gap:** partner tools today answer *what* happened (rating, reviews, trends). Nobody turns a pile of reviews into *why* and *what to do*.

## What we observed in the data

From 9,919 public Zomato Hyderabad reviews across 100 restaurants (see the [notebook](../notebooks/PartnerPulse_Analysis.ipynb)):

- Ratings are polarised: 24.4% of reviews are 1–2★, so an average hides the angry minority.
- Review text tracks the stars (correlation 0.73), so text is a usable signal.
- Complaints are not equal: food and service complaints cost about 2 stars each when present; ambience complaints barely move the rating.
- 63 of 100 restaurants have a recent weak spot clearly above the city rate, so a "fix first" diagnosis applies to most partners.

## Hypotheses

1. **H1:** If partners see the single aspect most hurting their rating, with the reviews behind it, they will act on it more often than when shown raw reviews.
2. **H2:** Partners who act on a fix-first card see a better 30-day rating change than comparable partners who don't.
3. **H3:** A reply-now queue of likely 1–2★ reviews raises the share of negative reviews answered within 24 hours.
4. **H4:** Account managers reach Slipping partners earlier with an early-warning signal than without one.

H1 to H3 are tested by the A/B plan in [metrics_and_experiment.md](metrics_and_experiment.md). H4 is piloted with account managers first.

## In scope / out of scope (v1)

**In:** aspect diagnosis, fix-first card, health score and segment, reply-now queue, early warning behind a flag (account managers first).

**Out:** auto-replies, menu or pricing recommendations, dine-in vs delivery split, non-English reviews, any change to how Zomato computes public ratings.
