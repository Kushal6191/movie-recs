<!-- BEGIN headline -->
- **Status of this experiment.** The numbers below come from the final, amended run: several choices were changed after the first test-period results were seen (see [Changes after seeing results](#changes-after-seeing-results)), so they are exploratory. The original frozen run is kept in `results/first_run/`; confirming any of this needs a dataset that has not been looked at.
- **Primary target, protocol A, all 390 scored test users: not met.** Implicit ALS reaches NDCG@10 0.276 against 0.262 for Popularity (the better baseline on validation): +5.1% (95% CI +1.4% to +9.2%). Against the 10% target, the whole interval is below the target.
- **Users with history only (121 users): met on point estimate only.** ALS 0.187 against 0.144: +30.0% (95% CI +7.4% to +57.2%). The point estimate is above 10%; the interval for the margin (-0.004 to +0.060) includes zero, so the declared strict test is not passed.
- **Cold-start arithmetic (zero prior ratings at the fixed cutoff).** 269 of 390 scored users (69.0%) have no rating before the test period; they carry 83.0% of the popularity baseline's total NDCG. With an identical fallback for them, the overall 10% target needs the 121 users with history to improve by 58.7% (NDCG@10 0.229 against 0.144). These users stay in the cold bucket for the whole test period in this snapshot; the forward-chaining table below lets them gain history.
- **Four serving policies against global popularity, all users (exploratory, not a declared criterion):** ALS warm + popularity cold +5.1% (+1.4% to +9.2%); popularity warm + demographic cold +6.0% (+2.3% to +9.9%); ALS warm + demographic cold +11.1% (+5.8% to +16.9%); ALS warm + demographic cold, demographics missing for half the users +7.4% (+2.5% to +12.7%). Warm-user model only (both with demographic cold start), ALS minus popularity: +0.013 NDCG@10 (+0.004 to +0.024), ALS ahead (interval above zero). Cold-user rule only (both with ALS for warm users), demographic minus popularity: +0.016 (+0.006 to +0.025), demographic cold start ahead (interval above zero). Age and gender are assumed to be known at serving time; the missing-demographics row shows the degradation when they are not.
- **Forward chaining (models refit before every window, history grows):** ALS against popularity by number of prior ratings: 0: +0.0% (+0.0% to +0.0%, 269 user-windows); 1-5: -100.0% (-100.0% to -100.0%, 2 user-windows, too few to interpret); 6-19: +51.3% (-31.1% to +230.8%, 14 user-windows, too few to interpret); 20-49: +27.4% (-8.6% to +97.2%, 42 user-windows); 50+: +44.0% (+12.5% to +82.3%, 222 user-windows); all: +10.1% (+3.6% to +17.1%, 549 user-windows). Buckets with at least 30 user-windows and an interval above zero: 50+.
- **Sensitivity, 70/10/20 split with everything re-tuned:** ALS against Item-kNN, all users: +5.9% (95% CI +1.9% to +10.9%), not met; users with history (95): +46.6% (95% CI +14.2% to +99.9%), met (strict).
- **Protocol B (per-user holdout, randomised timestamp ties; 909 users, all with history):** ALS against Item-kNN: NDCG@10 0.168 against 0.163, +2.9% (95% CI -2.7% to +8.8%), not met. This protocol still uses other users' later ratings in training (cross-user future information), so it is not a deployment simulation.
- **Protocol B against plain popularity:** ALS 0.168 against 0.097, +73.5% (95% CI +56.0% to +93.3%). Models at or above +10% on the point estimate: Item-kNN, PureSVD, Implicit ALS, EASE, ALS + popularity penalty; below: Item mean rating (-13.6%), Biased MF (ratings) (-45.8%), Biased MF (NDCG-selected) (-45.8%).
- **Protocol B split robustness (tuned settings fixed):** across 6 random tie-break seeds ALS against item-kNN ranges from +0.4% to +2.9% (SD 1.0 points); keeping each user's timestamp group together gives +0.4% (-4.6% to +5.8%) against item-kNN.
- **ALS minus the other strong models, protocol A, all users (NDCG@10, paired 95% CI):** Item-kNN +0.011 (+0.002 to +0.020): first model ahead (interval above zero); PureSVD +0.004 (-0.001 to +0.008): ordering unresolved (interval contains zero); EASE +0.004 (-0.000 to +0.008): ordering unresolved (interval contains zero). A non-significant difference is not evidence of equivalence.
- **Recommendation concentration.** Head-title share of recommendations is 1.00 for popularity and 0.99 for ALS; catalog coverage@10 (over all 401 served users) is 0.045 for popularity, 0.091 for item-kNN and 0.170 for ALS.
- **Popularity penalty (beta 0.2, chosen on validation so that warm-user NDCG@10 stays within 5% of unpenalised ALS):** on test, all users -2.7% (-5.0% to -0.5%); users with history -12.9% (-22.5% to -2.3%); cold users +0.0%. Coverage@10 0.170 to 0.276; novelty 1.22 to 1.38 bits. The cost for users with history exceeded the 5% tolerance used for selection.
- **Rating prediction (RMSE, protocol A):** global mean 1.122, item mean 1.041, damped bias model 1.027, biased matrix factorization 1.024. Paired RMSE difference, factorization minus bias model: -0.0023 (-0.0036 to -0.0013): factorization ahead (interval below zero) (lower RMSE is better).
- **ALS ablations (validation):** factors from 8 to 128 change NDCG@10 by at most 0.0024; different init seeds by up to 0.0020. Confidence alpha 60 changes it by -0.0226; training on ratings of 4 and 5 only changes it by +0.0083 (interval -0.0027 to +0.0203, includes zero; not adopted).
- **Who is scored (protocol A):** 401 users have a held-out rating, 393 have a positive, 390 have an eligible positive and are scored. 1.7% of positive test ratings are on items absent from the history catalog and cannot be recommended. The sign of the bias from observed-only labels (missing is not the same as disliked, and exposure follows the historical recommender and UI) is unknown; the sensitivity table shows how the ordering moves under other readings.
<!-- END headline -->

<!-- BEGIN summary -->
| Protocol | Ratings train / val / test | Catalog at test | Scored test users | Cold / sparse / established | Relevant test ratings off catalog |
| :--- | :--- | ---: | ---: | ---: | ---: |
| A: chronological 60/10/30 (primary) | 60,000 / 10,001 / 29,999 | 1,573 | 390 | 269 / 7 / 114 | 1.7% |
| A': chronological 70/10/20 (sensitivity) | 70,001 / 10,002 / 19,997 | 1,616 | 287 | 192 / 5 / 90 | 0.8% |
| B: per-user holdout, randomised timestamp ties (secondary) | 70,012 / 9,988 / 20,000 | 1,613 | 909 | 0 / 104 / 805 | 0.2% |
<!-- END summary -->

<!-- BEGIN eligibility_a -->
| Stage | All | Cold | Sparse | Established |
| :--- | ---: | ---: | ---: | ---: |
| users: users with any held-out rating | 401 | 269 | 7 | 125 |
| users: ... with at least one positive (rating 4 or 5) | 393 | 269 | 7 | 117 |
| users: ... with at least one eligible positive (item in catalog): scored | 390 | 269 | 7 | 114 |
| users: ... positives all off catalog: not scored | 3 | 0 | 0 | 3 |
| users: ... no positive at all: not scored | 8 | 0 | 0 | 8 |
| ratings: held-out ratings | 29,999 | 25,860 | 137 | 4,002 |
| ratings: positive held-out ratings | 16,406 | 14,087 | 83 | 2,236 |
| ratings: positives on off-catalog items (unreachable) | 281 | 191 | 1 | 89 |
<!-- END eligibility_a -->

<!-- BEGIN ranking_a -->
| Model | NDCG@10 (95% CI) | Recall@10 (95% CI) | MAP@10 | Coverage@10 | Novelty (bits) | Head share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Random | 0.027 (0.022 to 0.034) | 0.007 (0.004 to 0.010) | 0.009 | 0.910 | 5.32 | 0.19 |
| Popularity | 0.262 (0.240 to 0.286) | 0.084 (0.075 to 0.093) | 0.150 | 0.045 | 1.03 | 1.00 |
| Item mean rating | 0.253 (0.225 to 0.281) | 0.069 (0.059 to 0.081) | 0.164 | 0.035 | 1.47 | 1.00 |
| Item-kNN | 0.265 (0.241 to 0.289) | 0.082 (0.074 to 0.091) | 0.155 | 0.091 | 1.13 | 1.00 |
| PureSVD | 0.272 (0.249 to 0.296) | 0.094 (0.084 to 0.104) | 0.158 | 0.178 | 1.23 | 0.99 |
| Implicit ALS | 0.276 (0.252 to 0.300) | 0.096 (0.087 to 0.107) | 0.162 | 0.170 | 1.22 | 0.99 |
| EASE | 0.272 (0.248 to 0.296) | 0.093 (0.083 to 0.103) | 0.159 | 0.154 | 1.20 | 0.99 |
| Biased MF (ratings) | 0.202 (0.182 to 0.223) | 0.089 (0.076 to 0.103) | 0.105 | 0.047 | 2.27 | 0.87 |
| Biased MF (NDCG-selected) | 0.195 (0.175 to 0.217) | 0.073 (0.063 to 0.083) | 0.102 | 0.150 | 2.39 | 0.82 |
| ALS + popularity penalty | 0.268 (0.245 to 0.292) | 0.090 (0.080 to 0.100) | 0.155 | 0.276 | 1.38 | 0.95 |
| Demographic popularity | 0.283 (0.260 to 0.308) | 0.089 (0.079 to 0.099) | 0.171 | 0.078 | 1.14 | 1.00 |
| Popularity + demographic cold start | 0.278 (0.255 to 0.303) | 0.086 (0.077 to 0.096) | 0.167 | 0.046 | 1.11 | 1.00 |
| ALS + demographic cold start | 0.292 (0.267 to 0.317) | 0.099 (0.089 to 0.110) | 0.179 | 0.170 | 1.30 | 0.99 |
| ALS + demographic (50% missing) | 0.282 (0.257 to 0.306) | 0.097 (0.087 to 0.108) | 0.167 | 0.170 | 1.27 | 0.99 |
<!-- END ranking_a -->

<!-- BEGIN segments_a -->
| Model | Cold (n=269) | Sparse (n=7) | Established (n=114) |
| :--- | ---: | ---: | ---: |
| Popularity | 0.315 (0.288 to 0.343) | 0.159 (0.058 to 0.269) | 0.143 (0.106 to 0.184) |
| Item mean rating | 0.296 (0.261 to 0.332) | 0.113 (0.031 to 0.210) | 0.159 (0.120 to 0.202) |
| Item-kNN | 0.315 (0.288 to 0.343) | 0.170 (0.047 to 0.294) | 0.151 (0.109 to 0.197) |
| PureSVD | 0.315 (0.288 to 0.343) | 0.168 (0.069 to 0.268) | 0.176 (0.135 to 0.223) |
| Implicit ALS | 0.315 (0.288 to 0.343) | 0.159 (0.052 to 0.274) | 0.189 (0.144 to 0.239) |
| EASE | 0.315 (0.288 to 0.343) | 0.167 (0.051 to 0.292) | 0.176 (0.132 to 0.223) |
| Biased MF (ratings) | 0.227 (0.202 to 0.252) | 0.073 (0.020 to 0.135) | 0.151 (0.116 to 0.189) |
| Biased MF (NDCG-selected) | 0.227 (0.202 to 0.252) | 0.066 (0.009 to 0.147) | 0.129 (0.094 to 0.167) |
| ALS + popularity penalty | 0.315 (0.288 to 0.343) | 0.148 (0.048 to 0.251) | 0.164 (0.124 to 0.208) |
| Demographic popularity | 0.338 (0.311 to 0.367) | 0.221 (0.109 to 0.322) | 0.156 (0.116 to 0.199) |
| Popularity + demographic cold start | 0.338 (0.311 to 0.367) | 0.159 (0.058 to 0.269) | 0.143 (0.106 to 0.184) |
| ALS + demographic cold start | 0.338 (0.311 to 0.367) | 0.159 (0.052 to 0.274) | 0.189 (0.144 to 0.239) |
| ALS + demographic (50% missing) | 0.324 (0.298 to 0.352) | 0.159 (0.052 to 0.274) | 0.189 (0.144 to 0.239) |
<!-- END segments_a -->

<!-- BEGIN targets -->
| Protocol | Criterion | Users | Comparison | n | NDCG@10 (challenger / baseline) | Relative change (95% CI) | CI of NDCG - 1.10 x baseline | Verdict |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: | ---: | :--- |
| A | T1 | all | Implicit ALS vs Popularity | 390 | 0.276 / 0.262 | +5.1% (+1.4% to +9.2%) | -0.023 to -0.002 | not met |
| A | T2 | warm | Implicit ALS vs Popularity | 121 | 0.187 / 0.144 | +30.0% (+7.4% to +57.2%) | -0.004 to +0.060 | met on point estimate only |
| A | T3 | all | EASE vs Popularity | 390 | 0.272 / 0.262 | +3.7% (+0.1% to +7.5%) | -0.027 to -0.006 | not met |
| A | D1 | all | Implicit ALS vs Popularity | 390 | 0.276 / 0.262 | +5.1% (+1.4% to +9.2%) | -0.023 to -0.002 | descriptive only |
| A' | T1 | all | Implicit ALS vs Item-kNN | 287 | 0.256 / 0.242 | +5.9% (+1.9% to +10.9%) | -0.020 to +0.002 | not met |
| A' | T2 | warm | Implicit ALS vs Item-kNN | 95 | 0.136 / 0.093 | +46.6% (+14.2% to +99.9%) | +0.004 to +0.068 | met (strict) |
| A' | T3 | all | Implicit ALS vs Item-kNN | 287 | 0.256 / 0.242 | +5.9% (+1.9% to +10.9%) | -0.020 to +0.002 | not met |
| A' | D1 | all | EASE vs Item-kNN | 287 | 0.260 / 0.242 | +7.5% (+3.7% to +12.3%) | -0.016 to +0.006 | descriptive only |
| B | T1 | all | Implicit ALS vs Item-kNN | 909 | 0.168 / 0.163 | +2.9% (-2.7% to +8.8%) | -0.021 to -0.002 | not met |
| B | T2 | warm | Implicit ALS vs Item-kNN | 909 | 0.168 / 0.163 | +2.9% (-2.7% to +8.8%) | -0.021 to -0.002 | not met |
| B | T3 | all | Implicit ALS vs Item-kNN | 909 | 0.168 / 0.163 | +2.9% (-2.7% to +8.8%) | -0.021 to -0.002 | not met |
| B | D1 | all | PureSVD vs Item-kNN | 909 | 0.172 / 0.163 | +5.6% (+0.3% to +11.3%) | -0.016 to +0.002 | descriptive only |
<!-- END targets -->

<!-- BEGIN policies_a -->
| Policy (NDCG@10, change vs popularity with 95% CI) | All scored users | Cold users | Users with history |
| :--- | ---: | ---: | ---: |
| Global popularity for everyone | 0.262 | 0.315 | 0.144 |
| ALS for users with history, popularity for cold users | 0.276 (+5.1%; +1.4% to +9.2%) | 0.315 (+0.0%; +0.0% to +0.0%) | 0.187 (+30.0%; +7.4% to +57.2%) |
| Popularity for users with history, demographic popularity for cold users | 0.278 (+6.0%; +2.3% to +9.9%) | 0.338 (+7.3%; +3.0% to +12.1%) | 0.144 (+0.0%; +0.0% to +0.0%) |
| ALS for users with history, demographic popularity for cold users | 0.292 (+11.1%; +5.8% to +16.9%) | 0.338 (+7.3%; +3.0% to +12.1%) | 0.187 (+30.0%; +7.4% to +57.2%) |
| As above, but age and gender missing for a random half of the users | 0.282 (+7.4%; +2.5% to +12.7%) | 0.324 (+2.7%; -0.7% to +6.6%) | 0.187 (+30.0%; +7.4% to +57.2%) |
<!-- END policies_a -->

<!-- BEGIN paired_a -->
| Paired comparison | NDCG@10 (a / b) | Difference (95% CI) | Ordering |
| :--- | ---: | ---: | :--- |
| Implicit ALS minus Item-kNN | 0.276 / 0.265 | 0.011 (0.002 to 0.020) | resolved |
| Implicit ALS minus PureSVD | 0.276 / 0.272 | 0.004 (-0.001 to 0.008) | unresolved |
| Implicit ALS minus EASE | 0.276 / 0.272 | 0.004 (-0.000 to 0.008) | unresolved |
| Implicit ALS minus Popularity | 0.276 / 0.262 | 0.013 (0.004 to 0.024) | resolved |
| Implicit ALS minus Biased MF (NDCG-selected) | 0.276 / 0.195 | 0.080 (0.058 to 0.103) | resolved |
| Popularity + demographic cold start minus Popularity | 0.278 / 0.262 | 0.016 (0.006 to 0.025) | resolved |
| Popularity + demographic cold start minus Implicit ALS | 0.278 / 0.276 | 0.002 (-0.012 to 0.016) | unresolved |
| ALS + demographic cold start minus Popularity | 0.292 / 0.262 | 0.029 (0.016 to 0.043) | resolved |
| ALS + demographic cold start minus Popularity + demographic cold start | 0.292 / 0.278 | 0.013 (0.004 to 0.024) | resolved |
| ALS + demographic cold start minus Implicit ALS | 0.292 / 0.276 | 0.016 (0.006 to 0.025) | resolved |
| ALS + demographic (50% missing) minus ALS + demographic cold start | 0.282 / 0.292 | -0.010 (-0.017 to -0.003) | resolved |
| ALS + demographic (50% missing) minus Popularity | 0.282 / 0.262 | 0.019 (0.007 to 0.032) | resolved |
<!-- END paired_a -->

<!-- BEGIN forward -->
| Prior ratings | User-windows / users | Popularity | Item-kNN | EASE | ALS | ALS + demographic | ALS vs popularity (95% CI) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 269 / 269 | 0.302 | 0.302 | 0.302 | 0.302 | 0.325 | +0.0% (+0.0% to +0.0%) |
| 1-5 | 2 / 2 | 0.314 | 0.000 | 0.000 | 0.000 | 0.000 | -100.0% (-100.0% to -100.0%) |
| 6-19 | 14 / 14 | 0.170 | 0.220 | 0.234 | 0.257 | 0.257 | +51.3% (-31.1% to +230.8%) |
| 20-49 | 42 / 33 | 0.159 | 0.194 | 0.197 | 0.202 | 0.202 | +27.4% (-8.6% to +97.2%) |
| 50+ | 222 / 130 | 0.090 | 0.098 | 0.130 | 0.130 | 0.130 | +44.0% (+12.5% to +82.3%) |
| all | 549 / 393 | 0.202 | 0.208 | 0.222 | 0.223 | 0.234 | +10.1% (+3.6% to +17.1%) |
<!-- END forward -->

<!-- BEGIN penalty_a -->
| Users | n | NDCG@10 ALS | NDCG@10 penalised | Change (95% CI) | Novelty bits ALS / penalised | Coverage@10 ALS / penalised |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| all | 390 | 0.276 | 0.268 | -2.7% (-5.0% to -0.5%) | 1.22 / 1.38 | 0.170 / 0.276 |
| cold | 269 | 0.315 | 0.315 | +0.0% (+0.0% to +0.0%) | 0.94 / 0.94 | 0.006 / 0.006 |
| warm | 121 | 0.187 | 0.163 | -12.9% (-22.5% to -2.3%) | 1.84 / 2.36 | 0.170 / 0.276 |
| sparse | 7 | 0.159 | 0.148 | -7.1% (-14.3% to +0.0%) | 1.93 / 2.39 | 0.024 / 0.025 |
| established | 114 | 0.189 | 0.164 | -13.2% (-23.7% to -2.2%) | 1.83 / 2.35 | 0.167 / 0.271 |
<!-- END penalty_a -->

<!-- BEGIN sensitivity_a -->
| Evaluation variant | n | Popularity | Item-kNN | EASE | Implicit ALS | ALS + demographic cold start |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| main (eligible positives) | 390 | 0.262 (0.240 to 0.286) | 0.265 (0.241 to 0.289) | 0.272 (0.248 to 0.296) | 0.276 (0.252 to 0.300) | 0.292 (0.267 to 0.317) |
| positives on mid and tail items only | 366 | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) | 0.001 (0.000 to 0.002) | 0.001 (0.000 to 0.003) | 0.001 (0.000 to 0.003) |
| off-catalog positives counted as unreachable | 393 | 0.260 (0.236 to 0.284) | 0.262 (0.238 to 0.287) | 0.269 (0.245 to 0.294) | 0.273 (0.248 to 0.298) | 0.289 (0.264 to 0.315) |
| 1-2 eligible positives | 27 | 0.031 (0.000 to 0.086) | 0.007 (0.000 to 0.021) | 0.051 (0.000 to 0.140) | 0.059 (0.000 to 0.147) | 0.059 (0.000 to 0.147) |
| 3-9 eligible positives | 69 | 0.074 (0.048 to 0.103) | 0.068 (0.044 to 0.096) | 0.102 (0.073 to 0.133) | 0.104 (0.074 to 0.136) | 0.107 (0.077 to 0.141) |
| 10+ eligible positives | 294 | 0.328 (0.303 to 0.354) | 0.335 (0.308 to 0.362) | 0.332 (0.306 to 0.360) | 0.336 (0.310 to 0.363) | 0.356 (0.329 to 0.384) |
<!-- END sensitivity_a -->

<!-- BEGIN rmse_a -->
| Model | All test ratings | Cold users | Warm users |
| :--- | ---: | ---: | ---: |
| Global mean | 1.122 (1.090 to 1.156) | 1.116 (1.079 to 1.154) | 1.159 (1.100 to 1.219) |
| Item mean | 1.041 (1.010 to 1.073) | 1.038 (1.004 to 1.075) | 1.061 (0.993 to 1.130) |
| User mean | 1.126 (1.093 to 1.161) | 1.116 (1.079 to 1.154) | 1.184 (1.102 to 1.262) |
| Damped user + item bias | 1.027 (0.995 to 1.060) | 1.028 (0.993 to 1.067) | 1.017 (0.954 to 1.083) |
| Biased matrix factorization | 1.024 (0.992 to 1.058) | 1.028 (0.993 to 1.067) | 1.000 (0.936 to 1.068) |
<!-- END rmse_a -->

<!-- BEGIN rmse_diff_a -->
| Paired RMSE comparison (all test ratings) | RMSE (a / b) | Difference (95% CI) | Ordering |
| :--- | ---: | ---: | :--- |
| Damped bias model minus Item mean | 1.027 / 1.041 | -0.014 (-0.023 to -0.006) | resolved |
| Biased MF minus Damped bias model | 1.024 / 1.027 | -0.002 (-0.004 to -0.001) | resolved |
| Biased MF minus Item mean | 1.024 / 1.041 | -0.017 (-0.025 to -0.009) | resolved |
<!-- END rmse_diff_a -->

<!-- BEGIN tiers_a -->
| Model | Head items | Mid items | Tail items |
| :--- | ---: | ---: | ---: |
| Popularity | 0.088 (0.081 to 0.095) | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) |
| Item-kNN | 0.090 (0.082 to 0.098) | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) |
| Implicit ALS | 0.091 (0.083 to 0.099) | 0.001 (0.000 to 0.003) | 0.000 (0.000 to 0.000) |
| EASE | 0.090 (0.082 to 0.098) | 0.001 (0.000 to 0.002) | 0.000 (0.000 to 0.000) |
| ALS + popularity penalty | 0.088 (0.081 to 0.096) | 0.003 (0.000 to 0.005) | 0.000 (0.000 to 0.000) |
<!-- END tiers_a -->

