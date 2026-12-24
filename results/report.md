# Generated results report

Everything below is written by `python run.py`; do not edit by hand.

## Splits

| Protocol | Ratings train / val / test | Catalog at test | Scored test users | Cold / sparse / established | Relevant test ratings off catalog |
| :--- | :--- | ---: | ---: | ---: | ---: |
| A: chronological 60/10/30 (primary) | 60,000 / 10,001 / 29,999 | 1,573 | 390 | 269 / 7 / 114 | 1.7% |
| A': chronological 70/10/20 (sensitivity) | 70,001 / 10,002 / 19,997 | 1,616 | 287 | 192 / 5 / 90 | 0.8% |
| B: per-user holdout, randomised timestamp ties (secondary) | 70,012 / 9,988 / 20,000 | 1,613 | 909 | 0 / 104 / 805 | 0.2% |

## Settings chosen on validation

**A: chronological 60/10/30 (primary)**: better baseline on validation = Popularity; popularity penalty beta = 0.2; demographic shrinkage = 500.

| Model | Chosen parameters | Validation NDCG@10 |
| :--- | :--- | ---: |
| Item mean rating | {'damping': 200} | 0.1884 |
| Item-kNN | {'k': 400, 'shrinkage': 50} | 0.2228 |
| PureSVD | {'factors': 10} | 0.2220 |
| Implicit ALS | {'factors': 16, 'reg': 50, 'alpha': 5} | 0.2252 |
| EASE | {'reg': 500} | 0.2270 |
| Biased MF (NDCG-selected) | {'factors': 32, 'reg': 0.1} | 0.1458 |

**A': chronological 70/10/20 (sensitivity)**: better baseline on validation = Item-kNN; popularity penalty beta = 0.0; demographic shrinkage = 2000.

| Model | Chosen parameters | Validation NDCG@10 |
| :--- | :--- | ---: |
| Item mean rating | {'damping': 100} | 0.2134 |
| Item-kNN | {'k': 20, 'shrinkage': 0} | 0.2125 |
| PureSVD | {'factors': 10} | 0.2193 |
| Implicit ALS | {'factors': 32, 'reg': 10, 'alpha': 5} | 0.2309 |
| EASE | {'reg': 500} | 0.2213 |
| Biased MF (NDCG-selected) | {'factors': 16, 'reg': 0.2} | 0.1717 |

**B: per-user holdout, randomised timestamp ties (secondary)**: better baseline on validation = Item-kNN; popularity penalty beta = 0.1; demographic shrinkage = None.

| Model | Chosen parameters | Validation NDCG@10 |
| :--- | :--- | ---: |
| Item mean rating | {'damping': 200} | 0.0521 |
| Item-kNN | {'k': 400, 'shrinkage': 0} | 0.1263 |
| PureSVD | {'factors': 20} | 0.1190 |
| Implicit ALS | {'factors': 64, 'reg': 10, 'alpha': 1} | 0.1208 |
| EASE | {'reg': 500} | 0.1198 |
| Biased MF (NDCG-selected) | {'factors': 16, 'reg': 0.2} | 0.0304 |

## Success criteria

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

## A: chronological 60/10/30 (primary)

### Who is evaluated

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

### Ranking, all scored users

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

### Segments by history size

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

### Serving policies

| Policy (NDCG@10, change vs popularity with 95% CI) | All scored users | Cold users | Users with history |
| :--- | ---: | ---: | ---: |
| Global popularity for everyone | 0.262 | 0.315 | 0.144 |
| ALS for users with history, popularity for cold users | 0.276 (+5.1%; +1.4% to +9.2%) | 0.315 (+0.0%; +0.0% to +0.0%) | 0.187 (+30.0%; +7.4% to +57.2%) |
| Popularity for users with history, demographic popularity for cold users | 0.278 (+6.0%; +2.3% to +9.9%) | 0.338 (+7.3%; +3.0% to +12.1%) | 0.144 (+0.0%; +0.0% to +0.0%) |
| ALS for users with history, demographic popularity for cold users | 0.292 (+11.1%; +5.8% to +16.9%) | 0.338 (+7.3%; +3.0% to +12.1%) | 0.187 (+30.0%; +7.4% to +57.2%) |
| As above, but age and gender missing for a random half of the users | 0.282 (+7.4%; +2.5% to +12.7%) | 0.324 (+2.7%; -0.7% to +6.6%) | 0.187 (+30.0%; +7.4% to +57.2%) |

### Paired NDCG@10 differences, all scored users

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

### Popularity penalty by user segment

