# A → B: r1/bs4 tools and partial results handoff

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

A's handoff currently includes the shared parsing and collection scripts, the frozen original, all standard variant files, and seven formal evaluation results: Original ×3, Tag shuffle ×3, and Tag strip ×1.

Each evaluation contains 441 unique sample indices. Invalid outputs remain in the results and the scoring denominator; details are recorded in README.md in this directory. The collector reports collection completeness through complete and output validity through all_outputs_valid. A null bullet_ids value indicates unavailable reference information.

The six Random drop evaluations remain pending, and A will provide their results later. Their playbook.txt and transformation.json files are already available.

B should follow the previously shared two-person experiment plan and reuse the parsing and collection logic in scripts/playbook_ablation/. See this file and the accompanying README.md for interfaces and output fields, and script_versions.json for script hashes.

Collection policy 1.1: complete means finished coverage and reconciled metrics.
all_outputs_valid and output_issue_indices separately flag failed model outputs,
which remain in the fixed denominator. No selective reruns. See README clarification.
