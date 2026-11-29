# FiNER playbook ablation: r1/bs4

## 1. Scope and completed results

Ginger has completed and collected all 13 assigned test441 evaluations. Bosen is
responsible for val250 calibration, targeted deletion, deduplication, any required
count-matched random controls, and the final comparative analysis. This handoff
covers r1/bs4 only. See [HANDOFF_B.md](HANDOFF_B.md) for the work checklist.

| Evaluation | Per-label accuracy | Indices with output issues |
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

Every evaluation has 441 unique sample indices and one recorded call per sample.
Collection checks passed and recomputed metrics match ACE. All six invalid answers
receive zero credit and remain in the scoring denominator; none were selectively
rerun. These are descriptive results, not significance claims.

Bosen's part (completed 2026-11-20):

| Evaluation | Split | Rules | Per-label accuracy | Indices with output issues |
|---|---|---:|---:|---|
| calibration | val250 | 443 | 0.802 (first attempt) | 55 (fixed by the one supplement rerun) |
| targeted_drop_s1 | test441 | 177 | 0.789683 | None |
| dedup_s1 (sensitivity only, see below) | test441 | 442 | 0.785147 | None |

- **Calibration.** Valid references for 250 / 250 samples. 131 rules were cited at least once, so
  **U = 312** were never cited.
- **Targeted drop.** Since U ≥ 266, it deletes 266 rules sampled (seed 101) from the U never-cited
  rules. The controls are Ginger's `random_drop_60_s1/s2/s3`, so no matched controls were needed.
- **Dedup: no confirmed duplicates, so the condition is skipped** (revised 2026-11-20 after Ginger's
  review).
  - 0 exact duplicates; 4 candidate pairs at cosine ≥ 0.90.
  - The first review confirmed `calc-00188` / `calc-00434`. On re-review it was rejected: `calc-00188`
    accepts an exact word match in the window, while `calc-00434` requires a syntactic link. So the two
    rules can give different labels, which fails the agreed criterion.
  - Group coverage and deletion fraction are now 0%.
  - `dedup_review.json` records the revision in `manual_review.revision_history`.
  - `dedup_s1` was evaluated under the first review, with 1 rule deleted. Its review is kept as
    `dedup_s1/dedup_review_at_evaluation.json`, the file its `transformation.json` hash refers to.
  - The run is retained as a single-rule deletion sensitivity result, outside the planned comparisons.
    The test score played no part in the revision.
- **Skipped conditions:** the dedup condition; see `skipped_conditions.json`.
- **Bosen's estimated cost:** $26.86 in total (calibration $7.37 + supplement $0.03, targeted $6.51,
  dedup $12.96).
- **Combined analysis:** paired bootstrap, McNemar and Holm adjustment are in
  [analysis/README.md](analysis/README.md).

## 2. Environment, paths, and frozen original

All repository paths in this document are relative to the shared repository's
`ace-finer` directory unless stated otherwise. Replace the two paths below with
absolute paths on your own machine; set them again in a new terminal.

```bash
export SHARED_DIR="/absolute/path/to/cisco-llm-agent-capstone-finer/ace-finer"
export ACE_DIR="/absolute/path/to/your/existing/ACE"
cd "$SHARED_DIR"
export RESULTS_DIR="$SHARED_DIR/results/playbook_ablation/r1_bs4"
```

Reuse your existing ACE environment: commit `82709de` with patch01 only, without
changes to ACE core code. Use its existing Python environment. If you have no
working environment, follow the setup instructions in [the project README](../../../README.md).

Select the shared 500/250/441 configuration before running experiments:

```bash
bash scripts/use_split.sh
```