| Users | n | NDCG@10 ALS | NDCG@10 penalised | Change (95% CI) | Novelty bits ALS / penalised | Coverage@10 ALS / penalised |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| all | 390 | 0.276 | 0.268 | -2.7% (-5.0% to -0.5%) | 1.22 / 1.38 | 0.170 / 0.276 |
| cold | 269 | 0.315 | 0.315 | +0.0% (+0.0% to +0.0%) | 0.94 / 0.94 | 0.006 / 0.006 |
| warm | 121 | 0.187 | 0.163 | -12.9% (-22.5% to -2.3%) | 1.84 / 2.36 | 0.170 / 0.276 |
| sparse | 7 | 0.159 | 0.148 | -7.1% (-14.3% to +0.0%) | 1.93 / 2.39 | 0.024 / 0.025 |
| established | 114 | 0.189 | 0.164 | -13.2% (-23.7% to -2.2%) | 1.83 / 2.35 | 0.167 / 0.271 |

### Evaluation sensitivity

| Evaluation variant | n | Popularity | Item-kNN | EASE | Implicit ALS | ALS + demographic cold start |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| main (eligible positives) | 390 | 0.262 (0.240 to 0.286) | 0.265 (0.241 to 0.289) | 0.272 (0.248 to 0.296) | 0.276 (0.252 to 0.300) | 0.292 (0.267 to 0.317) |
| positives on mid and tail items only | 366 | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) | 0.001 (0.000 to 0.002) | 0.001 (0.000 to 0.003) | 0.001 (0.000 to 0.003) |
| off-catalog positives counted as unreachable | 393 | 0.260 (0.236 to 0.284) | 0.262 (0.238 to 0.287) | 0.269 (0.245 to 0.294) | 0.273 (0.248 to 0.298) | 0.289 (0.264 to 0.315) |
| 1-2 eligible positives | 27 | 0.031 (0.000 to 0.086) | 0.007 (0.000 to 0.021) | 0.051 (0.000 to 0.140) | 0.059 (0.000 to 0.147) | 0.059 (0.000 to 0.147) |
| 3-9 eligible positives | 69 | 0.074 (0.048 to 0.103) | 0.068 (0.044 to 0.096) | 0.102 (0.073 to 0.133) | 0.104 (0.074 to 0.136) | 0.107 (0.077 to 0.141) |
| 10+ eligible positives | 294 | 0.328 (0.303 to 0.354) | 0.335 (0.308 to 0.362) | 0.332 (0.306 to 0.360) | 0.336 (0.310 to 0.363) | 0.356 (0.329 to 0.384) |

### Hit rate@10 by item tier

| Model | Head items | Mid items | Tail items |
| :--- | ---: | ---: | ---: |
| Popularity | 0.088 (0.081 to 0.095) | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) |
| Item-kNN | 0.090 (0.082 to 0.098) | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) |
| Implicit ALS | 0.091 (0.083 to 0.099) | 0.001 (0.000 to 0.003) | 0.000 (0.000 to 0.000) |
| EASE | 0.090 (0.082 to 0.098) | 0.001 (0.000 to 0.002) | 0.000 (0.000 to 0.000) |
| ALS + popularity penalty | 0.088 (0.081 to 0.096) | 0.003 (0.000 to 0.005) | 0.000 (0.000 to 0.000) |

### RMSE

| Model | All test ratings | Cold users | Warm users |
| :--- | ---: | ---: | ---: |
| Global mean | 1.122 (1.090 to 1.156) | 1.116 (1.079 to 1.154) | 1.159 (1.100 to 1.219) |
| Item mean | 1.041 (1.010 to 1.073) | 1.038 (1.004 to 1.075) | 1.061 (0.993 to 1.130) |
| User mean | 1.126 (1.093 to 1.161) | 1.116 (1.079 to 1.154) | 1.184 (1.102 to 1.262) |
| Damped user + item bias | 1.027 (0.995 to 1.060) | 1.028 (0.993 to 1.067) | 1.017 (0.954 to 1.083) |
| Biased matrix factorization | 1.024 (0.992 to 1.058) | 1.028 (0.993 to 1.067) | 1.000 (0.936 to 1.068) |

| Paired RMSE comparison (all test ratings) | RMSE (a / b) | Difference (95% CI) | Ordering |
| :--- | ---: | ---: | :--- |
| Damped bias model minus Item mean | 1.027 / 1.041 | -0.014 (-0.023 to -0.006) | resolved |
| Biased MF minus Damped bias model | 1.024 / 1.027 | -0.002 (-0.004 to -0.001) | resolved |
| Biased MF minus Item mean | 1.024 / 1.041 | -0.017 (-0.025 to -0.009) | resolved |

## A': chronological 70/10/20 (sensitivity)

### Who is evaluated

