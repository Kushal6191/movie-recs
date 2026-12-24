# Generated results report

Everything below is written by `python run.py`; do not edit by hand.

## Splits

| Protocol | Ratings train / val / test | Catalog at test | Scored test users | Cold / sparse / established | Relevant test ratings off catalog |
| :--- | :--- | ---: | ---: | ---: | ---: |
| A: chronological 60/10/30 (primary) | 60,000 / 10,001 / 29,999 | 1,573 | 390 | 269 / 7 / 114 | 1.7% |
| A': chronological 70/10/20 (sensitivity) | 70,001 / 10,002 / 19,997 | 1,616 | 287 | 192 / 5 / 90 | 0.8% |
| B: per-user holdout by timestamp, ties random (secondary) | 70,012 / 9,988 / 20,000 | 1,613 | 909 | 0 / 104 / 805 | 0.2% |

## Settings chosen on validation

**A: chronological 60/10/30 (primary)**: better baseline on validation = Popularity; popularity penalty beta = 0.4; demographic shrinkage = 500.

| Model | Chosen parameters | Validation NDCG@10 |
| :--- | :--- | ---: |
| Item mean rating | {'damping': 200} | 0.2129 |
| Item-kNN | {'k': 400, 'shrinkage': 50} | 0.2228 |
| PureSVD | {'factors': 10} | 0.2220 |
| Implicit ALS | {'factors': 16, 'reg': 50, 'alpha': 5} | 0.2252 |
| EASE | {'reg': 500} | 0.2270 |

**A': chronological 70/10/20 (sensitivity)**: better baseline on validation = Item-kNN; popularity penalty beta = 0.2; demographic shrinkage = 2000.

| Model | Chosen parameters | Validation NDCG@10 |
| :--- | :--- | ---: |
| Item mean rating | {'damping': 200} | 0.2095 |
| Item-kNN | {'k': 20, 'shrinkage': 0} | 0.2125 |
| PureSVD | {'factors': 10} | 0.2193 |
| Implicit ALS | {'factors': 32, 'reg': 10, 'alpha': 5} | 0.2309 |
| EASE | {'reg': 500} | 0.2213 |

**B: per-user holdout by timestamp, ties random (secondary)**: better baseline on validation = Item-kNN; popularity penalty beta = 0.1; demographic shrinkage = None.

| Model | Chosen parameters | Validation NDCG@10 |
| :--- | :--- | ---: |
| Item mean rating | {'damping': 200} | 0.0521 |
| Item-kNN | {'k': 400, 'shrinkage': 0} | 0.1263 |
| PureSVD | {'factors': 20} | 0.1190 |
| Implicit ALS | {'factors': 64, 'reg': 10, 'alpha': 1} | 0.1208 |
| EASE | {'reg': 500} | 0.1198 |

## Success criteria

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

## Ranking, A: chronological 60/10/30 (primary), all scored users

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

### Segments by history size, A: chronological 60/10/30 (primary)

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

### Hit rate@10 by item tier, A: chronological 60/10/30 (primary)

| Model | Head items | Mid items | Tail items |
| :--- | ---: | ---: | ---: |
| Popularity | 0.088 (0.082 to 0.095) | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) |
| Item-kNN | 0.090 (0.083 to 0.097) | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) |
| Implicit ALS | 0.091 (0.084 to 0.100) | 0.001 (0.000 to 0.003) | 0.000 (0.000 to 0.000) |
| EASE | 0.090 (0.083 to 0.098) | 0.001 (0.000 to 0.002) | 0.000 (0.000 to 0.000) |
| ALS + popularity penalty | 0.081 (0.074 to 0.088) | 0.007 (0.004 to 0.011) | 0.001 (0.000 to 0.003) |

### RMSE, A: chronological 60/10/30 (primary)