| Setting | Required value |
|---|---|
| API / model | Direct OpenAI / `gpt-5-mini` |
| Generation | `--json_mode --max_tokens 16384 --test_workers 20` |
| Formal evaluation | `SPLIT=sub500`, `--mode eval_only` |
| Per-run cost threshold | `LIMIT=30`; a monitoring threshold, not a strict billing cap |
| Test data | `$ACE_DIR/eval/finance/data/finer_test_subset_006_seed42.jsonl` (441 samples) |
| Calibration data | `$ACE_DIR/eval/finance/data/finer_val_250_seed42.jsonl` (250 samples) |

No training is required. The names r1/bs4 describe the original training run.

The frozen playbook to use is `$RESULTS_DIR/original.txt`. Its source is
`results/reflection_rounds/r1_bs4_sub500_noshuf/best_playbook.txt`. Independently
verify the frozen file's SHA256:

```bash
shasum -a 256 "$RESULTS_DIR/original.txt"
```

Expected: `131b048f63bd57a99c09b84eb49478ec9bf7a3d847ed1800f06f1ddf43f34286`.

It contains 443 unique rule IDs; 309 rules have both helpful and harmful counts
set to zero. Zero counts do not mean a rule was never referenced. Rules may span
multiple lines. Generate every variant independently from this original, preserving
retained IDs, section membership, rule text, counts, and order unless the intended
transformation explicitly changes them. Never overwrite the frozen original.

## 3. Existing shared tools

The following tools already exist in `scripts/playbook_ablation/`:

| File | Purpose |
|---|---|
| `prepare_variants.py` | Lossless rule parsing and generation of Original, Tag shuffle, Tag strip, and Random drop variants |
| `collect_eval.py` | Collection and validation of eval-only results by fixed sample index |
| `test_ablation.py` | Offline regression tests for parsing, transformations, collection, and failure handling |

Use the same parser and collector on both sides; script hashes are recorded in
`$RESULTS_DIR/script_versions.json`. Run the offline tests with:

```bash
python3 -m unittest discover -s scripts/playbook_ablation -v
```

The ordinary variants are already included. To reproduce them if needed:

```bash
python3 scripts/playbook_ablation/prepare_variants.py \
  --source "$RESULTS_DIR/original.txt" \
  --output "$RESULTS_DIR"
```

Identical existing files are accepted; different existing content is not overwritten.
Random transformations use seeds 101, 102, and 103 for s1, s2, and s3. Random drop
10% deletes 44 rules and retains 399; Random drop 60% deletes 266 and retains 177.
Tag shuffle reassigns entire count pairs; 224, 217, and 227 rules actually changed
counts in s1, s2, and s3. These are transformation seeds, not model inference seeds.

For targeted deletion and deduplication, import the existing functions from
`prepare_variants.py` into a script in the same directory:

```python
from prepare_variants import parse_playbook, transform

blocks = parse_playbook(source_bytes)
output_bytes, metadata = transform(
    source_bytes, 'drop_ids', deleted_ids=confirmed_ids_to_delete
)
```

`parse_playbook` returns ordered blocks with `raw`, `id`, `section`, `helpful`,
`harmful`, and `body`; non-rule spans have `id=None`. Joining all `raw` strings
reproduces the original exactly. `transform` returns the output bytes and metadata
including hashes and deleted IDs. Save both and add the condition-specific selection
provenance. Do not copy the parser or use line-by-line deletion.

For count-matched controls, use
`transform(source_bytes, 'random_drop', seed=seed, drop_count=U)` for each seed.

## 4. Bosen's implementation and experiment steps

Bosen implemented four scripts under `scripts/playbook_ablation/`:
- `run_calibration.py`
- `prepare_targeted_dedup.py`
- `launch_eval.py`, which writes `launch_provenance.json` and then runs the section 5 command
- `summarize.py`

All of them reuse the shared parser and collector. Run the commands below from the `ace-finer`
directory.

Since the scripts were generalized (Nov 28), they read every playbook-specific value from the
experiment directory (`--exp` / `--output`), instead of having r1 values built in. Those values are
the original hash, rule count, random_drop_60 count and run-name prefix, read from `run_manifest.json`
and `original.txt`. See `results/playbook_ablation/README.md` for running another playbook. These are
the r1/bs4 steps in the current syntax:

```bash
EXP=results/playbook_ablation/r1_bs4
# 4.1 calibration (paid step: run, supplement)
ACE_DIR="$ACE_DIR" python3 scripts/playbook_ablation/run_calibration.py check --exp "$EXP"
ACE_DIR="$ACE_DIR" LIMIT=30 python3 scripts/playbook_ablation/run_calibration.py run --exp "$EXP"
ACE_DIR="$ACE_DIR" python3 scripts/playbook_ablation/run_calibration.py status --exp "$EXP"
ACE_DIR="$ACE_DIR" python3 scripts/playbook_ablation/run_calibration.py collect --exp "$EXP"
ACE_DIR="$ACE_DIR" python3 scripts/playbook_ablation/run_calibration.py references --exp "$EXP"
#   only when references reports broken reference lists (exit 3):
ACE_DIR="$ACE_DIR" LIMIT=30 python3 scripts/playbook_ablation/run_calibration.py supplement --exp "$EXP"
ACE_DIR="$ACE_DIR" python3 scripts/playbook_ablation/run_calibration.py references --exp "$EXP"

# 4.2 targeted drop + pruned file (stdlib)
python3 scripts/playbook_ablation/prepare_targeted_dedup.py targeted --output "$EXP"

# 4.3 dedup (needs sentence-transformers: use the ACE venv). Without --decisions it only screens.
"$ACE_DIR/.venv/bin/python" -I scripts/playbook_ablation/prepare_targeted_dedup.py dedup --output "$EXP"
"$ACE_DIR/.venv/bin/python" -I scripts/playbook_ablation/prepare_targeted_dedup.py dedup --output "$EXP" \
  --decisions "$EXP/dedup_review.json"

# 5 formal evaluations (one at a time), then collect as in section 5
ACE_DIR="$ACE_DIR" python3 scripts/playbook_ablation/launch_eval.py --exp "$EXP" targeted_drop_s1 --approved-budget 26
ACE_DIR="$ACE_DIR" python3 scripts/playbook_ablation/launch_eval.py --exp "$EXP" dedup_s1 --approved-budget 26

# 4.4 combined analysis (stdlib, no API calls)
python3 scripts/playbook_ablation/summarize.py "$EXP" --part-a Ginger --part-b Bosen
```

The r1/bs4 files were produced by the pre-generalization versions (commit `b4a582d`), which took the
same steps without `--exp` and with r1 values built in. Their recorded `script_sha256` values refer
to those versions. The current versions were checked against r1 on a copy of this folder:
- every generated playbook is byte-identical (targeted, pruned);
- `analysis/summary.csv` is byte-identical;
- the JSON outputs differ only in script/parser hashes, the copy's absolute path, and the new
  `experiment` / `targeted_drop_count` / `source_sha256` / `skipped_conditions` fields.

No r1 file was regenerated.

`run_calibration.py`:
- Calls ACE's own `eval.finance.run.main()` with the shared `run_finer.sh` settings and `--mode eval_only`,
  passing val250 in place of test data inside its own process. No ACE file or `sample_config.json` is
  changed.
- The broken-reference policy is fixed in the script and recorded in `reference_counts.json`:
  - broken samples get one supplement rerun with the identical prompt;
  - if any remain broken, targeted selection is blocked.

Dedup:
- Uses `sentence-transformers/all-mpnet-base-v2` (revision `e8c3b32e`) on rule bodies, with a cosine
  threshold of 0.90.
- Rerunning it with `--decisions dedup_review.json` reproduces the files byte for byte.
- With no confirmed pairs, it writes `dedup_review.json` and `skipped_conditions.json` and creates no
  new variant.
- The `launch_eval.py dedup_s1` line above is the command used for the run under the first review.

### 4.1 Collect references on val250