| Stage | All | Cold | Sparse | Established |
| :--- | ---: | ---: | ---: | ---: |
| users: users with any held-out rating | 301 | 192 | 5 | 104 |
| users: ... with at least one positive (rating 4 or 5) | 290 | 192 | 5 | 93 |
| users: ... with at least one eligible positive (item in catalog): scored | 287 | 192 | 5 | 90 |
| users: ... positives all off catalog: not scored | 3 | 0 | 0 | 3 |
| users: ... no positive at all: not scored | 11 | 0 | 0 | 11 |
| ratings: held-out ratings | 19,997 | 17,048 | 197 | 2,752 |
| ratings: positive held-out ratings | 11,303 | 9,691 | 103 | 1,509 |
| ratings: positives on off-catalog items (unreachable) | 95 | 54 | 1 | 40 |

### Ranking, all scored users

| Model | NDCG@10 (95% CI) | Recall@10 (95% CI) | MAP@10 | Coverage@10 | Novelty (bits) | Head share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Random | 0.025 (0.019 to 0.032) | 0.006 (0.004 to 0.007) | 0.008 | 0.838 | 5.37 | 0.19 |
| Popularity | 0.257 (0.230 to 0.284) | 0.087 (0.075 to 0.101) | 0.147 | 0.047 | 1.04 | 1.00 |
| Item mean rating | 0.242 (0.212 to 0.272) | 0.072 (0.061 to 0.084) | 0.149 | 0.035 | 1.59 | 1.00 |
| Item-kNN | 0.242 (0.214 to 0.269) | 0.075 (0.065 to 0.084) | 0.138 | 0.175 | 1.30 | 0.98 |
| PureSVD | 0.259 (0.231 to 0.286) | 0.087 (0.076 to 0.100) | 0.149 | 0.174 | 1.26 | 0.99 |
| Implicit ALS | 0.256 (0.228 to 0.284) | 0.086 (0.074 to 0.099) | 0.149 | 0.258 | 1.41 | 0.94 |
| EASE | 0.260 (0.232 to 0.288) | 0.091 (0.079 to 0.106) | 0.152 | 0.157 | 1.23 | 0.99 |
| Biased MF (ratings) | 0.180 (0.156 to 0.205) | 0.061 (0.050 to 0.074) | 0.096 | 0.137 | 2.26 | 0.90 |
| Biased MF (NDCG-selected) | 0.181 (0.158 to 0.206) | 0.071 (0.058 to 0.088) | 0.095 | 0.042 | 2.11 | 0.96 |
| ALS + popularity penalty | 0.256 (0.228 to 0.284) | 0.086 (0.074 to 0.099) | 0.149 | 0.258 | 1.41 | 0.94 |
| Demographic popularity | 0.286 (0.257 to 0.315) | 0.094 (0.080 to 0.110) | 0.176 | 0.066 | 1.10 | 1.00 |
| Popularity + demographic cold start | 0.278 (0.249 to 0.306) | 0.090 (0.077 to 0.104) | 0.167 | 0.047 | 1.08 | 1.00 |
| ALS + demographic cold start | 0.277 (0.247 to 0.306) | 0.089 (0.076 to 0.102) | 0.170 | 0.259 | 1.44 | 0.94 |
| ALS + demographic (50% missing) | 0.267 (0.239 to 0.296) | 0.088 (0.076 to 0.101) | 0.158 | 0.259 | 1.43 | 0.94 |

### Segments by history size

| Model | Cold (n=192) | Sparse (n=5) | Established (n=90) |
| :--- | ---: | ---: | ---: |
| Popularity | 0.315 (0.283 to 0.348) | 0.150 (0.046 to 0.301) | 0.138 (0.097 to 0.183) |
| Item mean rating | 0.295 (0.257 to 0.335) | 0.132 (0.028 to 0.236) | 0.134 (0.092 to 0.181) |
| Item-kNN | 0.315 (0.283 to 0.348) | 0.200 (0.061 to 0.339) | 0.087 (0.053 to 0.125) |
| PureSVD | 0.315 (0.283 to 0.348) | 0.298 (0.227 to 0.368) | 0.136 (0.091 to 0.184) |
| Implicit ALS | 0.315 (0.283 to 0.348) | 0.187 (0.034 to 0.341) | 0.133 (0.089 to 0.183) |
| EASE | 0.315 (0.283 to 0.348) | 0.227 (0.072 to 0.381) | 0.143 (0.096 to 0.194) |
| Biased MF (ratings) | 0.216 (0.186 to 0.247) | 0.045 (0.013 to 0.077) | 0.111 (0.071 to 0.155) |
| Biased MF (NDCG-selected) | 0.216 (0.186 to 0.247) | 0.072 (0.015 to 0.138) | 0.114 (0.079 to 0.153) |
| ALS + popularity penalty | 0.315 (0.283 to 0.348) | 0.187 (0.034 to 0.341) | 0.133 (0.089 to 0.183) |
| Demographic popularity | 0.346 (0.313 to 0.380) | 0.224 (0.085 to 0.334) | 0.161 (0.112 to 0.214) |
| Popularity + demographic cold start | 0.346 (0.313 to 0.380) | 0.150 (0.046 to 0.301) | 0.138 (0.097 to 0.183) |
| ALS + demographic cold start | 0.346 (0.313 to 0.380) | 0.187 (0.034 to 0.341) | 0.133 (0.089 to 0.183) |
| ALS + demographic (50% missing) | 0.332 (0.300 to 0.365) | 0.187 (0.034 to 0.341) | 0.133 (0.089 to 0.183) |