| Model | All test ratings | Cold users | Warm users |
| :--- | ---: | ---: | ---: |
| Global mean | 1.122 (1.090 to 1.157) | 1.116 (1.081 to 1.155) | 1.159 (1.102 to 1.214) |
| Item mean | 1.041 (1.010 to 1.072) | 1.038 (1.002 to 1.074) | 1.061 (0.995 to 1.129) |
| User mean | 1.126 (1.092 to 1.161) | 1.116 (1.081 to 1.155) | 1.184 (1.103 to 1.261) |
| Damped user + item bias | 1.027 (0.995 to 1.061) | 1.028 (0.993 to 1.066) | 1.017 (0.955 to 1.082) |
| Biased matrix factorization | 1.024 (0.992 to 1.059) | 1.028 (0.993 to 1.066) | 1.000 (0.936 to 1.068) |

## Ranking, A': chronological 70/10/20 (sensitivity), all scored users

| Model | NDCG@10 (95% CI) | Recall@10 (95% CI) | MAP@10 | Coverage@10 | Novelty (bits) | Head share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Random | 0.025 (0.019 to 0.032) | 0.006 (0.004 to 0.007) | 0.008 | 0.824 | 5.37 | 0.19 |
| Popularity | 0.257 (0.231 to 0.284) | 0.087 (0.076 to 0.101) | 0.147 | 0.047 | 1.04 | 1.00 |
| Item mean rating | 0.256 (0.229 to 0.283) | 0.086 (0.075 to 0.099) | 0.147 | 0.040 | 1.22 | 1.00 |
| Item-kNN | 0.242 (0.215 to 0.269) | 0.075 (0.065 to 0.084) | 0.138 | 0.171 | 1.30 | 0.98 |
| PureSVD | 0.259 (0.232 to 0.286) | 0.087 (0.076 to 0.100) | 0.149 | 0.170 | 1.26 | 0.99 |
| Implicit ALS | 0.256 (0.229 to 0.285) | 0.086 (0.074 to 0.098) | 0.149 | 0.248 | 1.41 | 0.94 |
| EASE | 0.260 (0.233 to 0.289) | 0.091 (0.079 to 0.105) | 0.152 | 0.150 | 1.23 | 0.99 |
| Biased MF (ratings) | 0.246 (0.218 to 0.273) | 0.081 (0.068 to 0.094) | 0.141 | 0.134 | 1.61 | 0.90 |
| ALS + popularity penalty | 0.242 (0.214 to 0.269) | 0.075 (0.065 to 0.086) | 0.139 | 0.339 | 1.68 | 0.84 |
| Demographic popularity | 0.286 (0.257 to 0.314) | 0.094 (0.080 to 0.109) | 0.176 | 0.062 | 1.10 | 1.00 |
| ALS + demographic cold start | 0.277 (0.249 to 0.306) | 0.089 (0.076 to 0.102) | 0.170 | 0.249 | 1.44 | 0.94 |

### Segments by history size, A': chronological 70/10/20 (sensitivity)

| Model | Cold (n=192) | Sparse (n=5) | Established (n=90) |
| :--- | ---: | ---: | ---: |
| Popularity | 0.315 (0.284 to 0.347) | 0.150 (0.044 to 0.301) | 0.138 (0.098 to 0.186) |
| Item mean rating | 0.315 (0.284 to 0.347) | 0.137 (0.028 to 0.246) | 0.136 (0.094 to 0.182) |
| Item-kNN | 0.315 (0.284 to 0.347) | 0.200 (0.061 to 0.339) | 0.087 (0.052 to 0.128) |
| PureSVD | 0.315 (0.284 to 0.347) | 0.298 (0.227 to 0.368) | 0.136 (0.090 to 0.186) |
| Implicit ALS | 0.315 (0.284 to 0.347) | 0.187 (0.034 to 0.349) | 0.133 (0.089 to 0.186) |
| EASE | 0.315 (0.284 to 0.347) | 0.227 (0.072 to 0.381) | 0.143 (0.096 to 0.196) |
| Biased MF (ratings) | 0.315 (0.284 to 0.347) | 0.050 (0.013 to 0.087) | 0.108 (0.071 to 0.152) |
| ALS + popularity penalty | 0.315 (0.284 to 0.347) | 0.119 (0.000 to 0.294) | 0.091 (0.054 to 0.135) |
| Demographic popularity | 0.346 (0.313 to 0.378) | 0.224 (0.085 to 0.334) | 0.161 (0.113 to 0.216) |
| ALS + demographic cold start | 0.346 (0.313 to 0.378) | 0.187 (0.034 to 0.349) | 0.133 (0.089 to 0.186) |