Implement `run_calibration.py` using ACE's Generator and data-processing logic.
Explicitly load val250 and the frozen original. Do not use the default eval-only
entry point, which reads test data. Do not run Reflector or Curator, modify global
`sample_config.json`, or include true labels in Generator input. Use the same model
settings as formal evaluation and implement cost monitoring.

Save each sample's fixed index, referenced IDs, parsing status, and usage. Check
all 250 samples; missing or unparseable references are unknown, not empty reference
lists. Validate IDs against the frozen original and report unknown IDs. Count each
valid rule at most once per sample. Do not classify rules as never referenced on
the basis of incomplete reference coverage: resolve collection issues or explicitly
report that targeted selection is blocked pending valid coverage.

To reuse `collect_eval.py`, the adapter must provide an eval-only log layout:
`run_config.json` with `mode: eval_only` and `config.json_mode: true`,
`detailed_llm_logs/*.json` with `test_eval_<index>` call IDs, and the completion
artifacts `final_results.json` and `test_test_results.json`. The latter contains
`test_results.total` and `test_results.accuracy`. Its test-oriented filename is
only a collector interface; the adapter must actually evaluate val250. Compute
metrics after generation, keeping labels out of model inputs. See the collector
and its regression fixtures for the exact log fields; do not fabricate successful
completion for an incomplete run.

Collect that adapter's results with the same command pattern as section 5, using
`--split val250 --expected 250`, the val250 data file, the frozen original as
`--playbook`, and `$RESULTS_DIR/calibration` as output. Use the actual local adapter
run directory. If passing `--console-log`, it must record genuine successful
completion in the collector's `=== FINISHED ... exit code 0` format.

Also save `calibration/reference_counts.json`: the source and data hashes, valid
reference coverage, unknown IDs, per-rule sample reference counts, and never-referenced
IDs. Record unresolved issues explicitly.

### 4.2 Generate targeted deletion and the pruned playbook

Implement selection in `prepare_targeted_dedup.py`. Let U be the number of rules
never referenced in the completed val250 calibration:

- U ≥ 266: sample 266 of those rules without replacement using seed 101. Reuse
  Ginger's three `random_drop_60` results as controls.
- 0 < U < 266: delete all U rules. Generate three controls deleting U rules uniformly
  from the entire original, with seeds 101, 102, and 103, and evaluate each one.
- U = 0: record that no targeted variant is available; skip its evaluation.

Save the targeted variant under `targeted_drop_s1`. Record calibration hashes,
selection method, seed, candidate IDs, and retained/deleted IDs in the transformation
metadata. Independently generate `$RESULTS_DIR/pruned_used_only.txt` by deleting
all never-referenced rules, with `pruned_used_only.transformation.json` alongside it.
This file is for later work and is not evaluated in this round. If U is zero, record
that the saved pruned file is identical to the original. Do not add an age-based
unused-rule variant.

### 4.3 Generate deduplication

In `prepare_targeted_dedup.py`, check complete rule bodies for exact duplicates,
then screen near-duplicate candidates with a fixed embedding model and a threshold
recorded before inspecting test results (0.90 is the initial suggested threshold).
Record the model/version and similarity method. Manually review whether candidates
have the same applicability conditions, financial meaning, and output labels.

For each confirmed duplicate group, retain the earliest rule in original order and
delete the other complete rules. Do not rewrite or merge text or add counts to the
retained rule. Save candidates, review decisions, confirmed groups, retained IDs,
and deleted IDs in `dedup_review.json`; link it from `dedup_s1/transformation.json`.
Report both group coverage (distinct rules in confirmed groups / 443) and deletion
fraction (deleted rules / 443). Do not change the threshold or groups based on test
scores. If no duplicates are confirmed, record the outcome and skip the identical
variant's evaluation. Deduplication count-matched controls are not required this round.

### 4.4 Evaluate and analyze

Evaluate the valid targeted and dedup variants, plus any required count-matched
controls, using section 5. No reruns of Ginger's completed conditions are needed.

