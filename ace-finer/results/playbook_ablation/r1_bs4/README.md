# r1 / bs4 playbook ablation — A

## Current status (2026-11-18)

A has completed and collected all 13 formal r1/bs4 test441 evaluations. Each evaluation contains 441 unique sample indices with exactly one recorded call per sample, for 5,733 sample records in total. All collector completeness checks passed, and recomputed metrics match ACE.

| Condition | Per-label accuracy | Sample indices with output issues |
|---|---:|---|
| original_s1 | 0.779478 | None |
| original_s2 | 0.781746 | None |
| original_s3 | 0.784580 | None |
| tag_shuffle_s1 | 0.777778 | 235, 364 |
| tag_shuffle_s2 | 0.782880 | None |
| tag_shuffle_s3 | 0.777778 | 235 |
| tag_strip_s1 | 0.783447 | None |
| random_drop_10_s1 | 0.789683 | None |
| random_drop_10_s2 | 0.779478 | None |
| random_drop_10_s3 | 0.786848 | 235 |
| random_drop_60_s1 | 0.776644 | None |
| random_drop_60_s2 | 0.780612 | 76 |
| random_drop_60_s3 | 0.754535 | 235 |

All six invalid outputs remain in predictions.jsonl and receive zero credit in the fixed scoring denominator. Reference information unavailable from these outputs is represented as null.

- Sample 235 in tag_shuffle_s1 and tag_shuffle_s3 consumed 16,384 completion tokens and returned empty content.
- Sample 364 in tag_shuffle_s1, sample 235 in random_drop_10_s3, sample 76 in random_drop_60_s2, and sample 235 in random_drop_60_s3 returned JSON objects with invalid or missing answer and reference fields.
- These failures were retained without selective reruns.

All three Random drop 10% variants retain 399 rules after deleting 44 of 443. All three Random drop 60% variants retain 177 rules after deleting 266 of 443. Their evaluation results are now available alongside the previously shared Original, Shuffle, and Strip results.

The shared collector distinguishes complete (finished coverage and reconciled metrics) from all_outputs_valid (validity of every model output). All six regression tests passed.

The logged-token cost estimate is $146.748823 for the 13 formal evaluations and $146.834314 including the independent API smoke test, using uncached list prices. A's approved total budget is $180.

These are descriptive per-run results. B's calibration, targeted deletion, deduplication, and final comparative statistical analysis remain under B's scope.

## Frozen source and environment

Source: `results/reflection_rounds/r1_bs4_sub500_noshuf/best_playbook.txt`.
SHA256 (B must independently match):

```
131b048f63bd57a99c09b84eb49478ec9bf7a3d847ed1800f06f1ddf43f34286
```

443 unique IDs, 309 with both counters zero, seven sections. `calc-00363` has
continuation lines. Zero counts do not establish absence of references.
`original.txt` and all Original replicate playbooks are byte-identical to source.
Each transformation starts from source independently; original is never rewritten.

ACE checkout: `/Users/gingerzhou/ace-finer-rounds-bs4-20261111`, HEAD
`ae3279e10c74aed8d87b460d0188b9763ed098d7` (82709de + patch01).
Existing `.venv` is reused. Core source remains unchanged. Existing data config
already selects the shared 500/250/441 files; `validation.json` records full hashes.
Formal launch remains from the shared `ace-finer` directory using `run_train.sh`,
OpenAI direct, `gpt-5-mini`, JSON mode, max_tokens 16384, test_workers 20,
`SPLIT=sub500`, `--mode eval_only`, and `LIMIT=30` per evaluation.
The inherited training arguments are inactive in eval-only; r1/bs4 describe the
source training run, not a new training/reflection operation.

## Conditions and cost review

| Condition directories | Seeds | Retained | Deleted | Estimated USD total |
|---|---|---:|---:|---:|
| original_s1, original_s2, original_s3 | no API seed imposed | 443 | 0 | 39.13 |
| tag_shuffle_s1, tag_shuffle_s2, tag_shuffle_s3 | 101, 102, 103 | 443 | 0 | 39.13 |
| tag_strip_s1 | none | 443 | 0 | 12.75 |
| random_drop_10_s1, random_drop_10_s2, random_drop_10_s3 | 101, 102, 103 | 399 | 44 | 35.86 |
| random_drop_60_s1, random_drop_60_s2, random_drop_60_s3 | 101, 102, 103 | 177 | 266 | 19.54 |

Shuffle moves whole (helpful, harmful) pairs. Actually changed bullets: **224,
217, 227**, respectively; no forced derangement. Random sampling is uniform,
without replacement, over the original ordered IDs. Retained rules keep original
order. Actual deletion fractions are 44/443 and 266/443, not exactly 10% and 60%.
Seeds govern transformations only; they are not model inference seeds.

