# Handoff from Ginger to Bosen: r1/bs4

Read [README.md](README.md) for settings, commands, interfaces, and submission
formats. This checklist covers Bosen's remaining r1/bs4 work; no expansion to
r0, bs20, or later experiments is required.

## Ready to use

Paths below are relative to the shared repository's `ace-finer` directory.

- Frozen original: `results/playbook_ablation/r1_bs4/original.txt`.
  SHA256: `131b048f63bd57a99c09b84eb49478ec9bf7a3d847ed1800f06f1ddf43f34286`.
- Shared parser and collector: `scripts/playbook_ablation/prepare_variants.py`
  and `scripts/playbook_ablation/collect_eval.py`, with offline tests in
  `test_ablation.py`. Script hashes are in `results/playbook_ablation/r1_bs4/script_versions.json`.
- Ginger's 13 completed evaluations: `original_s1/s2/s3`, `tag_shuffle_s1/s2/s3`,
  `tag_strip_s1`, `random_drop_10_s1/s2/s3`, and `random_drop_60_s1/s2/s3`, all
  under `results/playbook_ablation/r1_bs4/`. Each name denotes a separate folder.
- Every evaluation has 441 sample records and passed collection checks. Six invalid
  answers remain in the scoring denominator. See README section 1 for their locations.

Use these collected results directly; do not rerun Ginger's experiments or try to
access her local raw-log paths. Configure your own paths using README section 2.

## Work checklist

1. **Verify the environment and original.** Reuse ACE `82709de` + patch01 and
   the shared data split. Check the original hash and run the shared offline tests
   (README sections 2–3).
2. **Implement `run_calibration.py`.** Use Generator on val250 with the frozen
   original and shared model settings. Save valid per-sample references, report
   unknown IDs, and verify all 250 samples before identifying unused rules.
   Save sanitized outputs and `reference_counts.json` in `calibration/`
   (README section 4.1).
3. **Implement `prepare_targeted_dedup.py`.** Reuse the complete-rule parser and
   deletion functions. Generate targeted deletion, the later-use pruned file,
   and any required random controls; separately review and generate deduplication
   (README sections 4.2–4.3). Freeze selections before test evaluation.
4. **Run and collect new test441 evaluations.** Use `run_train.sh` sequentially,
   then `collect_eval.py` (README sections 5–6). Skip unavailable or identical
   targeted/dedup variants and record why. Do not selectively rerun invalid answers.
5. **Implement `summarize.py`.** Combine Ginger's and Bosen's results using the
   paired analysis and repeated-run requirements in README section 4.4. Save the
   final tables, comparisons, and interpretation in `analysis/`.
6. **Submit and update documentation.** Follow README section 7 for exact filenames
   and checks. Add runnable commands for the three newly implemented scripts and
   record completed/skipped conditions. Ask Ginger to cross-check sample counts,
   deletion counts, and control matching before finalizing the combined analysis.

The three scripts in steps 2, 3, and 5 are not supplied by Ginger; their implementation
is Bosen's work. Keep the common parsing and collection logic shared.

## Random-control selection

- Targeted deletion removes 266 rules: reuse Ginger's three `random_drop_60` results.
- It removes U rules where 0 < U < 266: generate and evaluate
  `random_drop_matched_<U>_s1`, `_s2`, and `_s3`, using seeds 101, 102, and 103.
- U = 0: skip targeted evaluation and record the reason.
- Deduplication-specific matched random controls are not required in this round.

## Where to submit

Use the shared `ace-finer-capstone` branch. Add scripts under
`ace-finer/scripts/playbook_ablation/`. Add results under
`ace-finer/results/playbook_ablation/r1_bs4/`:

- `calibration/`: the 250-sample collection plus `reference_counts.json`.
- `targeted_drop_s1/`, `dedup_s1/`: valid new variants and their collected results.
- `random_drop_matched_<U>_s1/`, `_s2/`, `_s3/`: only when required.
- `pruned_used_only.txt` and `pruned_used_only.transformation.json`: generated
  for later use, without an additional evaluation this round.
- `dedup_review.json`: candidates, manual review, groups, and deletion decisions.
- `skipped_conditions.json`: reasons and evidence for skipped conditions, if any.
- `analysis/summary.csv`, `analysis/comparisons.json`, `analysis/README.md`:
  the combined results and documented analysis.

Each evaluated condition needs the standard playbook, transformation, config,
provenance, predictions, summary, and sanitized usage files listed in README
section 7. Record launch provenance for new runs. Synchronize teammates' changes
before pushing. Full logs remain in your local ACE directory; do not upload prompts,
responses, reasoning, API keys, or `.env`.
