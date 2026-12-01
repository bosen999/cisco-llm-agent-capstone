# r3/bs20 playbook ablation

Completed by Bosen: **17 test441 evaluations and one val250 calibration**. Dedup was screened and
skipped because the method found no duplicate candidates.

## Configuration and source

- **Source:** [bs20 best playbook](../../batch_size/bs20_sub500_noshuf/best_playbook.txt), trained
  with batch size 20 and maximum reflection rounds 3 (`--no-augmented_shuffling`).
  - It is the step-200 playbook, with validation accuracy 0.798.
  - The final step-500 playbook (225 rules) tied at 0.798, and ACE keeps the first best.
  - This matches the best-playbook rule used for r1/bs4 and r0/bs4.
- **Frozen input:** [original.txt](original.txt), 85 unique rules.
  - SHA256: `d0d6db3e58ace82b02d38b5baa7109517183011de8f281f88779ea118b81280c`.
  - The source is unchanged since it was first committed (`a1eb9fc`, Nov 12).
- **Model settings:** OpenAI direct, `gpt-5-mini`, JSON mode, `max_tokens=16384`, 20 test workers.
  ACE is 82709de + patch01. No additional training.
- **Data:** the shared 500/250/441 split. Formal evaluations use test441, and reference counting uses
  val250 only.
- **Variants:**
  - Every variant starts independently from the frozen original.
  - Random seeds 101/102/103 correspond to s1/s2/s3.
  - Original is evaluated three times without transformation.
  - Deletion counts: 10% = 9 rules and 60% = 51 rules (nearest integer, halves rounded up).

## Results

| Condition | Runs | Rules retained | Per-label accuracy | Change vs Original (pp) | All-four-correct rate | Mean estimated cost/run |
|---|---:|---:|---:|---:|---:|---:|
| Original | 3 | 85 | 77.57% | +0.00 | 47.32% | $3.12 |
| Shuffle helpful/harmful counts | 3 | 85 | 77.74% | +0.17 | 47.39% | $3.15 |
| Remove helpful/harmful fields | 1 | 85 | 77.49% | -0.08 | 46.03% | $3.12 |
| Random drop 9 (10%) | 3 | 76 | 77.53% | -0.04 | 47.32% | $3.00 |
| Random drop 51 (60%) | 3 | 34 | 77.27% | -0.30 | 46.11% | $2.37 |
| Random drop 17 (matched control) | 3 | 68 | 77.25% | -0.32 | 46.49% | $2.87 |
| Targeted drop 17 | 1 | 68 | 77.61% | +0.04 | 47.17% | $2.94 |

Accuracy and cost are averaged over runs where applicable. Original results are fresh evaluations,
separate from the source training experiment. All runs cover the same 441 sample indices, and
invalid answers remain in the metric denominator.

Every condition falls within about ±0.3 pp of Original. The three Original runs alone span 0.62 pp
(77.21%–77.83%).

Targeted drop scored 77.61%. For comparison:
- Original averaged 77.57%.
- The count-matched random controls averaged 77.25%.

None of the six planned comparisons showed a clear difference after Holm correction. Even deleting
60% of the rules (keeping 34 of 85) did not detectably change accuracy.

These results do not establish equivalence, or a benefit from reference-based selection. Targeted
drop and tag strip each have only one evaluation. See [analysis and limitations](analysis/README.md).

## Calibration, targeted drop, and dedup

**Calibration:**
- All 250 calibration samples produced valid reference outputs, with no supplement run needed.
- Of the 85 rules, 68 were referenced and 17 were never referenced.
- Five nonexistent IDs were reported and excluded; see
  [reference_counts.json](calibration/reference_counts.json).
- Calibration per-label accuracy was 79.70%. Labels were not part of the Generator input.

**Targeted drop:**
- U = 17 is smaller than the planned 60% deletion count K = 51. So targeted drop deletes all 17
  never-referenced rules and keeps 68.
- Its controls are `random_drop_matched_17_s1/s2/s3`, each deleting 17 rules at random.
- `random_drop_60` deletes 51 rules and is not the matched control for targeted drop.

**Pruned playbook:** [pruned_used_only.txt](pruned_used_only.txt) contains the 68 referenced rules,
for the later small-model experiment. In this experiment it is byte-identical to
`targeted_drop_s1/playbook.txt`. "Never referenced" refers only to model-reported IDs on these 250
validation samples.

**Dedup:**
- Exact-duplicate check on complete rule bodies: no duplicates.
- Near-duplicate screen with `sentence-transformers/all-mpnet-base-v2` (revision `e8c3b32e`) at
  cosine similarity ≥ 0.90: no candidates.
- No rules were deleted; group coverage and deletion fraction are both 0%.
- The decision is saved in [dedup_review.json](dedup_review.json) and
  [skipped_conditions.json](skipped_conditions.json). No dedup evaluation was run, since its
  playbook would be identical to Original.

## Files and reproduction

- [run_manifest.json](run_manifest.json): the 13 ordinary conditions, with run names, playbook
  hashes, rule counts and seeds.
- Each evaluated condition has `playbook.txt`, `transformation.json`, `predictions.jsonl`,
  `summary.json`, `run_config.json`, `provenance.json`, `launch_provenance.json` and
  `llm_usage.sanitized.json`.
- [analysis/summary.csv](analysis/summary.csv): one row per evaluation, including accuracy, tokens,
  cost, elapsed time, deletion fraction and output issues.
- [analysis/comparisons.json](analysis/comparisons.json): paired comparisons, uncertainty intervals,
  adjusted p-values, input hashes and methods.
- [Shared workflow](../README.md): commands for generation, calibration, evaluation, collection and
  summarization. Paths in the recorded provenance describe the original execution; use your own
  ACE location when reproducing. Full prompts, responses and raw call logs remain local.

Order of execution:
1. `prepare_variants.py --experiment r3_bs20`
2. dedup screen and `--write` skip
3. calibration
4. `targeted`
5. the targeted + matched-control batch (`run_a_queue.py --batch targeted_matched_17`)
6. the 13-condition Part A queue (`run_a_queue.py`)
7. `summarize.py`

To regenerate the analysis from the collected files, run from the repository's `ace-finer`
directory (no API calls):

```bash
python3 -B scripts/playbook_ablation/summarize.py \
  results/playbook_ablation/r3_bs20 --part-a Bosen --part-b Bosen
```

Logged list-price estimates:

| Part | Cost |
|---|---:|
| Ordinary evaluations | $38.0159 |
| Calibration | $1.7507 |
| Targeted plus matched controls | $11.5546 |
| **Total** | **$51.3212** |

The approved total budget was $65. These are logging estimates, not the provider invoice or balance
deduction, and they do not reflect cached-input discounts.