Implement `summarize.py` to read collected results from both contributors. Report:

- Per-label accuracy (primary) and the fraction of samples with all four labels
  correct (secondary), with changes relative to Original.
- Means and variation across Original's three runs and each random condition's
  three variants. Keep individual run results visible.
- Rule counts, token usage, actual deletion fractions, estimated costs, and elapsed
  time, with clear definitions of aggregated values.
- Paired bootstrap comparisons of the primary metric, aligned by `sample_index`.
  When combining repeated runs, preserve the sample grouping; repeated predictions
  are not additional independent test samples. State the baseline and aggregation.
- McNemar comparisons only for the binary all-four-correct outcome. Adjust for
  multiple comparisons or explicitly label significance findings exploratory.

Treat single-run strip, targeted, and dedup results as preliminary. Small changes
need repeated evaluations before strong conclusions. Test results must not guide
repeated changes to rule selection. Save outputs as specified in section 7.

## 5. Launch and collect a formal test441 evaluation

Use this template only after creating the new condition's `playbook.txt` and
`transformation.json`. Set local paths as in section 2. The example names Bosen's
targeted condition; use `dedup_s1` or a matched-control name when appropriate.

```bash
cd "$SHARED_DIR"
CONDITION="targeted_drop_s1"
RUN_NAME="pbabl_r1_bs4_${CONDITION}"
CONDITION_DIR="$RESULTS_DIR/$CONDITION"

SPLIT=sub500 LIMIT=30 \
  bash scripts/run_train.sh "$RUN_NAME" \
  --mode eval_only \
  --initial_playbook_path "$CONDITION_DIR/playbook.txt"
```

`run_train.sh` starts in the background. Run one evaluation at a time. Inspect
`$ACE_DIR/results/finer/$RUN_NAME.log` for `RUN COMPLETE` and a final
`=== FINISHED ... exit code 0` marker. Raw results are under
`$ACE_DIR/results/finer/$RUN_NAME/ace_run_*_finer_eval_only/`. On resuming, inspect
existing runs and collect finished results instead of launching them again.

After completion, in the same terminal (or after resetting the variables):

```bash
python3 scripts/playbook_ablation/collect_eval.py \
  "$ACE_DIR/results/finer/$RUN_NAME" \
  "$CONDITION_DIR" \
  --data "$ACE_DIR/eval/finance/data/finer_test_subset_006_seed42.jsonl" \
  --playbook "$CONDITION_DIR/playbook.txt" \
  --ace-dir "$ACE_DIR" \
  --console-log "$ACE_DIR/results/finer/$RUN_NAME.log"
```

The parent run directory must contain exactly one run; otherwise pass the specific
timestamped run directory. Use `collect_eval.py`, not training-only `collect_run.py`.
The collector requires local raw logs. Ginger's collected results are already in
the shared repository and can be analyzed without her raw logs or computer paths.

## 6. Output fields and completion checks

| Field | Meaning / required check |
|---|---|
| `sample_index` | Fixed zero-based index among nonempty lines of the data JSONL; align by this, not completion order |
| `per_label_accuracy` | Correct labels / (4 × expected samples) |
| `all_labels_correct_rate` | Samples with all four labels correct / expected samples |
| `complete` | Collection is complete and reconciled; does not require every model output to be valid |
| `all_outputs_valid`, `output_issue_indices` | Whether all answer/reference fields are valid, and which samples have issues |
| `bullet_ids=null` | References unavailable or invalid; not evidence of no references |
| `bullet_ids=[]` | Successfully parsed empty reference list |
| `unknown_bullet_ids` | IDs absent from the original; report and exclude from valid reference counts |

For formal results, require `complete=true`, `observed_unique_indices=441`, no
missing or duplicate indices, and `ace_metric_matches=true`. Calibration requires
250 samples and an additional reference-validity check before selecting unused rules.
Investigate missing/duplicate/unreadable logs and metric mismatches; do not silently
choose an attempt or discard a sample. Keep invalid answers in the denominator with
zero credit and do not selectively rerun them. Invalid references alone do not
invalidate an otherwise scoreable answer.

