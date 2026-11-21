# r1/bs4 playbook ablation: combined analysis

This folder summarizes 15 test441 evaluations of the r1/bs4 best playbook (443 rules) and its variants:
Ginger ran 13 and Bosen ran 2. All use GPT-5 mini, eval-only, with no training. Shared settings are in
README section 2.

```bash
python3 scripts/playbook_ablation/summarize.py results/playbook_ablation/r1_bs4
```

The script uses only the standard library and makes no API calls. It is deterministic (fixed bootstrap
seed) and takes about 15 s. It writes `summary.csv` and `comparisons.json` here.

**Revision, 2026-11-20 (after Ginger's review):**
- **Dedup decision.** The one dedup pair confirmed earlier (`calc-00188` / `calc-00434`) is now
  rejected. The two rules can assign different labels to the same sentence, which fails the agreed
  criterion. So no duplicates are confirmed, and the dedup condition is skipped
  (`../skipped_conditions.json`). `dedup_s1` was already evaluated under the earlier review, which
  deleted 1 rule. It is kept as a **single-rule deletion sensitivity result**, outside the planned
  comparisons. Details are in `../dedup_review.json` (`manual_review.revision_history`) and
  `../dedup_s1/dedup_review_at_evaluation.json`. The test score played no part in the revision.
- **Wording.** Conclusions are now worded more cautiously.
- **All-four-correct rates.** The two ways of counting all-four-correct are now kept apart; see
  "Two all-four-correct rates" below.

## Results by condition

| Condition | Runs | Rules | Per-label accuracy, mean (range) | Δ vs Original | All 4 correct, mean of runs | Est. cost / run |
|---|---:|---:|---|---:|---:|---:|
| Original | 3 | 443 | **0.7819** (0.7795–0.7846) | — | 48.4% | $12.99 |
| Tag shuffle | 3 seeds | 443 | 0.7795 (0.7778–0.7829) | −0.25 pp | 47.9% | $13.10 |
| Tag strip | 1 | 443 | 0.7834 | +0.15 pp | 48.8% | $12.91 |
| Random drop 10% | 3 seeds | 399 | 0.7853 (0.7795–0.7897) | +0.34 pp | 49.1% | $12.00 |
| Random drop 60% | 3 seeds | 177 | 0.7706 (0.7545–0.7806) | −1.13 pp | 46.0% | $6.52 |
| **Targeted drop** | 1 | 177 | **0.7897** | +0.77 pp | 49.2% | $6.51 |
| *Single-rule deletion (`dedup_s1`, sensitivity only)* | 1 | 442 | 0.7851 | +0.32 pp | 49.0% | $12.96 |

- Per-run values are in `summary.csv`; its `analysis_role` column marks the sensitivity run.
- Cost is estimated from logged tokens at list price, without caching discounts. It is not the
  invoice cost.
- The Original's spread comes from repeated evaluation of one playbook. The random conditions' spread
  comes from three transformation seeds.

## Two all-four-correct rates

The tables and McNemar count "all four labels correct" differently for 3-run groups:

- **Mean of runs** (tables above): the average of each run's all-four-correct rate.
- **Majority** (McNemar): a sample counts as all-four-correct if it was all-four-correct in at least
  2 of 3 runs. McNemar then compares this yes/no outcome per sample.

The two can differ noticeably. The Original is **48.4%** by mean of runs but **49.9%** by majority.
For targeted drop vs Original they even point in opposite directions: +0.8 pp by mean of runs,
−0.7 pp by majority. **A McNemar result is about the majority outcome only.** It is not a test of the
mean all-four-correct rate or of per-label accuracy. The per-label bootstrap is the test for the
primary metric.

## Paired comparisons (planned, 6)

| Comparison | Δ per-label | 95% bootstrap CI | p | p (Holm) | All-4 mean of runs: cond. vs base | All-4 majority: cond. vs base | McNemar only cond. / only base | p | p (Holm) |
|---|---:|---|---:|---:|---|---|---|---:|---:|
| Tag shuffle vs Original | −0.25 pp | [−1.08, +0.60] | 0.56 | 1.00 | 47.9% vs 48.4% | 48.8% vs 49.9% | 13 / 18 | 0.47 | 1.00 |
| Tag strip vs Original | +0.15 pp | [−0.94, +1.23] | 0.78 | 1.00 | 48.8% vs 48.4% | 48.8% vs 49.9% | 15 / 20 | 0.50 | 1.00 |
| Random drop 10% vs Original | +0.34 pp | [−0.47, +1.13] | 0.41 | 1.00 | 49.1% vs 48.4% | 49.4% vs 49.9% | 13 / 15 | 0.85 | 1.00 |
| Random drop 60% vs Original | −1.13 pp | [−2.19, −0.09] | 0.031 | 0.15 | 46.0% vs 48.4% | 45.8% vs 49.9% | 11 / 29 | 0.006 | **0.039** |
| Targeted drop vs Original | +0.77 pp | [−0.40, +1.95] | 0.19 | 0.75 | 49.2% vs 48.4% | 49.2% vs 49.9% | 18 / 21 | 0.75 | 1.00 |
| **Targeted drop vs Random drop 60%** | **+1.91 pp** | **[+0.64, +3.23]** | 0.003 | **0.017** | 49.2% vs 46.0% | 49.2% vs 45.8% | 32 / 17 | 0.044 | 0.22 |

**Reference comparisons (not in the Holm family):**

| Comparison | Δ per-label | 95% CI | p |
|---|---:|---|---:|
| Original s2 vs s1 | +0.23 pp | [−0.96, +1.42] | 0.74 |
| Original s3 vs s1 | +0.51 pp | [−0.91, +1.93] | 0.50 |
| Original s3 vs s2 | +0.28 pp | [−1.02, +1.59] | 0.71 |
| Targeted vs Random drop 60% s1 | +1.30 pp | [−0.28, +2.89] | 0.11 |
| Targeted vs Random drop 60% s2 | +0.91 pp | [−0.74, +2.61] | 0.29 |
| Targeted vs Random drop 60% s3 | +3.51 pp | [+1.81, +5.27] | < 0.0001 |
| Single-rule deletion (`dedup_s1`) vs Original | +0.32 pp | [−0.70, +1.36] | 0.53 |

## Methods

- **Metrics.**
  - Primary: per-label accuracy, correct labels / (4 × 441).
  - Secondary: share of samples with all four labels correct.
  - Invalid answers stay in the denominator with zero credit.
- **Inputs.** Each evaluation must pass these checks or the script stops:
  - `complete`, 441 unique indices, ACE metric match, playbook hash matches its transformation;
  - accuracy recomputed from `predictions.jsonl`;
  - every evaluation has the same sample hash and target at each `sample_index`.
- **Repeated runs.** For the per-label analysis, a group's runs are reduced to one value per
  `sample_index`: the mean of `correct_labels / 4` over its runs. Repeated predictions are never
  counted as extra test samples; the 441 samples are the unit of analysis.
- **Paired bootstrap** on the primary metric:
  - resample the 441 sample indices with replacement, 10,000 times, seed 20261120;
  - statistic: mean per-sample difference (condition − baseline);
  - 95% percentile interval; two-sided p = 2 × min(share ≤ 0, share ≥ 0).
- **McNemar.** An exact two-sided binomial test on discordant samples, used only for the binary
  all-four-correct outcome. For 3-run groups this uses the majority definition above.
- **Multiplicity.** Holm adjustment across the 6 planned comparisons, separately for the bootstrap and
  McNemar families.
- **Status.** All results are **exploratory**. Tag strip and targeted drop are single runs and
  therefore **preliminary**.

## What we observe

These statements describe this round only. They are not established effects.

1. **Changing the helpful/harmful counts: no clear difference observed so far.**
   - Tag shuffle (224, 217 and 227 rules changed counts) and tag strip are within −0.25 to +0.15 pp of
     the Original.
   - That is smaller than the spread between the Original's own repeated runs (up to 0.51 pp), and
     no comparison is significant.
   - Small effects cannot be ruled out, especially for the single tag-strip run.
2. **Deleting 10% of rules at random: no clear difference observed. Deleting 60% at random: lower.**
   - Random drop 10%: +0.34 pp, CI includes 0.
   - Random drop 60%: −1.13 pp in per-label accuracy. The bootstrap CI excludes 0 before adjustment
     (p = 0.031) but not after Holm (p = 0.15).
   - The majority all-four-correct outcome is lower (45.8% vs 49.9%). That McNemar test remains
     significant after Holm (p = 0.039), but it concerns the majority outcome, not mean accuracy.
   - The three random seeds vary widely (0.7545–0.7806), so which 266 rules are lost appears to matter.
3. **Targeted drop: accuracy similar to the Original with 40% of the rules (preliminary, one run).**
   - It deletes 266 of the 312 rules never cited on val250, keeping 177 rules, including all 131 rules
     cited on val250.
   - Per-label accuracy is 0.7897: +0.77 pp vs the Original, CI [−0.40, +1.95], so no clear
     difference.
   - Prompt size and estimated cost are about half.
   - Against the same-size random controls: +1.91 pp, CI [+0.64, +3.23], Holm p = 0.017.
4. **Caution on point 3.**
   - The advantage over random drop comes mostly from one weak control seed (s3: +3.51 pp). Against
     s1 and s2 alone it is +1.30 and +0.91 pp, and both CIs include 0.
   - Targeted drop is a single evaluation, and the bootstrap reflects sample variability, not
     run-to-run generation variability.
   - Repeating targeted drop (s2, s3) would show whether the result holds.
5. **Dedup: no confirmed duplicates.**
   - Exact duplicates: 0. Embedding candidates at cosine ≥ 0.90: 4 pairs.
   - All 4 were rejected after review, because each pair can assign different labels to the same
     sentence. The dedup condition is therefore skipped.
   - The single-rule deletion run (`dedup_s1`, +0.32 pp, CI includes 0) is a sensitivity result only.
   - At this threshold, the Curator at batch size 4 produced no rules that met our duplicate criterion.

## Limitations

- **One source playbook** (r1/bs4) and one model (GPT-5 mini). This round does not cover r0/bs4 or
  r3/bs20.
- **Single runs.** Tag strip and targeted drop were each evaluated once. No API seed is available, so
  repeated evaluations of the same playbook differ (Original: 0.7795–0.7846).
- **Targeted selection uses val250 citations**, which come from one Generator pass:
  - Sample 55 needed one supplement rerun (it used all 16,384 tokens without an answer); after that,
    coverage was 250/250.
  - 21 cited IDs that do not exist in the playbook were excluded.
  - Citations are the model's self-reported `bullet_ids`, not a causal measure of rule use.
- **Dedup depends on the threshold and the manual review.**
  - The threshold (0.90) was fixed before testing; one rejected pair scored 0.9001, right at it.
  - The decision for one pair was revised after peer review against the agreed criterion; both
    versions are kept.
- **The bootstrap treats each group's runs as fixed.** It does not model generation randomness between
  runs; the reference comparisons give a sense of that size.

## Output fields

**`summary.csv`**: one row per evaluation, keyed by `condition`.

| Column | Meaning |
|---|---|
| `group` | Condition without `_s<n>` |
| `contributor` | Who ran the evaluation |
| `analysis_role` | `baseline`, `planned`, or the sensitivity note for `dedup_s1` |
| `transformation`, `seed` | From `transformation.json` (seed = transformation seed, not a model seed) |
| `rules`, `deleted_rules`, `actual_deletion_fraction` | Rule counts |
| `changed_count_rules` | Tag shuffle only: rules whose counts changed |
| `per_label_accuracy`, `all_labels_correct_rate` | Metrics for that single run |
| `delta_*_vs_original_mean` | Difference from the mean of the 3 Original runs |
| `output_issue_samples` | Samples with an invalid answer or invalid references |
| `calls`, `prompt_tokens`, `completion_tokens`, `mean_prompt_tokens_per_call` | Usage (prompt tokens per call is a proxy for playbook size) |
| `est_cost_usd_list_price` | Logged tokens × list price |
| `wall_minutes_logged_span` | First call start to last call end |
| `playbook_sha256` | Hash of the playbook evaluated |

**`comparisons.json`**:

| Key | Contents |
|---|---|
| `inputs` | Hashes of every `summary.json` and `predictions.jsonl` used |
| `methods` | The settings above, including `all4_rates` |
| `original_mean` | Mean per-label and mean all-four-correct of the 3 Original runs |
| `groups` | Per group: runs, n, rules, mean / sd / min / max per-label accuracy, all-four mean and sd, Δ vs Original, mean cost, source of variation |
| `planned_comparisons` | Per comparison: runs used, means, `delta_per_label`, `bootstrap_ci95`, `bootstrap_p`, `bootstrap_p_holm`, `samples_better` / `samples_worse`, `all4_rate_*_mean_of_runs`, `all4_rate_*_majority`, and `mcnemar` (`outcome`, `only_condition_all4`, `only_baseline_all4`, `p_exact`, `p_holm`) |
| `noise_reference_original_pairs`, `sensitivity_comparisons` | Same fields, outside the Holm family (targeted vs each control seed; `dedup_s1` vs Original) |
| `script_sha256` | Version of `summarize.py` |
