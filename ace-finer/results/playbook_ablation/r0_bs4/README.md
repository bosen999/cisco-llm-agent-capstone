# r0/bs4 playbook ablation

Completed by Ginger: **17 test441 evaluations and one val250 calibration**. Dedup was screened and skipped because no duplicate candidates were found under the specified method.

## Configuration and source

- Source: [r0/bs4 best playbook](../../reflection_rounds/r0_bs4_sub500_noshuf/best_playbook.txt), trained with batch size 4 and maximum reflection rounds 0.
- Frozen input: [original.txt](original.txt), 292 unique rules. SHA256: `9f9017f00bbfa0bcef1f8034b4c400ef1aa999cde3566bc32c5255b23394147d`.
- OpenAI direct, `gpt-5-mini`, JSON mode, `max_tokens=16384`, 20 test workers; ACE based on 82709de + patch01. No additional training.
- Shared 500/250/441 split; formal evaluations use test441, reference counting uses val250 only.
- Every variant starts independently from the frozen original. Random seeds 101/102/103 correspond to s1/s2/s3. Original is evaluated three times without transformation.

## Results

| Condition | Runs | Rules retained | Per-label accuracy | Change vs Original (pp) | All-four-correct rate | Mean estimated cost/run |
|---|---:|---:|---:|---:|---:|---:|
| Original | 3 | 292 | 76.55% | +0.00 | 45.58% | $7.88 |
| Shuffle helpful/harmful counts | 3 | 292 | 76.51% | -0.04 | 45.50% | $7.97 |
| Remove helpful/harmful fields | 1 | 292 | 75.79% | -0.76 | 44.44% | $7.73 |
| Random drop 29 (10%) | 3 | 263 | 76.06% | -0.49 | 44.44% | $7.33 |
| Random drop 175 (60%) | 3 | 117 | 76.10% | -0.45 | 43.69% | $4.31 |
| Random drop 150 (matched control) | 3 | 142 | 76.63% | +0.08 | 44.67% | $4.82 |
| Targeted drop 150 | 1 | 142 | 76.42% | -0.13 | 44.90% | $4.71 |

Accuracy and cost are averaged over runs where applicable. Original results are fresh evaluations, separate from the source training experiment. All runs cover the same 441 sample indices; invalid answers remain in the metric denominator.

Targeted drop achieved 76.42%, compared with Original's 76.55% and the count-matched random controls' 76.63%. None of the six planned comparisons showed a clear difference after Holm correction. These results do not establish equivalence or a benefit from reference-based selection; targeted and strip each have only one evaluation. See [analysis and limitations](analysis/README.md).

## Calibration, targeted drop, and dedup

All 250 calibration samples produced valid reference outputs without supplementation. Of the 292 valid rules, 142 were referenced and 150 were never referenced. Five nonexistent IDs were reported and excluded; see [reference_counts.json](calibration/reference_counts.json). Calibration per-label accuracy was 78.90%; labels were not included in Generator input.

Because U=150 is smaller than the planned 60% deletion count K=175, targeted drop deletes all 150 never-referenced rules and retains 142. Its controls are `random_drop_matched_150_s1/s2/s3`, each deleting 150 rules. `random_drop_60` deletes 175 and is not the matched control for targeted drop.

[pruned_used_only.txt](pruned_used_only.txt) contains the 142 referenced rules for the later small-model experiment. It is byte-identical to `targeted_drop_s1/playbook.txt` in this experiment. “Never referenced” refers only to model-reported IDs on these 250 validation samples.

Dedup checked complete rule bodies for exact duplicates and used `sentence-transformers/all-mpnet-base-v2` at cosine similarity >=0.90 for near-duplicate candidates. Both checks returned zero candidates: no rules were deleted, group coverage and deletion fraction are both 0%. The decision is saved in [dedup_review.json](dedup_review.json) and [skipped_conditions.json](skipped_conditions.json). No identical-playbook dedup evaluation was run.

## Files and reproduction

- [run_manifest.json](run_manifest.json): the 13 ordinary conditions, run names, playbook hashes, rule counts, and seeds.
- Each evaluated condition has `playbook.txt`, `transformation.json`, `predictions.jsonl`, `summary.json`, `run_config.json`, `provenance.json`, `launch_provenance.json`, and `llm_usage.sanitized.json`.
- [analysis/summary.csv](analysis/summary.csv): one row per evaluation, including accuracy, tokens, cost, elapsed time, deletion fraction, and output issues.
- [analysis/comparisons.json](analysis/comparisons.json): paired comparisons, uncertainty intervals, adjusted p-values, input hashes, and methods.
- [Shared workflow](../README.md): commands for generation, calibration, evaluation, collection, and summarization. Paths in recorded provenance describe the original execution; use your own ACE location when reproducing. Full prompts, responses, and raw call logs remain local.

To regenerate analysis from the collected files, run from the repository's `ace-finer` directory (no API calls):

```bash
python3 -B scripts/playbook_ablation/summarize.py \
  results/playbook_ablation/r0_bs4 --part-a Ginger --part-b Ginger
```

Logged list-price estimates: ordinary evaluations **$90.214898**, calibration **$4.459851**, targeted plus matched controls **$19.170130**; total **$113.844879**. These are logging estimates, not the provider invoice or balance deduction, and do not reflect cached-input discounts.
