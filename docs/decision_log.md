# Decision log

The judgement calls made while building PartnerPulse, including the ones that were wrong at first and got corrected. Each correction came from checking the output against the data.

| # | Decision | Options considered | Why |
|---|---|---|---|
| 1 | Use the Hyderabad review dataset for the main analysis | Bangalore `zomato.csv` (51.7K rows) vs Hyderabad (10K reviews) | Hyderabad has a timestamp on every review, which the rating-drop model needs. Bangalore is kept as an adapter (`load_bangalore()`) for every other step |
| 2 | Rule-based sentiment (VADER) for aspect scoring | VADER vs a trained model | No labelled aspect data; VADER is transparent, so a partner can see why a sentence was scored negative |
| 3 | Add a ~40-word food lexicon to VADER | Use VADER as-is | VADER scored *stale, bland, tasty, overpriced* as 0. The lexicon raised its recall on 1–2★ reviews from ~0.63 to ~0.71 |
| 4 | Validate sentiment against stars before building on it | Trust the model | Correlation 0.73 showed text is a strong but imperfect signal |
| 5 | Score aspects at sentence level | Whole-review level | One review can praise the food and slam the service |
| 6 | Use both a star penalty and a logistic regression for key drivers | Penalty only | Angry reviewers complain about everything; the regression controls for the other aspects |
| 7 | **Correction:** never recommend Ambience | Recommend any aspect | The first version recommended Ambience, but its odds ratio is 0.6 (complaints don't lower ratings) |
| 8 | **Correction:** base fix-first on the last 30 reviews | All-time reviews | With all-time data, half the Slipping restaurants got no advice; recent reviews show what is going wrong *now* |
| 9 | **Correction:** require ≥3 complaints, ≥1.2× city rate, ≥0.02★ at stake | Any gap above city | One complaint out of 30 was triggering advice (e.g. a Hygiene card from a single review) |
| 10 | **Correction:** new reviewers are the harshest | Initial assumption was the opposite | EDA showed new reviewers average 3.52★ vs 3.75★ for power reviewers; text fixed to match |
| 11 | **Correction:** cost–rating link is "moderate" | Initially described as weak | r = 0.42 is moderate (r² ≈ 0.18) |
| 12 | TF-IDF + logistic regression for the reply queue | Deep model, VADER rule | Fast, cheap, explainable (shows which words triggered a flag); recall 0.89 vs 0.71 for the rule |
| 13 | Optimise the reply queue for recall | Optimise for precision | The job is "never miss an angry customer"; a false alarm costs a partner a few seconds |
| 14 | Validate early warning with GroupKFold by restaurant + out-of-time test | Random split | A random split lets the model memorise each restaurant; grouped and time-based tests mimic real use |
| 15 | Ship early warning as a soft "watch" signal, to account managers first | Full partner-facing alert | ROC-AUC ~0.71 only modestly beats a naive 0.66 baseline, and much of the signal is regression to the mean |
