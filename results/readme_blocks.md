<!-- BEGIN headline -->
- **Primary target, protocol A, all 390 scored test users: not met.** Implicit ALS reaches NDCG@10 0.276 against 0.262 for Popularity (the better baseline on validation): +5.1% (95% CI +1.5% to +9.2%). The 10% target needs a ratio of 1.10; the upper end of the interval, +9.2%, is below it.
- **Users with history only (121 users): met on point estimate only.** ALS 0.187 against 0.144: +30.0% (95% CI +7.8% to +56.5%). The point estimate clears 10%, but the interval for the margin (-0.004 to +0.060) includes zero, so the declared strict test is not passed.
- **Cold start dominates this split.** 269 of 390 scored test users (69.0%) had no rating before the test period; every personalised model falls back to the popularity ranking for them, so their scores are identical by construction.
- **Exploratory, not a declared criterion:** ranking cold users by popularity within their gender and age band beats global popularity for them: NDCG@10 0.338 against 0.315, +7.3% (95% CI +2.8% to +12.0%). Routing cold users that way and everyone else to ALS gives 0.292 over all users, +11.1% (95% CI +5.9% to +16.5%) against popularity. That clears 10%, but most of it comes from the cold-start rule, not from matrix factorization.
- **Sensitivity, 70/10/20 split with everything re-tuned:** ALS against Item-kNN, all users: +5.9% (95% CI +2.0% to +10.8%), not met; users with history (95): +46.6% (95% CI +13.8% to +98.8%), met (strict).
- **Protocol B (909 users, all with history):** ALS against Item-kNN: NDCG@10 0.168 against 0.163, +2.9% (95% CI -2.5% to +8.9%), not met.
- **Protocol B, ALS against plain popularity:** 0.168 against 0.097, +73.5% (95% CI +56.0% to +93.6%). With real per-user history the personalised models clear 10% easily over popularity; what they do not do is clear 10% over item-kNN, the stronger of the two declared baselines.
- **ALS against the other strong models, protocol A, all users (NDCG@10 difference, paired 95% CI):** Item-kNN +0.011 (+0.002 to +0.020); PureSVD +0.004 (-0.001 to +0.008); EASE +0.004 (-0.000 to +0.008).
- **Recommendations stay on popular titles.** Head-title share of recommendations is 1.00 for popularity and 0.99 for ALS; catalog coverage@10 is 0.045 for popularity, 0.088 for item-kNN and 0.167 for ALS.
- **Popularity penalty (beta 0.4, chosen on validation to lose at most 5% NDCG@10):** validation loss -4.9%, but on test NDCG@10 0.247 against 0.276 (-10.4%), coverage@10 0.370 against 0.167, novelty 1.67 against 1.22 bits. The validation estimate of the cost was too optimistic.
- **Rating prediction (RMSE, protocol A):** global mean 1.122, item mean 1.041, damped bias model 1.027, biased matrix factorization 1.024. Factorization and the bias model differ by far less than their intervals.
- **ALS is flat in most settings (validation):** factors from 8 to 128 change NDCG@10 by at most 0.0024; different init seeds by up to 0.0020, while on test ALS leads the better of PureSVD and EASE by only 0.004. Confidence alpha 60 loses 0.0226; training on ratings of 4 and 5 only gains 0.0083 (interval -0.0028 to +0.0200, includes zero, not adopted).
<!-- END headline -->

<!-- BEGIN summary -->
| Protocol | Ratings train / val / test | Catalog at test | Scored test users | Cold / sparse / established | Relevant test ratings off catalog |
| :--- | :--- | ---: | ---: | ---: | ---: |
| A: chronological 60/10/30 (primary) | 60,000 / 10,001 / 29,999 | 1,573 | 390 | 269 / 7 / 114 | 1.7% |
| A': chronological 70/10/20 (sensitivity) | 70,001 / 10,002 / 19,997 | 1,616 | 287 | 192 / 5 / 90 | 0.8% |
| B: per-user holdout by timestamp, ties random (secondary) | 70,012 / 9,988 / 20,000 | 1,613 | 909 | 0 / 104 / 805 | 0.2% |
<!-- END summary -->