### Serving policies

| Policy (NDCG@10, change vs popularity with 95% CI) | All scored users | Cold users | Users with history |
| :--- | ---: | ---: | ---: |
| Global popularity for everyone | 0.257 | 0.315 | 0.139 |
| ALS for users with history, popularity for cold users | 0.256 (-0.3%; -5.6% to +5.0%) | 0.315 (+0.0%; +0.0% to +0.0%) | 0.136 (-1.9%; -29.0% to +30.6%) |
| Popularity for users with history, demographic popularity for cold users | 0.278 (+8.1%; +4.2% to +12.2%) | 0.346 (+9.8%; +5.1% to +14.8%) | 0.139 (+0.0%; +0.0% to +0.0%) |
| ALS for users with history, demographic popularity for cold users | 0.277 (+7.7%; +1.0% to +14.5%) | 0.346 (+9.8%; +5.1% to +14.8%) | 0.136 (-1.9%; -29.0% to +30.6%) |
| As above, but age and gender missing for a random half of the users | 0.267 (+4.1%; -2.0% to +10.5%) | 0.332 (+5.4%; +1.9% to +9.4%) | 0.136 (-1.9%; -29.0% to +30.6%) |

### Paired NDCG@10 differences, all scored users

| Paired comparison | NDCG@10 (a / b) | Difference (95% CI) | Ordering |
| :--- | ---: | ---: | :--- |
| Implicit ALS minus Item-kNN | 0.256 / 0.242 | 0.014 (0.005 to 0.026) | resolved |
| Implicit ALS minus PureSVD | 0.256 / 0.259 | -0.003 (-0.011 to 0.006) | unresolved |
| Implicit ALS minus EASE | 0.256 / 0.260 | -0.004 (-0.012 to 0.004) | unresolved |
| Implicit ALS minus Popularity | 0.256 / 0.257 | -0.001 (-0.015 to 0.013) | unresolved |
| Implicit ALS minus Biased MF (NDCG-selected) | 0.256 / 0.181 | 0.075 (0.049 to 0.100) | resolved |
| Popularity + demographic cold start minus Popularity | 0.278 / 0.257 | 0.021 (0.011 to 0.031) | resolved |
| Popularity + demographic cold start minus Implicit ALS | 0.278 / 0.256 | 0.022 (0.005 to 0.039) | resolved |
| ALS + demographic cold start minus Popularity | 0.277 / 0.257 | 0.020 (0.003 to 0.036) | resolved |
| ALS + demographic cold start minus Popularity + demographic cold start | 0.277 / 0.278 | -0.001 (-0.015 to 0.013) | unresolved |
| ALS + demographic cold start minus Implicit ALS | 0.277 / 0.256 | 0.021 (0.011 to 0.031) | resolved |
| ALS + demographic (50% missing) minus ALS + demographic cold start | 0.267 / 0.277 | -0.009 (-0.017 to -0.002) | resolved |
| ALS + demographic (50% missing) minus Popularity | 0.267 / 0.257 | 0.011 (-0.005 to 0.026) | unresolved |

### Popularity penalty by user segment

| Users | n | NDCG@10 ALS | NDCG@10 penalised | Change (95% CI) | Novelty bits ALS / penalised | Coverage@10 ALS / penalised |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| all | 287 | 0.256 | 0.256 | +0.0% (+0.0% to +0.0%) | 1.41 / 1.41 | 0.258 / 0.258 |
| cold | 192 | 0.315 | 0.315 | +0.0% (+0.0% to +0.0%) | 0.94 / 0.94 | 0.006 / 0.006 |
| warm | 95 | 0.136 | 0.136 | +0.0% (+0.0% to +0.0%) | 2.35 / 2.35 | 0.258 / 0.258 |
| sparse | 5 | 0.187 | 0.187 | +0.0% (+0.0% to +0.0%) | 2.55 / 2.55 | 0.024 / 0.024 |
| established | 90 | 0.133 | 0.133 | +0.0% (+0.0% to +0.0%) | 2.34 / 2.34 | 0.252 / 0.252 |

