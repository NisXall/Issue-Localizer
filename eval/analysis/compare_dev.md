## Results on the dev split (n = 52 issues)

| Config | Hit@1 [95% CI] | Hit@5 | Hit@10 [95% CI] | MRR [95% CI] | nDCG@10 |
|---|---|---|---|---|---|
| _chance (random ranking)_ | 0.082 | 0.365 | 0.646 | 0.236 | - |
| A_dense | 0.615 [0.481, 0.750] | 0.923 | 0.962 [0.904, 1.000] | 0.750 [0.656, 0.836] | 0.785 |
| B_bm25 | 0.635 [0.500, 0.769] | 0.942 | 0.962 [0.904, 1.000] | 0.770 [0.683, 0.854] | 0.789 |
| C_hybrid | 0.673 [0.538, 0.788] | 0.942 | 0.981 [0.942, 1.000] | 0.787 [0.698, 0.871] | 0.815 |
| C_hybrid_sum | 0.423 [0.288, 0.558] | 0.942 | 0.942 [0.865, 1.000] | 0.650 [0.564, 0.738] | 0.685 |

## Paired differences (other minus reference, same issues)

| Reference | Other | Metric | Difference [95% CI] | Beyond noise? |
|---|---|---|---|---|
| A_dense | B_bm25 | mrr | +0.020 [-0.053, +0.096] | no |
| A_dense | B_bm25 | hit@1 | +0.019 [-0.096, +0.135] | no |
| A_dense | C_hybrid | mrr | +0.037 [-0.030, +0.108] | no |
| A_dense | C_hybrid | hit@1 | +0.058 [-0.058, +0.173] | no |
| B_bm25 | C_hybrid | mrr | +0.017 [-0.041, +0.075] | no |
| B_bm25 | C_hybrid | hit@1 | +0.038 [-0.077, +0.154] | no |
| C_hybrid | C_hybrid_sum | mrr | -0.136 [-0.226, -0.041] | yes |
| C_hybrid | C_hybrid_sum | hit@1 | -0.250 [-0.404, -0.096] | yes |

_Beyond noise = the 95% interval of the per-issue difference excludes 0._
