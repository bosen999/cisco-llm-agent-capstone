# A → B: r1/bs4 tools and completed A results handoff

Original SHA256 must match independently:
`131b048f63bd57a99c09b84eb49478ec9bf7a3d847ed1800f06f1ddf43f34286`.
443 unique rules; 309 zero-count rules; multiline `calc-00363` preserved.

Use the same files under `scripts/playbook_ablation/`; see `script_versions.json`.
`prepare_variants.py` exposes `parse_playbook(bytes)` and
`transform(bytes, 'drop_ids', deleted_ids=[...])` for B's complete-block deletions.
The CLI generates A's independent original/shuffle/strip/random controls; rerunning
identical inputs is safe, differing existing files are never overwritten.

Use `collect_eval.py RUN_DIR CONDITION_DIR --data JSONL --playbook TXT --ace-dir ACE`
(and `--console-log LOG` for formal runs). Default is verified test441;
val adapter uses `--split val250 --expected 250`. See README for the adapter's
required eval-only envelope and `test_eval_<index>` log IDs. B must explicitly
load val250 rather than using ACE's default eval-only test-data entry point.

`predictions.jsonl` has fixed `sample_index`, prediction, four correctness flags,
parse/reference status, references and call count/tokens. `bullet_ids=null` is
unknown/unparseable, not unreferenced; `[]` is a successfully parsed empty list.
Missing and duplicate indices remain visible. No prompt/response/reasoning is exported.
`summary.json`, sanitized usage, config and provenance are produced by collection.
Schema and failure handling are documented in README. Do not use collect_run.py.

Controls live at `results/playbook_ablation/r1_bs4/random_drop_10_s{1,2,3}` and
`random_drop_60_s{1,2,3}` (seeds 101/102/103; 44/266 deletions). Shuffle counts
actually changed: 224/217/227. Complete source/output hashes and deletion maps
are in each `transformation.json`; `run_manifest.json` lists all 13 A conditions.
Reuse 60% controls if targeted deletes 266; other matching counts are B's scope.

A has completed all 13 assigned r1/bs4 test441 evaluations: Original ×3, Tag shuffle ×3, Tag strip ×1, Random drop 10% ×3, and Random drop 60% ×3.

Every evaluation contains 441 unique sample indices with exactly one recorded call per sample. Collection checks passed and recomputed metrics match ACE. All six invalid outputs remain in the results and scoring denominator. Their conditions, indices, and failure types are documented in README.md.

The six Random drop evaluation results are now available. B can reuse random_drop_60_s1/s2/s3 as controls when targeted deletion removes 266 rules. Other deletion counts require the count-matched controls specified in the shared experiment plan.

B should continue following the previously shared two-person experiment plan and reuse the parsing and collection logic in scripts/playbook_ablation/. See this file and README.md for interfaces and output fields, and script_versions.json for script hashes.

Collection policy 1.1: complete means finished coverage and reconciled metrics.
all_outputs_valid and output_issue_indices separately flag failed model outputs,
which remain in the fixed denominator. No selective reruns. See README clarification.