### Evaluation sensitivity

| Evaluation variant | n | Popularity | Item-kNN | EASE | Implicit ALS | ALS + demographic cold start |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| main (eligible positives) | 287 | 0.257 (0.230 to 0.284) | 0.242 (0.214 to 0.269) | 0.260 (0.232 to 0.288) | 0.256 (0.228 to 0.284) | 0.277 (0.247 to 0.306) |
| positives on mid and tail items only | 265 | 0.000 (0.000 to 0.000) | 0.002 (0.000 to 0.004) | 0.001 (0.000 to 0.002) | 0.003 (0.000 to 0.006) | 0.003 (0.000 to 0.006) |
| off-catalog positives counted as unreachable | 290 | 0.254 (0.227 to 0.281) | 0.239 (0.212 to 0.267) | 0.256 (0.228 to 0.285) | 0.253 (0.226 to 0.281) | 0.274 (0.245 to 0.303) |
| 1-2 eligible positives | 28 | 0.045 (0.000 to 0.113) | 0.020 (0.000 to 0.054) | 0.076 (0.007 to 0.172) | 0.057 (0.007 to 0.142) | 0.057 (0.007 to 0.142) |
| 3-9 eligible positives | 46 | 0.083 (0.049 to 0.125) | 0.046 (0.025 to 0.070) | 0.071 (0.046 to 0.096) | 0.056 (0.032 to 0.082) | 0.060 (0.034 to 0.088) |
| 10+ eligible positives | 213 | 0.322 (0.292 to 0.353) | 0.313 (0.282 to 0.344) | 0.325 (0.293 to 0.357) | 0.326 (0.295 to 0.357) | 0.352 (0.320 to 0.385) |

### Hit rate@10 by item tier

| Model | Head items | Mid items | Tail items |
| :--- | ---: | ---: | ---: |
| Popularity | 0.090 (0.082 to 0.099) | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) |
| Item-kNN | 0.085 (0.077 to 0.095) | 0.001 (0.000 to 0.003) | 0.000 (0.000 to 0.000) |
| Implicit ALS | 0.089 (0.081 to 0.099) | 0.002 (0.000 to 0.003) | 0.000 (0.000 to 0.000) |
| EASE | 0.091 (0.082 to 0.101) | 0.001 (0.000 to 0.002) | 0.000 (0.000 to 0.000) |
| ALS + popularity penalty | 0.089 (0.081 to 0.099) | 0.002 (0.000 to 0.003) | 0.000 (0.000 to 0.000) |

### RMSE

| Model | All test ratings | Cold users | Warm users |
| :--- | ---: | ---: | ---: |
| Global mean | 1.119 (1.085 to 1.156) | 1.117 (1.079 to 1.157) | 1.133 (1.058 to 1.215) |
| Item mean | 1.037 (1.001 to 1.075) | 1.036 (0.997 to 1.078) | 1.040 (0.968 to 1.117) |
| User mean | 1.126 (1.089 to 1.165) | 1.117 (1.079 to 1.157) | 1.178 (1.065 to 1.292) |
| Damped user + item bias | 1.025 (0.989 to 1.064) | 1.029 (0.990 to 1.071) | 1.003 (0.928 to 1.088) |
| Biased matrix factorization | 1.022 (0.986 to 1.061) | 1.029 (0.990 to 1.071) | 0.984 (0.911 to 1.067) |

| Paired RMSE comparison (all test ratings) | RMSE (a / b) | Difference (95% CI) | Ordering |
| :--- | ---: | ---: | :--- |
| Damped bias model minus Item mean | 1.025 / 1.037 | -0.012 (-0.021 to -0.003) | resolved |
| Biased MF minus Damped bias model | 1.022 / 1.025 | -0.003 (-0.005 to -0.000) | resolved |
| Biased MF minus Item mean | 1.022 / 1.037 | -0.014 (-0.024 to -0.006) | resolved |

## B: per-user holdout, randomised timestamp ties (secondary)

### Who is evaluated

