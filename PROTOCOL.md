# Evaluation protocol (declared before any model was run)

This file was committed before the first model result existed. Anything that changes after results were seen is
listed in the README under "Changes after seeing results". The git history is the record.

## Question

Project 38 asked for a recommender comparison on public MovieLens ratings: popularity and item-similarity
baselines first, then matrix factorization, chronological splits, cold-start users tested separately, and a target
of **10% relative NDCG@10 improvement**, with Recall@10, catalog coverage and cold-start performance reported.

## Data and what counts as relevant

MovieLens 100K (see `data/PROVENANCE.md`). A test item is **relevant** for a user if the user rated it **4 or 5**.
Items a user already rated before the test period are never recommended again. Recommendations are ranked over the
whole catalog (no sampled negatives).

## Splits (time-aware, no leakage)

**Protocol A, primary: global chronological split.** All 100,000 ratings are sorted by timestamp. The first 60% of
ratings are train, the next 10% are validation, the last 30% are test. Cut points are timestamps, so no rating at
the cut-off time appears on both sides. Consequences, accepted in advance: most users rate in one short session, so
many test users have no earlier rating at all (cold-start users) and a model can only be personal for the rest.

**Protocol B, secondary: per-user temporal holdout.** For each user, ratings are sorted by time; the last 20% (at
least one) are test, the 10% before them (at least one) are validation, the rest are train. Every user has history.
This protocol is *not* leakage-free across users (training contains other users' later ratings), so it is reported
as a power check on personalization, never as the headline.

**Sensitivity.** Protocol A is repeated with a 70/10/20 split, with every hyperparameter re-tuned.

**Catalog.** The recommendable catalog is the set of items with at least one rating in the data the model is fitted
on. Test ratings on items outside it cannot be recommended by any collaborative model; they are dropped from the
relevant set and their share is reported.

**Tuning discipline.** Hyperparameters are chosen on validation NDCG@10 (validation RMSE for the rating model),
fitting on train only. The chosen configuration is then refit on train plus validation and evaluated on test
**once**. Ablations and sweeps run on validation only.

**Segments (by number of ratings in the fitted history).** Cold: 0. Sparse: 1 to 19. Established: 20 or more.
Items: head = the 20% most-rated catalog items, tail = the 50% least-rated, mid = the rest.

## Models

Random; global popularity (count of ratings); damped item-mean ranking; item-kNN (cosine on binary interactions,
shrinkage, top-k neighbours); PureSVD (truncated SVD of the binary matrix); implicit-feedback ALS (Hu, Koren and
Volinsky; hand-written, all ratings as interactions with confidence 1 + alpha); EASE (closed-form linear
autoencoder; an extra strong baseline, not required by the spec); biased explicit matrix factorization ranked by
predicted rating (hand-written ALS on residuals of a damped bias model); ALS with a popularity penalty.
Users with no history get the popularity ranking from every personalised model, except in the cold-start table
which also tests demographic popularity (item counts within gender x age band, shrunk toward global counts).

Grids (validation only):

| Model | Grid |
|---|---|
| Item-mean damping m | 1, 5, 10, 25, 50 |
| Item-kNN | k in 20, 50, 100, 200; shrinkage s in 0, 10, 50 |
| PureSVD | factors 10, 20, 50, 100 |
| ALS | factors 16, 32, 64; reg 1, 10, 50; alpha 5, 20, 60; 15 iterations |
| EASE | lambda 10, 100, 500, 1000, 3000 |
| Explicit MF | factors 8, 16, 32; reg 5, 10, 20; 15 iterations; bias damping 10 |
| Popularity penalty beta | 0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0; rule: the largest beta whose validation NDCG@10 is at least 95% of beta = 0 |
| Demographic shrinkage | 5, 20, 100, 500 |

## Metrics

NDCG@10 (binary gain), Recall@10, MAP@10 (normalised by min(relevant, 10)), hit rate@10, RMSE (all models that
predict ratings, with a fallback chain for unseen users/items, reported with the share of ratings that needed it),
catalog coverage@10, novelty (mean self-information of recommended items, in bits), head share of recommendations,
and hit rate by item tier. Only users with at least one relevant catalog item are scored for ranking metrics.

**Uncertainty.** 95% percentile bootstrap over **users** (2,000 resamples, fixed seed). Comparisons between models
use the same resampled users (paired).

## Success criteria, fixed now

The spec target is "10% relative NDCG@10 improvement" for matrix factorization over the baselines.

- **Primary target.** On protocol A, test NDCG@10 over all scored users: implicit ALS (tuned on validation) divided
  by the better of {popularity, item-kNN} (better = higher validation NDCG@10) is at least 1.10.
  - **Met (strict):** the paired-bootstrap 95% interval of `NDCG(ALS) - 1.10 * NDCG(baseline)` lies above zero.
  - **Met on the point estimate only:** ratio of at least 1.10 but the interval includes zero.
  - **Not met:** ratio below 1.10.
- **Secondary targets, same rule:** (1) the same comparison on users with at least one rating of history
  (sparse plus established); (2) the same comparison on protocol B; (3) the best of all models against the better
  baseline (an upper bound on what any model here achieves).
- **Reported regardless of outcome:** cold-start, coverage, novelty, RMSE, ablations. A result that misses a
  target is reported as a miss.

## Not claimed

No online, A/B or user-study evidence. No claim about any other dataset, and no claim about how this compares to
any other project.

## Amendments after the first full run (2026-12-23)

The first full run is committed unchanged in `results/first_run/` (git commit 8a180a8). After seeing it I changed
the following, and everything else in this file stands. The changes follow from two problems found in that run, not
from a wish to move a number, but they were made after the test numbers existed, so the final results are
exploratory in that sense and the README reports both runs.

1. **Explicit-MF grid was mis-specified.** Regularization 5, 10 and 20 (weighted by the number of ratings) shrank
   every factor to zero: all nine grid points gave identical validation RMSE, so "biased MF" was just the bias
   model. New grid: factors 8, 16, 32; regularization 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2.
2. **Grids whose chosen value sat on an edge were extended once, for every model**, so that no baseline is
   under-tuned relative to the factorization models. Item-mean damping adds 100, 200; item-kNN k becomes 10, 20, 50,
   100, 200, 400, 800; PureSVD factors add 5; ALS factors add 8, reg adds 200, alpha adds 1; demographic shrinkage
   adds 2000. The selection rule (best validation NDCG@10) did not change and test data was not used to pick any value.
3. **Added after the fact, exploratory only:** the stand-alone demographic-popularity model was named in the
   declared model list as a cold-start model, but the router "ALS for users with history, demographic popularity
   for users without" was not in the original declared list, and neither comparison against popularity was a
   declared success criterion. (An earlier version of this paragraph said the router was declared; that was wrong
   and is corrected here.) Both are reported as exploratory.
4. **Protocol B tie-breaking.** After the first run I found that 75.8% of all ratings share their timestamp with
   another rating by the same user, and that for 500 of 943 users the last history rating and the first test rating
   carry the same timestamp. The first run broke those ties by item id. Item ids correlate with release date, so that
   rule systematically put newer films into the test set. Ties are now broken by a seeded random key (independent of
   row order and item id). Protocol B is therefore a per-user hold-out that is time-ordered only as far as the
   timestamps allow, and is described that way in the README. Protocol A is not affected: its cut points never
   separate equal timestamps.

## Amendments after an independent review of the final run (2026-12-24)

An external review of the amended run raised the points below. Each was reproduced or refuted first; the confirmed
ones were fixed and every figure was regenerated. All of these changes were made after test-period numbers were
visible, so **the final results are an amended, exploratory experiment**. Only `results/first_run/` is the original
frozen experiment, and even that run is not an untouched confirmation: confirming any finding needs a dataset that
has not been looked at. The test period was therefore **not** evaluated once: it was evaluated at least twice, and
several choices changed between the evaluations.

5. **Beta rule uses warm users.** Overall validation NDCG hid the loss for users with history. Beta is now the
   largest grid value whose validation NDCG@10 *over users with history* is at least 95% of beta = 0. The popularity
   penalty table reports accuracy, coverage and novelty overall and by segment with paired intervals.
6. **Non-personalised models are evaluated directly.** Item mean and biased MF were previously overwritten by the
   popularity fallback for cold users, so their cold-user rows equalled popularity. They are now ranked for every
   user without a fallback.
7. **Explicit MF.** The default `BiasedMF` regularization (10.0) collapsed to the bias model; the default is now 0.1.
   Ranking scores are no longer clipped to [1, 5] (clipping created ties); predictions for RMSE still are. Two
   explicit configurations are reported: the RMSE-selected one and the validation-NDCG-selected one
   (`biased_mf_ndcg`).
8. **T3 defined.** T3 is the eligible model with the best *validation* NDCG@10. Eligible: item mean, PureSVD, ALS,
   EASE, ALS with popularity penalty, NDCG-selected biased MF (popularity, item-kNN and the demographic routers are
   baselines or exploratory rows). The original wording "the best of all models" was ambiguous; the implementation
   always used validation. The best eligible model *on test* is added as a descriptive row (D1), not a criterion.
9. **Serving policies and missing demographics.** Four policies are compared with paired differences: global
   popularity; ALS plus popularity for cold users; popularity plus demographic cold start; ALS plus demographic cold
   start. Age and gender are assumed to be available at serving time; a variant with demographics missing for a
   random half of the users (seed 4242, global share used for them) is reported.
10. **Evaluation population.** Coverage@10 is computed over every user with a held-out rating, not only users with an
   eligible positive. An eligibility waterfall, a sensitivity table (mid/tail positives only; off-catalog positives
   counted as unreachable; buckets by number of positives) and per-user paired outcomes are published.
11. **Bootstrap.** 10,000 resamples (was 2,000). The resample matrix is a function of the set of users alone, so
   identical populations get identical resamples in every table (T1 and T2 of protocol B previously had different
   intervals for the same users). Resamples with a zero denominator are NaN and dropped, and are counted.
   Intervals are conditional on the fitted models (sampling uncertainty over users); they do not include
   variation from re-fitting, re-tuning or re-splitting.
12. **Forward chaining (added post hoc).** Over the protocol A test period, six consecutive windows with equal
   rating counts; before each window every model is refitted on all earlier ratings with the validation-tuned
   settings. Results are reported by number of prior ratings. The protocol A snapshot keeps users cold for the whole
   test period; this removes that artefact.
13. **Protocol B robustness (added post hoc).** Protocol B is renamed "per-user holdout with randomised timestamp
   ties" (it uses other users' future ratings and is not a deployment simulation). The tuned settings are re-evaluated
   on six tie-break seeds and on a split that keeps each user's timestamp group whole.
14. **Leakage checks and `rank_eval` guards.** The checker now verifies train <= validation <= test per user, rejects
   empty partitions and rejects users with fewer than k recommendable items.
