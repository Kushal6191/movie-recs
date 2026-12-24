<!-- BEGIN summary -->
| Protocol | Ratings train / val / test | Catalog at test | Scored test users | Cold / sparse / established | Relevant test ratings off catalog |
| :--- | :--- | ---: | ---: | ---: | ---: |
| A: chronological 60/10/30 (primary) | 60,000 / 10,001 / 29,999 | 1,573 | 390 | 269 / 7 / 114 | 1.7% |
| A': chronological 70/10/20 (sensitivity) | 70,001 / 10,002 / 19,997 | 1,616 | 287 | 192 / 5 / 90 | 0.8% |
| B: per-user temporal holdout (secondary) | 70,012 / 9,988 / 20,000 | 1,611 | 905 | 0 / 103 / 802 | 0.2% |
<!-- END summary -->

<!-- BEGIN ranking_a -->
| Model | NDCG@10 (95% CI) | Recall@10 (95% CI) | MAP@10 | Coverage@10 | Novelty (bits) | Head share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Random | 0.027 (0.021 to 0.034) | 0.007 (0.004 to 0.010) | 0.009 | 0.904 | 5.32 | 0.19 |
| Popularity | 0.262 (0.240 to 0.285) | 0.084 (0.075 to 0.094) | 0.150 | 0.045 | 1.03 | 1.00 |
| Item mean rating | 0.261 (0.237 to 0.284) | 0.102 (0.088 to 0.117) | 0.148 | 0.032 | 1.43 | 0.93 |
| Item-kNN | 0.266 (0.242 to 0.290) | 0.083 (0.074 to 0.091) | 0.155 | 0.142 | 1.22 | 0.99 |
| PureSVD | 0.272 (0.249 to 0.296) | 0.094 (0.084 to 0.104) | 0.158 | 0.177 | 1.23 | 0.99 |
| Implicit ALS | 0.276 (0.253 to 0.300) | 0.096 (0.087 to 0.108) | 0.162 | 0.167 | 1.22 | 0.99 |
| EASE | 0.272 (0.248 to 0.296) | 0.093 (0.083 to 0.103) | 0.159 | 0.151 | 1.20 | 0.99 |
| Biased MF (ratings) | 0.262 (0.239 to 0.286) | 0.100 (0.087 to 0.114) | 0.149 | 0.033 | 1.38 | 0.95 |
| ALS + popularity penalty | 0.247 (0.224 to 0.269) | 0.078 (0.070 to 0.088) | 0.140 | 0.370 | 1.67 | 0.83 |
| Demographic popularity | 0.283 (0.259 to 0.307) | 0.089 (0.079 to 0.099) | 0.171 | 0.074 | 1.14 | 1.00 |
| ALS + demographic cold start | 0.292 (0.267 to 0.316) | 0.099 (0.088 to 0.110) | 0.179 | 0.167 | 1.30 | 0.99 |
<!-- END ranking_a -->

<!-- BEGIN segments_a -->
| Model | Cold (n=269) | Sparse (n=7) | Established (n=114) |
| :--- | ---: | ---: | ---: |
| Popularity | 0.315 (0.290 to 0.344) | 0.159 (0.054 to 0.268) | 0.143 (0.107 to 0.185) |
| Item mean rating | 0.315 (0.290 to 0.344) | 0.071 (0.019 to 0.129) | 0.143 (0.111 to 0.180) |
| Item-kNN | 0.315 (0.290 to 0.344) | 0.152 (0.029 to 0.302) | 0.157 (0.113 to 0.208) |
| PureSVD | 0.315 (0.290 to 0.344) | 0.168 (0.068 to 0.265) | 0.176 (0.135 to 0.224) |
| Implicit ALS | 0.315 (0.290 to 0.344) | 0.159 (0.055 to 0.270) | 0.189 (0.143 to 0.242) |
| EASE | 0.315 (0.290 to 0.344) | 0.167 (0.059 to 0.285) | 0.176 (0.132 to 0.225) |
| Biased MF (ratings) | 0.315 (0.290 to 0.344) | 0.087 (0.020 to 0.169) | 0.148 (0.115 to 0.188) |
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
| B | T1 | all | Implicit ALS vs Item-kNN | 905 | 0.150 / 0.156 | -3.6% (-9.2% to +2.5%) | -0.031 to -0.011 | not met |
| B | T2 | warm | Implicit ALS vs Item-kNN | 905 | 0.150 / 0.156 | -3.6% (-9.0% to +2.1%) | -0.031 to -0.012 | not met |
| B | T3 | all | PureSVD vs Item-kNN | 905 | 0.161 / 0.156 | +3.2% (-2.2% to +9.3%) | -0.019 to -0.001 | not met |
<!-- END targets -->