| Stage | All | Cold | Sparse | Established |
| :--- | ---: | ---: | ---: | ---: |
| users: users with any held-out rating | 943 | 0 | 121 | 822 |
| users: ... with at least one positive (rating 4 or 5) | 910 | 0 | 104 | 806 |
| users: ... with at least one eligible positive (item in catalog): scored | 909 | 0 | 104 | 805 |
| users: ... positives all off catalog: not scored | 1 | 0 | 0 | 1 |
| users: ... no positive at all: not scored | 33 | 0 | 17 | 16 |
| ratings: held-out ratings | 20,000 | 0 | 526 | 19,474 |
| ratings: positive held-out ratings | 9,569 | 0 | 294 | 9,275 |
| ratings: positives on off-catalog items (unreachable) | 17 | 0 | 0 | 17 |

### Ranking, all scored users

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

### Segments by history size

| Model | Cold (n=0) | Sparse (n=104) | Established (n=805) |
| :--- | ---: | ---: | ---: |
| Popularity | n/a | 0.067 (0.040 to 0.099) | 0.101 (0.090 to 0.111) |
| Item mean rating | n/a | 0.049 (0.024 to 0.079) | 0.088 (0.078 to 0.098) |
| Item-kNN | n/a | 0.126 (0.093 to 0.162) | 0.168 (0.155 to 0.182) |
| PureSVD | n/a | 0.133 (0.098 to 0.171) | 0.178 (0.164 to 0.192) |
| Implicit ALS | n/a | 0.130 (0.097 to 0.166) | 0.173 (0.160 to 0.186) |
| EASE | n/a | 0.135 (0.100 to 0.172) | 0.175 (0.161 to 0.189) |
| Biased MF (ratings) | n/a | 0.034 (0.013 to 0.060) | 0.055 (0.048 to 0.062) |
| Biased MF (NDCG-selected) | n/a | 0.034 (0.013 to 0.060) | 0.055 (0.048 to 0.062) |
| ALS + popularity penalty | n/a | 0.126 (0.093 to 0.160) | 0.167 (0.154 to 0.180) |

### Serving policies

| Policy (NDCG@10, change vs popularity with 95% CI) | All scored users | Cold users | Users with history |
| :--- | ---: | ---: | ---: |
| Global popularity for everyone | 0.097 | n/a | 0.097 |
| ALS for users with history, popularity for cold users | 0.168 (+73.5%; +56.0% to +93.3%) | n/a | 0.168 (+73.5%; +56.0% to +93.3%) |
| Popularity for users with history, demographic popularity for cold users | n/a | n/a | n/a |
| ALS for users with history, demographic popularity for cold users | n/a | n/a | n/a |
| As above, but age and gender missing for a random half of the users | n/a | n/a | n/a |

### Paired NDCG@10 differences, all scored users

| Paired comparison | NDCG@10 (a / b) | Difference (95% CI) | Ordering |
| :--- | ---: | ---: | :--- |
| Implicit ALS minus Item-kNN | 0.168 / 0.163 | 0.005 (-0.004 to 0.014) | unresolved |
| Implicit ALS minus PureSVD | 0.168 / 0.172 | -0.005 (-0.012 to 0.003) | unresolved |
| Implicit ALS minus EASE | 0.168 / 0.170 | -0.002 (-0.010 to 0.005) | unresolved |
| Implicit ALS minus Popularity | 0.168 / 0.097 | 0.071 (0.058 to 0.085) | resolved |
| Implicit ALS minus Biased MF (NDCG-selected) | 0.168 / 0.052 | 0.116 (0.102 to 0.129) | resolved |

### Popularity penalty by user segment

| Users | n | NDCG@10 ALS | NDCG@10 penalised | Change (95% CI) | Novelty bits ALS / penalised | Coverage@10 ALS / penalised |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| all | 909 | 0.168 | 0.162 | -3.5% (-5.4% to -1.6%) | 2.28 / 2.44 | 0.330 / 0.379 |
| warm | 909 | 0.168 | 0.162 | -3.5% (-5.4% to -1.6%) | 2.28 / 2.44 | 0.330 / 0.379 |
| sparse | 104 | 0.130 | 0.126 | -3.4% (-11.5% to +5.1%) | 2.17 / 2.29 | 0.105 / 0.116 |
| established | 805 | 0.173 | 0.167 | -3.5% (-5.4% to -1.6%) | 2.30 / 2.47 | 0.329 / 0.378 |

### Evaluation sensitivity

