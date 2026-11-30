# r0/bs4 analysis

All 17 evaluations passed collection checks: 441 unique aligned sample indices per run, no missing or duplicate samples, recomputed accuracy matching the collected metric, and playbook hashes matching their transformations. Calibration covers 250 samples. Dedup is explicitly skipped after screening.

## Group results

| Condition | Runs | Rules retained | Per-label accuracy | Change vs Original (pp) | All-four-correct rate | Mean estimated cost/run |
|---|---:|---:|---:|---:|---:|---:|
| Original | 3 | 292 | 76.55% | +0.00 | 45.58% | $7.88 |
| Shuffle helpful/harmful counts | 3 | 292 | 76.51% | -0.04 | 45.50% | $7.97 |
| Remove helpful/harmful fields | 1 | 292 | 75.79% | -0.76 | 44.44% | $7.73 |
| Random drop 29 (10%) | 3 | 263 | 76.06% | -0.49 | 44.44% | $7.33 |
| Random drop 175 (60%) | 3 | 117 | 76.10% | -0.45 | 43.69% | $4.31 |
| Random drop 150 (matched control) | 3 | 142 | 76.63% | +0.08 | 44.67% | $4.82 |
| Targeted drop 150 | 1 | 142 | 76.42% | -0.13 | 44.90% | $4.71 |

| Condition | Per-label SD (pp) | Per-label range |
|---|---:|---:|
| Original | 0.61 | 75.85%–76.93% |
| Shuffle helpful/harmful counts | 0.66 | 75.79%–77.10% |
| Remove helpful/harmful fields | — | 75.79%–75.79% |
| Random drop 29 (10%) | 0.89 | 75.06%–76.76% |
| Random drop 175 (60%) | 1.02 | 75.45%–77.27% |
| Random drop 150 (matched control) | 0.72 | 76.08%–77.44% |
| Targeted drop 150 | — | 76.42%–76.42% |

Original variation comes from repeated evaluation of the same playbook. Random-condition variation includes different transformation seeds as well as generation variability. Single-run conditions have no between-run variability estimate.

## Planned paired comparisons

Positive differences favor the condition in the first column. Intervals are unadjusted 95% paired bootstrap intervals; p-values below are Holm-adjusted across six comparisons, separately for each test family.

| Condition vs baseline | Per-label difference (pp) | 95% CI (pp) | Bootstrap Holm p | McNemar Holm p |
|---|---:|---:|---:|---:|
| Shuffle helpful/harmful counts vs Original | -0.04 | [-0.83, +0.77] | 1.0000 | 1.0000 |
| Remove helpful/harmful fields vs Original | -0.76 | [-1.91, +0.36] | 1.0000 | 1.0000 |
| Random drop 29 (10%) vs Original | -0.49 | [-1.28, +0.28] | 1.0000 | 1.0000 |
| Random drop 175 (60%) vs Original | -0.45 | [-1.55, +0.68] | 1.0000 | 1.0000 |
| Targeted drop 150 vs Original | -0.13 | [-1.23, +0.96] | 1.0000 | 1.0000 |
| Targeted drop 150 vs Random drop 150 (matched control) | -0.21 | [-1.51, +1.11] | 1.0000 | 1.0000 |

No planned comparison shows a clear difference after correction. Targeted drop's estimate is 0.13 pp below Original and 0.21 pp below the matched controls. Keeping 142 rather than 292 rules reduced the observed evaluation cost from $7.88 per Original run on average to $4.71 for targeted drop (about 40%), but the single targeted run does not establish equivalent accuracy or superiority over random deletion.

## Methods and interpretation

Primary accuracy is correct labels / (4 × 441). Each sample's score is averaged over the runs in its condition, then paired across conditions by fixed sample index. Bootstrap uses 10,000 sample-index resamples, seed 20261120, percentile intervals, and an exploratory two-sided bootstrap tail estimate. Repeated predictions are not treated as additional independent test samples. This bootstrap describes sample uncertainty conditional on the observed runs; it does not fully capture training, transformation, or generation variability.

The tables report mean all-four-correct rates across runs. McNemar instead compares binary per-sample outcomes: for a three-run condition, a sample is correct if at least two runs get all four labels right. Its p-value therefore tests this majority outcome, not the mean rate in the table or the primary per-label metric. Both rates are recorded in `comparisons.json`.

All comparisons are exploratory. Strip and targeted each have one run; small changes require repeats before stronger claims. Original-pair and individual-control sensitivity comparisons are available in `comparisons.json` outside the six-comparison Holm family. Nonsignificance is not evidence that the variants are equivalent.

## Output issues

The following outputs were invalid and retained in the denominator with their recorded scores. No selective reruns were used to replace them.

| Run | Sample index | Parse status | Correct labels |
|---|---:|---|---:|
| original_s2 | 364 | invalid_final_answer | 0 |
| tag_shuffle_s1 | 235 | empty_response | 0 |
| tag_strip_s1 | 235 | invalid_final_answer | 0 |
| targeted_drop_s1 | 235 | empty_response | 0 |

See [summary.csv](summary.csv) for all 17 run-level results and [comparisons.json](comparisons.json) for machine-readable analysis and input hashes. Full experiment configuration, cost totals, calibration, and dedup decisions are in the [experiment README](../README.md).