`run_manifest.json` gives all 13 names, playbook paths, seeds, counts and hashes.
`cost_estimate.json` contains per-run estimates. Estimate: **$146.40** total;
historical p95-output scenario: **$157.96**; every call reaching max output would
be about **$309.27** before retries. The latter is a scenario, not expected spend.
Suggested total budget: **$180**, including a 3-sample real API smoke test before
formal tests. Approval was received in chat and recorded in budget_approval.json. LIMIT=30 is not the whole budget.

Pricing checked 2026-11-16: input $0.25/M, output $2/M at
https://developers.openai.com/api/docs/models/gpt-5-mini . No caching discount is
assumed because ACE does not log cached tokens. These are logged-token estimates,
not billing invoices. The estimate uses the 441 historical final-test calls whose
prompts contain the exact frozen original; their filenames are isolated from the
FINAL TEST console phase (validation uses overlapping IDs). Mean output is
2178.73 tokens. New input costs use each variant's o200k_base token-count delta.
No historical accuracy or test answers influenced transformations.

After budget approval, use a sequential queue: wait for the current evaluation's
FINISHED exit marker, inspect all artifacts, collect, then start the next.
Track total spend across this experiment separately from the per-run watcher.
Do not launch a next run if its conservative estimated cost exceeds the remaining
approved budget. Leave room for in-flight requests: watchers are not hard billing
caps. Inspect existing run directories on resume; collect completed runs without
rerunning. Stop for review on partial/failed/duplicate runs instead of overwriting
or blindly retrying a full condition.

Example (only after approval), from shared `ace-finer`:

```bash
ACE_DIR=/Users/gingerzhou/ace-finer-rounds-bs4-20261111 bash scripts/use_split.sh
ACE_DIR=/Users/gingerzhou/ace-finer-rounds-bs4-20261111 SPLIT=sub500 LIMIT=30 \
  bash scripts/run_train.sh pbabl_r1_bs4_original_s1 \
  --mode eval_only \
  --initial_playbook_path "$PWD/results/playbook_ablation/r1_bs4/original_s1/playbook.txt"
```

Record launch timestamp, full non-secret arguments, script hashes, ACE revision
and data hashes before launching. ACE's run_config omits max_tokens; capture the
actual launch setting in separate launch provenance rather than inferring it from
current defaults after a run. All full prompts/responses stay under local ACE.

## Shared tools / interface for B

Both tools use only the Python standard library; no environment rebuild needed.
Run from shared `ace-finer`:

```bash
python3 scripts/playbook_ablation/prepare_variants.py \
  --source results/reflection_rounds/r1_bs4_sub500_noshuf/best_playbook.txt \
  --output results/playbook_ablation/r1_bs4
python3 -m unittest discover -s scripts/playbook_ablation -v

python3 scripts/playbook_ablation/collect_eval.py \
  /Users/gingerzhou/ace-finer-rounds-bs4-20261111/results/finer/pbabl_r1_bs4_original_s1 \
  results/playbook_ablation/r1_bs4/original_s1 \
  --data /Users/gingerzhou/ace-finer-rounds-bs4-20261111/eval/finance/data/finer_test_subset_006_seed42.jsonl \
  --playbook results/playbook_ablation/r1_bs4/original_s1/playbook.txt \
  --ace-dir /Users/gingerzhou/ace-finer-rounds-bs4-20261111 \
  --console-log /Users/gingerzhou/ace-finer-rounds-bs4-20261111/results/finer/pbabl_r1_bs4_original_s1.log
```

`prepare_variants.parse_playbook(bytes)` returns ordered `Block` objects:
`raw`, `id`, `section`, `helpful`, `harmful`, `body`. Non-bullet spans have `id=None`.
Joining all `raw` strings reproduces the file exactly, including newline style.
`body` includes continuation lines and trailing separators. Section headers are
separate spans. `transform(source_bytes, 'drop_ids', deleted_ids=[...])` is available
for B to reuse; it validates IDs and preserves complete remaining blocks. Do not
copy the parser or use ACE's linewise BulletpointAnalyzer to write final variants.
The r1 CLI is deliberately pinned to this source hash and counts.

Collector accepts an exact ACE timestamped run directory or a parent containing
exactly one run. Training/offline logs are rejected because they reuse indices.
For B's own val calibration adapter, use `--split val250 --expected 250` and the
shared val250 JSONL, emitting the same run_config envelope (`mode: eval_only`,
`config.json_mode: true`), call IDs `test_eval_<index>`, detailed-log schema and
completion artifacts. This is an **adapter format**, not advice to run ACE's
default test-data entry point for calibration. `parsed_response(record)` and
`score(answer, target)` may also be imported directly. Only B implements calibration.
`--split smoke --expected N` allows an explicitly separate small fixture.