| Evaluation variant | n | Popularity | Item-kNN | EASE | Implicit ALS |
| :--- | ---: | ---: | ---: | ---: | ---: |
| main (eligible positives) | 909 | 0.097 (0.087 to 0.107) | 0.163 (0.151 to 0.176) | 0.170 (0.157 to 0.184) | 0.168 (0.156 to 0.181) |
| positives on mid and tail items only | 723 | 0.000 (0.000 to 0.000) | 0.003 (0.001 to 0.005) | 0.003 (0.001 to 0.006) | 0.014 (0.010 to 0.018) |
| off-catalog positives counted as unreachable | 910 | 0.097 (0.087 to 0.107) | 0.163 (0.150 to 0.176) | 0.170 (0.157 to 0.183) | 0.168 (0.155 to 0.180) |
| 1-2 eligible positives | 127 | 0.037 (0.016 to 0.062) | 0.132 (0.095 to 0.169) | 0.129 (0.091 to 0.170) | 0.148 (0.109 to 0.189) |
| 3-9 eligible positives | 404 | 0.076 (0.063 to 0.090) | 0.127 (0.110 to 0.144) | 0.132 (0.115 to 0.149) | 0.140 (0.123 to 0.158) |
| 10+ eligible positives | 378 | 0.139 (0.123 to 0.156) | 0.213 (0.192 to 0.233) | 0.224 (0.203 to 0.246) | 0.204 (0.185 to 0.223) |

### Hit rate@10 by item tier

| Model | Head items | Mid items | Tail items |
| :--- | ---: | ---: | ---: |
| Popularity | 0.120 (0.111 to 0.129) | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) |
| Item-kNN | 0.193 (0.182 to 0.205) | 0.004 (0.001 to 0.007) | 0.000 (0.000 to 0.000) |
| Implicit ALS | 0.181 (0.168 to 0.193) | 0.026 (0.020 to 0.033) | 0.000 (0.000 to 0.000) |
| EASE | 0.197 (0.184 to 0.210) | 0.005 (0.002 to 0.008) | 0.000 (0.000 to 0.000) |
| ALS + popularity penalty | 0.167 (0.155 to 0.180) | 0.038 (0.030 to 0.046) | 0.000 (0.000 to 0.000) |

### RMSE

| Model | All test ratings | Cold users | Warm users |
| :--- | ---: | ---: | ---: |
| Global mean | 1.211 (1.173 to 1.254) | n/a | 1.211 (1.173 to 1.254) |
| Item mean | 1.075 (1.043 to 1.113) | n/a | 1.075 (1.043 to 1.113) |
| User mean | 1.141 (1.115 to 1.167) | n/a | 1.141 (1.115 to 1.167) |
| Damped user + item bias | 1.000 (0.979 to 1.022) | n/a | 1.000 (0.979 to 1.022) |
| Biased matrix factorization | 0.985 (0.964 to 1.006) | n/a | 0.985 (0.964 to 1.006) |

| Paired RMSE comparison (all test ratings) | RMSE (a / b) | Difference (95% CI) | Ordering |
| :--- | ---: | ---: | :--- |
| Damped bias model minus Item mean | 1.000 / 1.075 | -0.074 (-0.109 to -0.048) | resolved |
| Biased MF minus Damped bias model | 0.985 / 1.000 | -0.015 (-0.018 to -0.013) | resolved |
| Biased MF minus Item mean | 0.985 / 1.075 | -0.089 (-0.125 to -0.062) | resolved |

## Forward chaining over the protocol A test period

| Prior ratings | User-windows / users | Popularity | Item-kNN | EASE | ALS | ALS + demographic | ALS vs popularity (95% CI) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 269 / 269 | 0.302 | 0.302 | 0.302 | 0.302 | 0.325 | +0.0% (+0.0% to +0.0%) |
| 1-5 | 2 / 2 | 0.314 | 0.000 | 0.000 | 0.000 | 0.000 | -100.0% (-100.0% to -100.0%) |
| 6-19 | 14 / 14 | 0.170 | 0.220 | 0.234 | 0.257 | 0.257 | +51.3% (-31.1% to +230.8%) |
| 20-49 | 42 / 33 | 0.159 | 0.194 | 0.197 | 0.202 | 0.202 | +27.4% (-8.6% to +97.2%) |
| 50+ | 222 / 130 | 0.090 | 0.098 | 0.130 | 0.130 | 0.130 | +44.0% (+12.5% to +82.3%) |
| all | 549 / 393 | 0.202 | 0.208 | 0.222 | 0.223 | 0.234 | +10.1% (+3.6% to +17.1%) |

### Windows

| Window | After | Until | Held-out ratings | Scored users |
| :--- | :--- | :--- | ---: | ---: |
| 1 | 1998-02-09 | 1998-02-23 | 5004 | 79 |
| 2 | 1998-02-23 | 1998-03-07 | 4998 | 99 |
| 3 | 1998-03-07 | 1998-03-27 | 4997 | 120 |
| 4 | 1998-03-27 | 1998-03-31 | 5000 | 87 |
| 5 | 1998-03-31 | 1998-04-04 | 5000 | 68 |
| 6 | 1998-04-04 | 1998-04-22 | 5000 | 96 |