<!-- BEGIN ranking_a -->
| Model | NDCG@10 (95% CI) | Recall@10 (95% CI) | MAP@10 | Coverage@10 | Novelty (bits) | Head share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Random | 0.027 (0.021 to 0.034) | 0.007 (0.004 to 0.010) | 0.009 | 0.904 | 5.32 | 0.19 |
| Popularity | 0.262 (0.240 to 0.285) | 0.084 (0.075 to 0.094) | 0.150 | 0.045 | 1.03 | 1.00 |
| Item mean rating | 0.266 (0.243 to 0.289) | 0.093 (0.082 to 0.106) | 0.153 | 0.038 | 1.20 | 1.00 |
| Item-kNN | 0.265 (0.240 to 0.289) | 0.082 (0.074 to 0.091) | 0.155 | 0.088 | 1.13 | 1.00 |
| PureSVD | 0.272 (0.249 to 0.296) | 0.094 (0.084 to 0.104) | 0.158 | 0.177 | 1.23 | 0.99 |
| Implicit ALS | 0.276 (0.253 to 0.300) | 0.096 (0.087 to 0.108) | 0.162 | 0.167 | 1.22 | 0.99 |
| EASE | 0.272 (0.248 to 0.296) | 0.093 (0.083 to 0.103) | 0.159 | 0.151 | 1.20 | 0.99 |
| Biased MF (ratings) | 0.263 (0.240 to 0.286) | 0.101 (0.087 to 0.115) | 0.149 | 0.051 | 1.49 | 0.94 |
| ALS + popularity penalty | 0.247 (0.224 to 0.269) | 0.078 (0.070 to 0.088) | 0.140 | 0.370 | 1.67 | 0.83 |
| Demographic popularity | 0.283 (0.259 to 0.307) | 0.089 (0.079 to 0.099) | 0.171 | 0.074 | 1.14 | 1.00 |
| ALS + demographic cold start | 0.292 (0.267 to 0.316) | 0.099 (0.088 to 0.110) | 0.179 | 0.167 | 1.30 | 0.99 |
<!-- END ranking_a -->

<!-- BEGIN segments_a -->
| Model | Cold (n=269) | Sparse (n=7) | Established (n=114) |
| :--- | ---: | ---: | ---: |
| Popularity | 0.315 (0.290 to 0.344) | 0.159 (0.054 to 0.268) | 0.143 (0.107 to 0.185) |
| Item mean rating | 0.315 (0.290 to 0.344) | 0.113 (0.031 to 0.210) | 0.159 (0.120 to 0.204) |
| Item-kNN | 0.315 (0.290 to 0.344) | 0.170 (0.056 to 0.287) | 0.151 (0.110 to 0.200) |
| PureSVD | 0.315 (0.290 to 0.344) | 0.168 (0.068 to 0.265) | 0.176 (0.135 to 0.224) |
| Implicit ALS | 0.315 (0.290 to 0.344) | 0.159 (0.055 to 0.270) | 0.189 (0.143 to 0.242) |
| EASE | 0.315 (0.290 to 0.344) | 0.167 (0.059 to 0.285) | 0.176 (0.132 to 0.225) |
| Biased MF (ratings) | 0.315 (0.290 to 0.344) | 0.073 (0.020 to 0.133) | 0.151 (0.118 to 0.189) |
| ALS + popularity penalty | 0.315 (0.290 to 0.344) | 0.120 (0.044 to 0.203) | 0.093 (0.065 to 0.125) |
| Demographic popularity | 0.338 (0.312 to 0.367) | 0.221 (0.102 to 0.323) | 0.156 (0.117 to 0.199) |
| ALS + demographic cold start | 0.338 (0.312 to 0.367) | 0.159 (0.055 to 0.270) | 0.189 (0.143 to 0.242) |
<!-- END segments_a -->

