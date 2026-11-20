# r1/bs4 playbook ablation: combined analysis

15 test441 evaluations of the r1/bs4 best playbook (443 rules) and its variants: Ginger's 13, Bosen's 2.
GPT-5 mini, eval-only, no training. Shared settings: README section 2.

```bash
python3 scripts/playbook_ablation/summarize.py results/playbook_ablation/r1_bs4
```

The script uses only the standard library and makes no API calls. It is deterministic (fixed bootstrap
seed) and takes about 15 s. It writes `summary.csv` and `comparisons.json` in this folder.

## Results by condition

| Condition | Runs | Rules | Per-label accuracy, mean (range) | Δ vs Original | All 4 correct | Est. cost / run |
|---|---:|---:|---|---:|---:|---:|
| Original | 3 | 443 | **0.7819** (0.7795–0.7846) | — | 48.4% | $12.99 |
| Tag shuffle | 3 seeds | 443 | 0.7795 (0.7778–0.7829) | −0.25 pp | 47.9% | $13.10 |
| Tag strip | 1 | 443 | 0.7834 | +0.15 pp | 48.8% | $12.91 |
| Random drop 10% | 3 seeds | 399 | 0.7853 (0.7795–0.7897) | +0.34 pp | 49.1% | $12.00 |
| Random drop 60% | 3 seeds | 177 | 0.7706 (0.7545–0.7806) | −1.13 pp | 46.0% | $6.52 |
| **Targeted drop** | 1 | 177 | **0.7897** | +0.77 pp | 49.2% | $6.51 |
| Dedup | 1 | 442 | 0.7851 | +0.32 pp | 49.0% | $12.96 |

- Per-run values are in `summary.csv`.
- Cost is estimated from logged tokens at list price, without caching discounts; it is not invoice cost.
- The Original's spread comes from repeated evaluation of one playbook. The random conditions' spread
  comes from three different transformation seeds.

## Paired comparisons (planned, 7)

| Comparison | Δ per-label | 95% bootstrap CI | p | p (Holm) | All-4 McNemar: only cond. / only base | p | p (Holm) |
|---|---:|---|---:|---:|---|---:|---:|
| Tag shuffle vs Original | −0.25 pp | [−1.08, +0.60] | 0.56 | 1.00 | 13 / 18 | 0.47 | 1.00 |
| Tag strip vs Original | +0.15 pp | [−0.94, +1.23] | 0.78 | 1.00 | 15 / 20 | 0.50 | 1.00 |
| Random drop 10% vs Original | +0.34 pp | [−0.47, +1.13] | 0.41 | 1.00 | 13 / 15 | 0.85 | 1.00 |
| Random drop 60% vs Original | −1.13 pp | [−2.19, −0.09] | 0.031 | 0.18 | 11 / 29 | 0.006 | **0.045** |
| Targeted drop vs Original | +0.77 pp | [−0.40, +1.95] | 0.19 | 0.94 | 18 / 21 | 0.75 | 1.00 |
| Dedup vs Original | +0.32 pp | [−0.70, +1.36] | 0.53 | 1.00 | 15 / 19 | 0.61 | 1.00 |
| **Targeted drop vs Random drop 60%** | **+1.91 pp** | **[+0.60, +3.21]** | 0.004 | **0.025** | 32 / 17 | 0.044 | 0.27 |

**Reference comparisons (not in the Holm family):**

| Comparison | Δ per-label | 95% CI | p |
|---|---:|---|---:|
| Original s2 vs s1 | +0.23 pp | [−0.91, +1.42] | 0.73 |
| Original s3 vs s1 | +0.51 pp | [−0.91, +1.93] | 0.50 |
| Original s3 vs s2 | +0.28 pp | [−1.08, +1.59] | 0.68 |
| Targeted vs Random drop 60% s1 | +1.30 pp | [−0.28, +2.89] | 0.11 |
| Targeted vs Random drop 60% s2 | +0.91 pp | [−0.74, +2.55] | 0.30 |
| Targeted vs Random drop 60% s3 | +3.51 pp | [+1.87, +5.27] | < 0.0001 |

## Methods

- **Metrics.**
  - Primary: per-label accuracy, correct labels / (4 × 441).
  - Secondary: share of samples with all four labels correct.
  - Invalid answers stay in the denominator with zero credit.
- **Inputs.** Each evaluation must pass these checks or the script stops:
  - `complete`, 441 unique indices, ACE metric match, playbook hash matches its transformation;
  - accuracy recomputed from `predictions.jsonl`;
  - every evaluation has the same sample hash and target at each `sample_index`.
- **Repeated runs.** A group's runs are reduced to one value per `sample_index`: the mean of
  `correct_labels / 4` over its runs. Repeated predictions are never counted as extra test samples;
  the 441 samples are the unit of analysis.