## Protocol B robustness

| Split variant | Users | Popularity | Item-kNN | ALS | ALS vs kNN | ALS vs popularity |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| random ties, seed 2026 | 909 | 0.097 | 0.163 | 0.168 | +2.9% (-2.7% to +8.8%) | +73.5% (+56.0% to +93.3%) |
| random ties, seed 2027 | 908 | 0.097 | 0.166 | 0.169 | +1.5% (-3.9% to +7.3%) | +73.6% (+56.6% to +92.8%) |
| random ties, seed 2028 | 907 | 0.094 | 0.163 | 0.166 | +2.3% (-3.2% to +8.4%) | +76.4% (+58.9% to +96.1%) |
| random ties, seed 2029 | 906 | 0.098 | 0.167 | 0.171 | +2.4% (-3.2% to +8.4%) | +74.0% (+56.9% to +93.8%) |
| random ties, seed 2030 | 908 | 0.098 | 0.167 | 0.168 | +0.4% (-5.2% to +6.2%) | +71.7% (+54.4% to +91.5%) |
| random ties, seed 2031 | 908 | 0.096 | 0.166 | 0.167 | +0.6% (-4.8% to +6.6%) | +73.8% (+56.3% to +93.5%) |
| timestamp groups kept whole | 910 | 0.104 | 0.174 | 0.175 | +0.4% (-4.6% to +5.8%) | +68.6% (+52.8% to +86.6%) |

## ALS ablations (validation, protocol A)

| Variant | Setting | Val NDCG@10 | Coverage@10 | Change vs tuned (95% CI) |
| :--- | :--- | ---: | ---: | ---: |
| default | tuned (default) | 0.2252 | 0.150 | +0.0000 (+0.0000 to +0.0000) |
| factors | 8 | 0.2234 | 0.154 | -0.0019 (-0.0097 to +0.0077) |
| factors | 16 (default) | 0.2252 | 0.150 | +0.0000 (+0.0000 to +0.0000) |
| factors | 32 | 0.2244 | 0.154 | -0.0008 (-0.0037 to +0.0018) |
| factors | 64 | 0.2236 | 0.153 | -0.0017 (-0.0050 to +0.0013) |
| factors | 128 | 0.2228 | 0.152 | -0.0024 (-0.0060 to +0.0007) |
| reg | 0.1 | 0.2226 | 0.249 | -0.0026 (-0.0155 to +0.0093) |
| reg | 1 | 0.2233 | 0.249 | -0.0019 (-0.0140 to +0.0095) |
| reg | 10 | 0.2227 | 0.232 | -0.0026 (-0.0131 to +0.0072) |
| reg | 50 (default) | 0.2252 | 0.150 | +0.0000 (+0.0000 to +0.0000) |
| reg | 200 | 0.2199 | 0.048 | -0.0053 (-0.0226 to +0.0118) |
| alpha | 1 | 0.2209 | 0.082 | -0.0043 (-0.0183 to +0.0097) |
| alpha | 5 (default) | 0.2252 | 0.150 | +0.0000 (+0.0000 to +0.0000) |
| alpha | 20 | 0.2152 | 0.240 | -0.0101 (-0.0215 to +0.0004) |
| alpha | 60 | 0.2026 | 0.303 | -0.0226 (-0.0368 to -0.0095) |
| alpha | 200 | 0.1943 | 0.321 | -0.0309 (-0.0484 to -0.0137) |
| iterations | 1 | 0.2260 | 0.058 | +0.0008 (-0.0161 to +0.0178) |
| iterations | 3 | 0.2167 | 0.148 | -0.0085 (-0.0153 to -0.0022) |
| iterations | 5 | 0.2213 | 0.150 | -0.0040 (-0.0086 to +0.0004) |
| iterations | 15 (default) | 0.2252 | 0.150 | +0.0000 (+0.0000 to +0.0000) |
| iterations | 30 | 0.2258 | 0.151 | +0.0006 (-0.0020 to +0.0029) |
| weighting | rating/3 | 0.2282 | 0.165 | +0.0029 (-0.0012 to +0.0073) |
| training data | ratings >= 4 only | 0.2336 | 0.125 | +0.0083 (-0.0027 to +0.0203) |
| init seed | 11 | 0.2233 | 0.152 | -0.0020 (-0.0047 to +0.0004) |
| init seed | 12 | 0.2245 | 0.152 | -0.0007 (-0.0042 to +0.0026) |
| init seed | 13 | 0.2235 | 0.152 | -0.0018 (-0.0049 to +0.0009) |
| init seed | 14 | 0.2244 | 0.155 | -0.0008 (-0.0030 to +0.0013) |