<!-- BEGIN rmse_a -->
| Model | All test ratings | Cold users | Warm users |
| :--- | ---: | ---: | ---: |
| Global mean | 1.122 (1.090 to 1.157) | 1.116 (1.081 to 1.155) | 1.159 (1.102 to 1.214) |
| Item mean | 1.041 (1.010 to 1.072) | 1.038 (1.002 to 1.074) | 1.061 (0.995 to 1.129) |
| User mean | 1.126 (1.092 to 1.161) | 1.116 (1.081 to 1.155) | 1.184 (1.103 to 1.261) |
| Damped user + item bias | 1.027 (0.995 to 1.061) | 1.028 (0.993 to 1.066) | 1.017 (0.955 to 1.082) |
| Biased matrix factorization | 1.027 (0.995 to 1.061) | 1.028 (0.993 to 1.066) | 1.017 (0.955 to 1.082) |
<!-- END rmse_a -->

<!-- BEGIN tiers_a -->
| Model | Head items | Mid items | Tail items |
| :--- | ---: | ---: | ---: |
| Popularity | 0.088 (0.082 to 0.095) | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) |
| Item-kNN | 0.089 (0.082 to 0.097) | 0.001 (0.000 to 0.002) | 0.000 (0.000 to 0.000) |
| Implicit ALS | 0.091 (0.084 to 0.100) | 0.001 (0.000 to 0.003) | 0.000 (0.000 to 0.000) |
| EASE | 0.090 (0.083 to 0.098) | 0.001 (0.000 to 0.002) | 0.000 (0.000 to 0.000) |
| ALS + popularity penalty | 0.081 (0.074 to 0.088) | 0.007 (0.004 to 0.011) | 0.001 (0.000 to 0.003) |
<!-- END tiers_a -->

<!-- BEGIN ranking_b -->
| Model | NDCG@10 (95% CI) | Recall@10 (95% CI) | MAP@10 | Coverage@10 | Novelty (bits) | Head share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Random | 0.008 (0.006 to 0.010) | 0.007 (0.005 to 0.010) | 0.003 | 0.996 | 5.88 | 0.17 |
| Popularity | 0.092 (0.082 to 0.101) | 0.073 (0.065 to 0.081) | 0.043 | 0.045 | 1.30 | 1.00 |
| Item mean rating | 0.066 (0.058 to 0.074) | 0.050 (0.043 to 0.056) | 0.029 | 0.040 | 2.14 | 0.99 |
| Item-kNN | 0.156 (0.144 to 0.169) | 0.139 (0.126 to 0.152) | 0.082 | 0.166 | 1.90 | 1.00 |
| PureSVD | 0.161 (0.148 to 0.173) | 0.139 (0.127 to 0.151) | 0.085 | 0.271 | 2.14 | 0.97 |
| Implicit ALS | 0.150 (0.139 to 0.162) | 0.139 (0.126 to 0.151) | 0.076 | 0.361 | 2.31 | 0.92 |
| EASE | 0.162 (0.149 to 0.175) | 0.141 (0.129 to 0.154) | 0.086 | 0.223 | 1.95 | 0.99 |
| Biased MF (ratings) | 0.049 (0.043 to 0.056) | 0.043 (0.037 to 0.049) | 0.020 | 0.037 | 2.46 | 0.88 |
| ALS + popularity penalty | 0.142 (0.132 to 0.153) | 0.136 (0.124 to 0.149) | 0.069 | 0.438 | 2.57 | 0.85 |
<!-- END ranking_b -->