`run_config.json` records settings available in ACE's logs. If `max_tokens` is null,
ACE did not record it; capture actual launch settings in `launch_provenance.json`
before running rather than filling in defaults afterward. Include non-secret launch
arguments, time, model, code/script versions, and data/playbook hashes. Historical
local paths in provenance identify the original machine; readers need not recreate them.

## 7. Submission folders, names, and required files

Commit shared scripts under `ace-finer/scripts/playbook_ablation/` and artifacts
under `ace-finer/results/playbook_ablation/r1_bs4/` on the shared
`ace-finer-capstone` branch. These paths are relative to the repository root.
Synchronize teammates' changes before pushing. Do not overwrite Ginger's results.

Use these names exactly for new artifacts:

| Artifact | Directory / filename under `r1_bs4/` |
|---|---|
| Calibration | `calibration/` |
| Targeted test441 result | `targeted_drop_s1/` |
| Dedup test441 result | `dedup_s1/` |
| Required matched controls | `random_drop_matched_<U>_s1/`, `_s2/`, `_s3/`; replace `<U>` with the actual integer deleted count |
| Later-use pruned file | `pruned_used_only.txt`, `pruned_used_only.transformation.json` |
| Dedup candidate review | `dedup_review.json` |
| Combined analysis | `analysis/summary.csv`, `analysis/comparisons.json`, `analysis/README.md` |
| Skipped variants | `skipped_conditions.json`, listing condition, reason, and supporting counts |

For example, deleting 120 rules requires `random_drop_matched_120_s1`,
`random_drop_matched_120_s2`, and `random_drop_matched_120_s3`, with seeds 101,
102, and 103. Their formal ACE run names are `pbabl_r1_bs4_<condition>`.
Use `pbabl_r1_bs4_calibration` as the local calibration run name. `s1` on targeted
or dedup denotes the first evaluation; it does not imply a seed for deterministic dedup.
Do not create empty result folders or fake metrics for skipped evaluations.

Every evaluated condition directory must contain:

| File | Content / producer |
|---|---|
| `playbook.txt` | Exact playbook supplied to the model |
| `transformation.json` | Source/output hashes, condition, method, seed if applicable, counts, deleted IDs or count mappings, and selection provenance |
| `run_config.json` | Actual settings exported by the collector |
| `provenance.json` | Data/playbook/code/log hashes and run origin exported by the collector |
| `predictions.jsonl` | One row per expected sample: index, prediction, correctness, parsing/reference status, references, and usage |
| `summary.json` | Metrics, coverage/issues, counts, tokens, cost estimate, and timing |
| `llm_usage.sanitized.json` | Per-call sanitized usage and cost information |
| `launch_provenance.json` | Actual launch settings recorded before each new evaluation |

Use the same file names in `calibration/` with 250 prediction rows. Its playbook is
a byte-identical original and its transformation is an identity transformation.
Also include `reference_counts.json` as described in section 4.1. Record script
versions for new runs; preserve the versions associated with existing results.

In `analysis/summary.csv`, use one row per evaluation, keyed by `condition`, with
metrics, rule/deletion counts, tokens, estimated cost, and elapsed time. Put grouped
statistics, paired comparisons, uncertainty estimates, and multiplicity handling
in `analysis/comparisons.json`; document methods, conclusions, and limitations in
`analysis/README.md`. Document the final JSON fields and exact summary command there.

Before submitting, check hashes, retained/deleted counts, sample coverage, metric
agreement, and the pairing between targeted deletion and its random controls.
Update this README with Bosen's completed/skipped conditions and the implemented
script commands. Commit only intended scripts, documentation, playbooks, metadata,
and sanitized outputs. Keep full prompts, responses, reasoning logs, API keys,
`.env`, and other raw logs out of the shared repository.