### Hit rate@10 by item tier, A': chronological 70/10/20 (sensitivity)

| Model | Head items | Mid items | Tail items |
| :--- | ---: | ---: | ---: |
| Popularity | 0.090 (0.083 to 0.099) | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) |
| Item-kNN | 0.085 (0.078 to 0.095) | 0.001 (0.000 to 0.003) | 0.000 (0.000 to 0.000) |
| Implicit ALS | 0.089 (0.081 to 0.099) | 0.002 (0.000 to 0.003) | 0.000 (0.000 to 0.000) |
| EASE | 0.091 (0.082 to 0.101) | 0.001 (0.000 to 0.002) | 0.000 (0.000 to 0.000) |
| ALS + popularity penalty | 0.083 (0.076 to 0.093) | 0.005 (0.002 to 0.009) | 0.002 (0.000 to 0.007) |

### RMSE, A': chronological 70/10/20 (sensitivity)

| Model | All test ratings | Cold users | Warm users |
| :--- | ---: | ---: | ---: |
| Global mean | 1.119 (1.083 to 1.157) | 1.117 (1.078 to 1.156) | 1.133 (1.056 to 1.216) |
| Item mean | 1.037 (1.000 to 1.074) | 1.036 (0.995 to 1.079) | 1.040 (0.968 to 1.117) |
| User mean | 1.126 (1.088 to 1.165) | 1.117 (1.078 to 1.156) | 1.178 (1.063 to 1.291) |
| Damped user + item bias | 1.025 (0.988 to 1.063) | 1.029 (0.988 to 1.072) | 1.003 (0.928 to 1.091) |
| Biased matrix factorization | 1.022 (0.986 to 1.061) | 1.029 (0.988 to 1.072) | 0.984 (0.912 to 1.072) |

## Ranking, B: per-user holdout by timestamp, ties random (secondary), all scored users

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

### Segments by history size, B: per-user holdout by timestamp, ties random (secondary)

| Model | Cold (n=0) | Sparse (n=104) | Established (n=805) |
| :--- | ---: | ---: | ---: |
| Popularity | n/a | 0.067 (0.039 to 0.098) | 0.101 (0.090 to 0.112) |
| Item mean rating | n/a | 0.049 (0.025 to 0.077) | 0.088 (0.078 to 0.098) |
| Item-kNN | n/a | 0.126 (0.094 to 0.163) | 0.168 (0.154 to 0.182) |
| PureSVD | n/a | 0.133 (0.099 to 0.173) | 0.178 (0.163 to 0.192) |
| Implicit ALS | n/a | 0.130 (0.098 to 0.168) | 0.173 (0.158 to 0.186) |
| EASE | n/a | 0.135 (0.102 to 0.173) | 0.175 (0.160 to 0.189) |
| Biased MF (ratings) | n/a | 0.034 (0.014 to 0.059) | 0.055 (0.048 to 0.062) |
| ALS + popularity penalty | n/a | 0.126 (0.095 to 0.162) | 0.167 (0.153 to 0.180) |

### Hit rate@10 by item tier, B: per-user holdout by timestamp, ties random (secondary)

| Model | Head items | Mid items | Tail items |
| :--- | ---: | ---: | ---: |
| Popularity | 0.120 (0.111 to 0.129) | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) |
| Item-kNN | 0.193 (0.181 to 0.205) | 0.004 (0.001 to 0.007) | 0.000 (0.000 to 0.000) |
| Implicit ALS | 0.181 (0.168 to 0.193) | 0.026 (0.020 to 0.033) | 0.000 (0.000 to 0.000) |
| EASE | 0.197 (0.184 to 0.210) | 0.005 (0.002 to 0.008) | 0.000 (0.000 to 0.000) |
| ALS + popularity penalty | 0.167 (0.154 to 0.179) | 0.038 (0.030 to 0.046) | 0.000 (0.000 to 0.000) |