- **Paired bootstrap** on the primary metric:
  - resample the 441 sample indices with replacement, 10,000 times, seed 20261120;
  - statistic: mean per-sample difference (condition − baseline);
  - 95% percentile interval; two-sided p = 2 × min(share ≤ 0, share ≥ 0).
- **McNemar.** Used only for the binary all-four-correct outcome. It is an exact two-sided binomial test
  on discordant samples. For 3-run groups, a sample counts as all-four-correct if it was in at least 2
  of 3 runs.
- **Multiplicity.** Holm adjustment across the 7 planned comparisons, separately for the bootstrap and
  McNemar families.
- **Status.** All results are **exploratory**. Tag strip, targeted drop and dedup are single runs and
  therefore **preliminary**.

## What the results show

1. **Changing the helpful/harmful counts does not matter measurably.**
   - Tag shuffle (224, 217 and 227 rules changed counts) and tag strip are within −0.25 to +0.15 pp of
     the Original.
   - That is smaller than the spread between the Original's own repeated runs (up to 0.51 pp).
2. **Size alone is not the problem; which rules are removed is.**
   - Random drop 10% does not hurt (+0.34 pp).
   - Random drop 60% is the only condition worse than the Original: −1.13 pp, and its all-four-correct
     McNemar test stays significant after Holm (p = 0.045).
   - Its three seeds range widely (0.7545–0.7806), so which random 266 rules are lost matters.
3. **Targeted drop keeps accuracy at 40% of the playbook.**
   - It deletes 266 of the 312 rules never cited on val250, keeping 177 rules, including all 131 rules
     cited on val250.
   - It scores 0.7897, +0.77 pp over the Original (CI includes 0), at half the prompt size and cost.
   - Against the same-size random controls it is **+1.91 pp (CI [+0.60, +3.21], Holm p = 0.025)**.
4. **Caution on point 3.**
   - The advantage over random drop is driven mostly by one weak control seed (s3: +3.51 pp). Against
     s1 and s2 alone it is +1.30 and +0.91 pp, and those CIs include 0.
   - Targeted drop is a single evaluation, and the bootstrap reflects sample variability, not
     run-to-run generation variability. The Original's own runs differ by up to 0.51 pp.
   - Repeating targeted drop (s2, s3) would show whether the gain is stable.
5. **Dedup has nothing to remove.**
   - Exact duplicates: 0. Embedding candidates at cosine ≥ 0.90: 4 pairs, of which 1 was confirmed in
     manual review.
   - So it deletes 1 rule (group coverage 0.45%, deletion 0.23%).
   - Its +0.32 pp is within run-to-run noise, as expected. ACE's Curator at batch size 4 produced almost
     no redundant rules here.

## Limitations

- **One source playbook** (r1/bs4) and one model (GPT-5 mini). This round does not cover r0/bs4 or
  r3/bs20.
- **Single runs.** Strip, targeted and dedup were each evaluated once. No API seed is available, so
  repeated evaluations of the same playbook differ (Original: 0.7795–0.7846).
- **Targeted selection uses val250 citations**, which are themselves one Generator pass:
  - Sample 55 needed one supplement rerun (it used all 16,384 tokens without an answer); after that,
    coverage was 250/250.
  - 21 cited IDs that do not exist in the playbook were excluded.
  - Citations are the model's self-reported `bullet_ids`, not a causal measure of rule use.
- **Dedup depends on the threshold and the manual review.**
  - Threshold 0.90 was fixed before testing; one rejected pair scored 0.9001, right at it.
  - The decisions and reasons are in `../dedup_review.json`.
- **The bootstrap treats each group's runs as fixed.** It does not model generation randomness between
  runs; the reference comparisons give a sense of that size.

## Output fields

**`summary.csv`**: one row per evaluation, keyed by `condition`.

| Column | Meaning |
|---|---|
| `group` | Condition without `_s<n>` |
| `contributor` | Who ran the evaluation |
| `transformation`, `seed` | From `transformation.json` (seed = transformation seed, not a model seed) |
| `rules`, `deleted_rules`, `actual_deletion_fraction` | Rule counts |
| `changed_count_rules` | Tag shuffle only: rules whose counts changed |
| `per_label_accuracy`, `all_labels_correct_rate` | Metrics |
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
| `methods` | The settings above |
| `original_mean` | Mean per-label and all-four-correct of the 3 Original runs |
| `groups` | Per group: runs, n, rules, mean / sd / min / max per-label accuracy, all-four mean and sd, Δ vs Original, mean cost, source of variation |
| `planned_comparisons` | Per comparison: runs used, means, `delta_per_label`, `bootstrap_ci95`, `bootstrap_p`, `bootstrap_p_holm`, samples better / worse, majority all-four rates, and `mcnemar` (`only_condition_all4`, `only_baseline_all4`, `p_exact`, `p_holm`) |
| `noise_reference_original_pairs`, `sensitivity_targeted_vs_each_control` | Same fields, outside the Holm family |
| `script_sha256` | Version of `summarize.py` |