<!-- BEGIN targets -->
| Protocol | Criterion | Users | Comparison | n | NDCG@10 (challenger / baseline) | Relative change (95% CI) | CI of NDCG - 1.10 x baseline | Verdict |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: | ---: | :--- |
| A | T1 | all | Implicit ALS vs Popularity | 390 | 0.276 / 0.262 | +5.1% (+1.5% to +9.2%) | -0.023 to -0.002 | not met |
| A | T2 | warm | Implicit ALS vs Popularity | 121 | 0.187 / 0.144 | +30.0% (+7.8% to +56.5%) | -0.004 to +0.060 | met on point estimate only |
| A | T3 | all | EASE vs Popularity | 390 | 0.272 / 0.262 | +3.7% (-0.0% to +7.6%) | -0.026 to -0.006 | not met |
| A' | T1 | all | Implicit ALS vs Item-kNN | 287 | 0.256 / 0.242 | +5.9% (+2.0% to +10.8%) | -0.020 to +0.002 | not met |
| A' | T2 | warm | Implicit ALS vs Item-kNN | 95 | 0.136 / 0.093 | +46.6% (+13.8% to +98.8%) | +0.004 to +0.067 | met (strict) |
| A' | T3 | all | Implicit ALS vs Item-kNN | 287 | 0.256 / 0.242 | +5.9% (+2.0% to +10.8%) | -0.020 to +0.002 | not met |
| B | T1 | all | Implicit ALS vs Item-kNN | 909 | 0.168 / 0.163 | +2.9% (-2.5% to +8.9%) | -0.021 to -0.002 | not met |
| B | T2 | warm | Implicit ALS vs Item-kNN | 909 | 0.168 / 0.163 | +2.9% (-2.8% to +8.7%) | -0.022 to -0.002 | not met |
| B | T3 | all | Implicit ALS vs Item-kNN | 909 | 0.168 / 0.163 | +2.9% (-2.5% to +8.9%) | -0.021 to -0.002 | not met |
<!-- END targets -->

<!-- BEGIN rmse_a -->
| Model | All test ratings | Cold users | Warm users |
| :--- | ---: | ---: | ---: |
| Global mean | 1.122 (1.090 to 1.157) | 1.116 (1.081 to 1.155) | 1.159 (1.102 to 1.214) |
| Item mean | 1.041 (1.010 to 1.072) | 1.038 (1.002 to 1.074) | 1.061 (0.995 to 1.129) |
| User mean | 1.126 (1.092 to 1.161) | 1.116 (1.081 to 1.155) | 1.184 (1.103 to 1.261) |
| Damped user + item bias | 1.027 (0.995 to 1.061) | 1.028 (0.993 to 1.066) | 1.017 (0.955 to 1.082) |
| Biased matrix factorization | 1.024 (0.992 to 1.059) | 1.028 (0.993 to 1.066) | 1.000 (0.936 to 1.068) |
<!-- END rmse_a -->

<!-- BEGIN tiers_a -->
| Model | Head items | Mid items | Tail items |
| :--- | ---: | ---: | ---: |
| Popularity | 0.088 (0.082 to 0.095) | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) |
| Item-kNN | 0.090 (0.083 to 0.097) | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) |
| Implicit ALS | 0.091 (0.084 to 0.100) | 0.001 (0.000 to 0.003) | 0.000 (0.000 to 0.000) |
| EASE | 0.090 (0.083 to 0.098) | 0.001 (0.000 to 0.002) | 0.000 (0.000 to 0.000) |
| ALS + popularity penalty | 0.081 (0.074 to 0.088) | 0.007 (0.004 to 0.011) | 0.001 (0.000 to 0.003) |
<!-- END tiers_a -->

<!-- BEGIN ranking_b -->
| Model | NDCG@10 (95% CI) | Recall@10 (95% CI) | MAP@10 | Coverage@10 | Novelty (bits) | Head share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Random | 0.009 (0.006 to 0.011) | 0.008 (0.005 to 0.011) | 0.003 | 0.996 | 5.88 | 0.17 |
| Popularity | 0.097 (0.087 to 0.107) | 0.079 (0.070 to 0.088) | 0.046 | 0.045 | 1.31 | 1.00 |
| Item mean rating | 0.084 (0.074 to 0.093) | 0.058 (0.052 to 0.065) | 0.040 | 0.043 | 1.85 | 1.00 |
| Item-kNN | 0.163 (0.151 to 0.176) | 0.152 (0.138 to 0.166) | 0.086 | 0.178 | 1.91 | 0.99 |
| PureSVD | 0.172 (0.160 to 0.185) | 0.151 (0.138 to 0.166) | 0.093 | 0.272 | 2.14 | 0.97 |
| Implicit ALS | 0.168 (0.156 to 0.181) | 0.156 (0.143 to 0.170) | 0.089 | 0.330 | 2.28 | 0.95 |
| EASE | 0.170 (0.158 to 0.184) | 0.150 (0.137 to 0.163) | 0.093 | 0.223 | 1.95 | 0.99 |
| Biased MF (ratings) | 0.053 (0.046 to 0.060) | 0.043 (0.037 to 0.049) | 0.022 | 0.089 | 2.80 | 0.86 |
| ALS + popularity penalty | 0.162 (0.150 to 0.175) | 0.153 (0.139 to 0.167) | 0.085 | 0.376 | 2.44 | 0.91 |
<!-- END ranking_b -->
