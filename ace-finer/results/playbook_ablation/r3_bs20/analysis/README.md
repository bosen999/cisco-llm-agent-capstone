# r3/bs20 analysis

All 17 evaluations passed the collection checks:
- 441 unique, aligned sample indices per run;
- no missing or duplicate samples;
- recomputed accuracy matches the collected metric;
- playbook hashes match their transformations and derive from `original.txt`.

Calibration covers 250 samples. Dedup was skipped after screening, and the skip is recorded.

## Group results

| Condition | Runs | Rules retained | Per-label accuracy | Change vs Original (pp) | All-four-correct rate | Mean estimated cost/run |
|---|---:|---:|---:|---:|---:|---:|
| Original | 3 | 85 | 77.57% | +0.00 | 47.32% | $3.12 |
| Shuffle helpful/harmful counts | 3 | 85 | 77.74% | +0.17 | 47.39% | $3.15 |
| Remove helpful/harmful fields | 1 | 85 | 77.49% | -0.08 | 46.03% | $3.12 |
| Random drop 9 (10%) | 3 | 76 | 77.53% | -0.04 | 47.32% | $3.00 |
| Random drop 51 (60%) | 3 | 34 | 77.27% | -0.30 | 46.11% | $2.37 |
| Random drop 17 (matched control) | 3 | 68 | 77.25% | -0.32 | 46.49% | $2.87 |
| Targeted drop 17 | 1 | 68 | 77.61% | +0.04 | 47.17% | $2.94 |

| Condition | Per-label SD (pp) | Per-label range |
|---|---:|---:|
| Original | 0.32 | 77.21%–77.83% |
| Shuffle helpful/harmful counts | 0.69 | 77.21%–78.51% |
| Remove helpful/harmful fields | — | 77.49%–77.49% |
| Random drop 9 (10%) | 1.00 | 76.59%–78.57% |
| Random drop 51 (60%) | 0.80 | 76.42%–78.00% |
| Random drop 17 (matched control) | 0.44 | 76.76%–77.61% |
| Targeted drop 17 | — | 77.61%–77.61% |

Variation in Original comes from repeated evaluation of the same playbook. Variation in the random
conditions also includes the different transformation seeds. Single-run conditions have no
between-run variability estimate.

## Planned paired comparisons

Positive differences favor the condition in the first column. Intervals are unadjusted 95% paired
bootstrap intervals. The p-values are Holm-adjusted across the six comparisons, separately for each
test family.

| Condition vs baseline | Per-label difference (pp) | 95% CI (pp) | Bootstrap Holm p | McNemar Holm p |
|---|---:|---:|---:|---:|
| Shuffle helpful/harmful counts vs Original | +0.17 | [-0.59, +0.91] | 1.0000 | 1.0000 |
| Remove helpful/harmful fields vs Original | -0.08 | [-1.11, +0.96] | 1.0000 | 1.0000 |
| Random drop 9 (10%) vs Original | -0.04 | [-0.77, +0.70] | 1.0000 | 1.0000 |
| Random drop 51 (60%) vs Original | -0.30 | [-1.61, +1.08] | 1.0000 | 1.0000 |
| Targeted drop 17 vs Original | +0.04 | [-1.08, +1.15] | 1.0000 | 1.0000 |
| Targeted drop 17 vs Random drop 17 (matched control) | +0.36 | [-0.79, +1.51] | 1.0000 | 1.0000 |

No planned comparison shows a clear difference after correction. Every interval includes zero, and
no unadjusted p-value is below 0.5.

**Targeted drop vs its controls.** Targeted drop is 0.04 pp above Original and 0.36 pp above the
matched controls. Against each control seed separately (sensitivity, outside Holm), the difference
is:
- +0.00 pp vs `random_drop_matched_17_s1`;
- +0.85 pp vs `random_drop_matched_17_s2`;
- +0.23 pp vs `random_drop_matched_17_s3`.

All of these are within the 0.62 pp spread between Original runs.

**Smaller playbooks cost less.**
- Keeping 68 of 85 rules lowered the observed cost per run from $3.12 (Original average) to $2.94
  for targeted drop.
- Keeping 34 rules (random drop 60%) lowered it to $2.37, about 24% less.

The single targeted run does not establish that accuracy is equivalent, or that targeted selection
beats random deletion.

## Methods and interpretation

**Metric.** Primary accuracy is correct labels / (4 × 441). Each sample's score is averaged over the
runs in its condition, then paired across conditions by fixed sample index.

**Bootstrap.**
- 10,000 sample-index resamples, seed 20261120, percentile intervals, and an exploratory two-sided
  bootstrap tail estimate.
- Repeated predictions are not treated as extra independent test samples.
- The bootstrap describes sample uncertainty given the observed runs. It does not fully capture
  training, transformation or generation variability.

**McNemar.** The tables report mean all-four-correct rates across runs. McNemar instead compares
binary per-sample outcomes: for a three-run condition, a sample counts as correct if at least two
runs get all four labels right. Its p-value therefore tests this majority outcome, not the mean rate
in the table or the primary per-label metric. For example, Original's majority rate is 46.94%, while
its mean rate is 47.32%. Both rates are recorded in `comparisons.json`.

**Status.** All comparisons are exploratory. Tag strip and targeted drop each have one run, so small
changes would need repeats before stronger claims. The Original-pair and per-control sensitivity
comparisons are in `comparisons.json`, outside the six-comparison Holm family. A non-significant
result is not evidence that the variants are equivalent.

**Context.** This playbook is small: 85 rules, about 13K prompt tokens per call. Most of the
remaining rules (68 of 85) were cited at least once on val250, so the targeted deletion removes only
17 rules (20%). That limits how much targeted and random deletion can differ here.

## Output issues

The following outputs were invalid. They stay in the denominator with their recorded scores, and no
selective reruns replaced them.

| Run | Sample index | Parse status | Correct labels |
|---|---:|---|---:|
| original_s1 | 304 | empty_response | 0 |
| original_s2 | 433 | empty_response | 0 |
| random_drop_10_s2 | 87 | empty_response | 0 |
| random_drop_10_s2 | 373 | empty_response | 0 |
| targeted_drop_s1 | 235 | empty_response | 0 |

See [summary.csv](summary.csv) for all 17 run-level results, and
[comparisons.json](comparisons.json) for the machine-readable analysis and input hashes. The full
experiment configuration, cost totals, calibration and dedup decisions are in the
[experiment README](../README.md).