### RMSE, B: per-user holdout by timestamp, ties random (secondary)

| Model | All test ratings | Cold users | Warm users |
| :--- | ---: | ---: | ---: |
| Global mean | 1.211 (1.174 to 1.255) | n/a | 1.211 (1.174 to 1.251) |
| Item mean | 1.075 (1.044 to 1.114) | n/a | 1.075 (1.042 to 1.111) |
| User mean | 1.141 (1.115 to 1.167) | n/a | 1.141 (1.116 to 1.166) |
| Damped user + item bias | 1.000 (0.979 to 1.021) | n/a | 1.000 (0.979 to 1.021) |
| Biased matrix factorization | 0.985 (0.965 to 1.005) | n/a | 0.985 (0.964 to 1.005) |

## ALS ablations (validation, protocol A)

| Variant | Setting | Val NDCG@10 | Coverage@10 | Change vs tuned (95% CI) |
| :--- | :--- | ---: | ---: | ---: |
| default | tuned (default) | 0.2252 | 0.143 | +0.0000 (+0.0000 to +0.0000) |
| factors | 8 | 0.2234 | 0.147 | -0.0019 (-0.0100 to +0.0072) |
| factors | 16 (default) | 0.2252 | 0.143 | +0.0000 (+0.0000 to +0.0000) |
| factors | 32 | 0.2244 | 0.148 | -0.0008 (-0.0038 to +0.0017) |
| factors | 64 | 0.2236 | 0.147 | -0.0017 (-0.0051 to +0.0013) |
| factors | 128 | 0.2228 | 0.146 | -0.0024 (-0.0060 to +0.0008) |
| reg | 0.1 | 0.2226 | 0.236 | -0.0026 (-0.0155 to +0.0090) |
| reg | 1 | 0.2233 | 0.234 | -0.0019 (-0.0136 to +0.0096) |
| reg | 10 | 0.2227 | 0.219 | -0.0026 (-0.0130 to +0.0070) |
| reg | 50 (default) | 0.2252 | 0.143 | +0.0000 (+0.0000 to +0.0000) |
| reg | 200 | 0.2199 | 0.046 | -0.0053 (-0.0229 to +0.0107) |
| alpha | 1 | 0.2209 | 0.081 | -0.0043 (-0.0191 to +0.0090) |
| alpha | 5 (default) | 0.2252 | 0.143 | +0.0000 (+0.0000 to +0.0000) |
| alpha | 20 | 0.2152 | 0.230 | -0.0101 (-0.0216 to +0.0002) |
| alpha | 60 | 0.2026 | 0.281 | -0.0226 (-0.0367 to -0.0093) |
| alpha | 200 | 0.1943 | 0.301 | -0.0309 (-0.0484 to -0.0136) |
| iterations | 1 | 0.2260 | 0.056 | +0.0008 (-0.0168 to +0.0176) |
| iterations | 3 | 0.2167 | 0.144 | -0.0085 (-0.0155 to -0.0024) |
| iterations | 5 | 0.2213 | 0.144 | -0.0040 (-0.0087 to +0.0004) |
| iterations | 15 (default) | 0.2252 | 0.143 | +0.0000 (+0.0000 to +0.0000) |
| iterations | 30 | 0.2258 | 0.145 | +0.0006 (-0.0019 to +0.0028) |
| weighting | rating/3 | 0.2282 | 0.159 | +0.0029 (-0.0011 to +0.0072) |
| training data | ratings >= 4 only | 0.2336 | 0.120 | +0.0083 (-0.0028 to +0.0200) |
| init seed | 11 | 0.2233 | 0.146 | -0.0020 (-0.0047 to +0.0003) |
| init seed | 12 | 0.2245 | 0.146 | -0.0007 (-0.0042 to +0.0026) |
| init seed | 13 | 0.2235 | 0.146 | -0.0018 (-0.0050 to +0.0008) |
| init seed | 14 | 0.2244 | 0.148 | -0.0008 (-0.0030 to +0.0013) |