<!-- BEGIN ranking_b -->
| Model | NDCG@10 (95% CI) | Recall@10 (95% CI) | MAP@10 | Coverage@10 | Novelty (bits) | Head share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Random | 0.009 (0.006 to 0.011) | 0.008 (0.005 to 0.011) | 0.003 | 0.996 | 5.88 | 0.17 |
| Popularity | 0.097 (0.087 to 0.107) | 0.079 (0.070 to 0.088) | 0.046 | 0.045 | 1.31 | 1.00 |
| Item mean rating | 0.084 (0.074 to 0.093) | 0.058 (0.052 to 0.066) | 0.040 | 0.043 | 1.85 | 1.00 |
| Item-kNN | 0.163 (0.151 to 0.176) | 0.152 (0.138 to 0.166) | 0.086 | 0.179 | 1.91 | 0.99 |
| PureSVD | 0.172 (0.159 to 0.186) | 0.151 (0.138 to 0.165) | 0.093 | 0.274 | 2.14 | 0.97 |
| Implicit ALS | 0.168 (0.156 to 0.181) | 0.156 (0.142 to 0.170) | 0.089 | 0.330 | 2.28 | 0.95 |
| EASE | 0.170 (0.157 to 0.184) | 0.150 (0.136 to 0.163) | 0.093 | 0.226 | 1.95 | 0.99 |
| Biased MF (ratings) | 0.052 (0.046 to 0.060) | 0.043 (0.037 to 0.049) | 0.022 | 0.086 | 2.80 | 0.86 |
| Biased MF (NDCG-selected) | 0.052 (0.046 to 0.060) | 0.043 (0.037 to 0.049) | 0.022 | 0.086 | 2.80 | 0.86 |
| ALS + popularity penalty | 0.162 (0.150 to 0.175) | 0.153 (0.139 to 0.167) | 0.085 | 0.379 | 2.44 | 0.91 |
<!-- END ranking_b -->