## Output schema 1.0

Each condition already contains `playbook.txt` and `transformation.json`.
The latter records source/output SHA256, seed, deleted IDs/count/fraction,
count mappings (shuffle), number actually changed, and parser hash.
After execution, collector produces:

- `predictions.jsonl`: one row per fixed **0-based nonempty JSONL index**, even on
  failure. Fields include `sample_index`, `sample_sha256`, `final_answer`, `target`,
  `label_correct` (four booleans), `correct_labels`, `label_count`,
  `predicted_label_count`, `all_correct`, `parse_status`, `bullet_ids`,
  `bullet_ids_status`, `unknown_bullet_ids`, `call_count`, `call_files`, and tokens.
- `summary.json`: fixed-denominator per-label and all-four accuracy, all missing/
  duplicate/failed indices, parsing counts, unknown references, completion and
  ACE metric reconciliation, bullets, deletion fraction, logged tokens, call
  counts, estimated cost, logged wall-clock span and summed call time.
- `llm_usage.sanitized.json`: schema version, prices and `calls` list containing
  filename/hash, index, role/model, tokens, duration, known-usage flag and cost.
- `run_config.json`: allowlisted actual ACE settings. `max_tokens=null` means ACE
  omitted it; consult the launch provenance. Never report a default as observed.
- `provenance.json`: source log/config/parser/collector and data/playbook hashes,
  local source path, optional ACE revision at collection, pricing and index policy.

No full prompt, response, reasoning or exception text, environment or API key is
exported. `final_answer` only is intentionally retained as the requested prediction.
Accuracy lowercases/strips taxonomy labels, truncates extra labels and pads missing
ones, matching ACE FiNER behavior without executing model-provided text.
Malformed JSON/failures/missing calls/ambiguous duplicates score zero in the fixed
denominator; they never silently disappear. Do not use `complete=false` for final
inference. Duplicates are not automatically resolved by choosing an attempt.
`bullet_ids=null` means unavailable/invalid; `[]` means valid JSON explicitly
reported no references. Unknown IDs are reported independently and do not by
themselves invalidate answer accuracy. B must not count them as valid references.

Exit 0 requires final artifacts, complete coverage, no duplicate/unreadable/foreign
logs, known usage and ACE metric agreement; with console log,
also a successful FINISHED marker; with `--ace-dir`, exact prompt verification.
Otherwise output still contains every expected row and exit status is 2. Collector
can refresh incomplete artifacts for the same local run; it refuses to mix runs.
Call token totals exclude unlogged retries/unknown usage. `complete` is collection
integrity, not confirmation of an API invoice or an assertion that citations exist.

## Validation and handoff status

- Six offline regression tests pass (multiline/CRLF, deterministic transformations,
  duplicate IDs, completion-order independence, missing/failed/invalid/duplicate
  calls, unknown references, sanitized output, rejection of training/wrong size).
- `validation.json`: all 13 transformations, exact body/section/order invariants,
  frozen source, environment and data hashes.
- `offline_smoke.json`: installed ACE Generator + DataProcessor + concurrent
  evaluator, three training-split samples, fake transport, zero API calls.
- `historical_replay_validation.json`: isolated historical final test441 logs
  replayed through a synthetic eval-only envelope solely for collector validation.
  All 441 prompts match exactly; metrics match ACE. It is NOT a new evaluation.
- Real API smoke: passed (3 samples, estimated $0.08549025).
- All 13 formal evaluations have been completed, collected, and checked.
  Each contains 441 unique sample indices with exactly one recorded call per sample.

B handoff: `HANDOFF_B.md`. Script versions: `script_versions.json`.
Collected results are available for all 13 A conditions, including all six
Random drop evaluations. See Current status above for metrics and output issues.

## Collection policy clarification (1.1, during r1 validation)

`complete` means the evaluation finished and all expected indices were collected
unambiguously, usage is known, prompts match and the fixed-denominator metrics
agree with ACE. It does **not** require the model to succeed on every sample.
`all_outputs_valid` and `output_issue_indices` separately expose invalid/empty
answers or reference fields. Such outputs stay in predictions.jsonl, with zero
answer credit and unavailable references represented by null. They are not
rerun or dropped. Missing/duplicate logs and metric mismatches still stop the queue.

The first shuffle run exposed an overly strict completion gate: it had 441 calls,
but index 235 had an empty response after 16,384 output tokens and index 364
lacked valid answer/reference fields. Both already scored zero in ACE and the
collector. The queue paused; the completion gate was clarified without changing
any predictions, metrics, playbooks or model settings. Six regression tests now
include this case. This avoids selectively rerunning naturally failed outputs.