<!-- BEGIN robustness_b -->
| Split variant | Users | Popularity | Item-kNN | ALS | ALS vs kNN | ALS vs popularity |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| random ties, seed 2026 | 909 | 0.097 | 0.163 | 0.168 | +2.9% (-2.7% to +8.8%) | +73.5% (+56.0% to +93.3%) |
| random ties, seed 2027 | 908 | 0.097 | 0.166 | 0.169 | +1.5% (-3.9% to +7.3%) | +73.6% (+56.6% to +92.8%) |
| random ties, seed 2028 | 907 | 0.094 | 0.163 | 0.166 | +2.3% (-3.2% to +8.4%) | +76.4% (+58.9% to +96.1%) |
| random ties, seed 2029 | 906 | 0.098 | 0.167 | 0.171 | +2.4% (-3.2% to +8.4%) | +74.0% (+56.9% to +93.8%) |
| random ties, seed 2030 | 908 | 0.098 | 0.167 | 0.168 | +0.4% (-5.2% to +6.2%) | +71.7% (+54.4% to +91.5%) |
| random ties, seed 2031 | 908 | 0.096 | 0.166 | 0.167 | +0.6% (-4.8% to +6.6%) | +73.8% (+56.3% to +93.5%) |
| timestamp groups kept whole | 910 | 0.104 | 0.174 | 0.175 | +0.4% (-4.6% to +5.8%) | +68.6% (+52.8% to +86.6%) |
<!-- END robustness_b -->
