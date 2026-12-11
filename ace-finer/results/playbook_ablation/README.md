# Playbook ablation: running another playbook

`r1_bs4/README.md` describes the design, policies and r1/bs4 results. This page lists the steps to
repeat the same ablation on another frozen playbook, such as r0/bs4 or r3/bs20, without changing
any script.

Each experiment gets its own folder `results/playbook_ablation/<experiment>/`. `prepare_variants.py`
creates it. Every later script takes that folder and reads from it:
- the original hash, rule count and random_drop_10/60 counts, from `run_manifest.json`;
- the frozen playbook, `original.txt`.

Run names are `pbabl_<experiment>_<condition>`. Existing folders are never overwritten (`write_once`).

## Sources

| Experiment | Source playbook | SHA256 | Rules | random_drop_10 / 60 (= targeted K) |
|---|---|---|---:|---:|
| r1_bs4 | `results/reflection_rounds/r1_bs4_sub500_noshuf/best_playbook.txt` | `131b048f…` | 443 | 44 / 266 |
| r0_bs4 | `results/reflection_rounds/r0_bs4_sub500_noshuf/best_playbook.txt` | `9f9017f0…` | 292 | 29 / 175 |
| r3_bs20 | `results/batch_size/bs20_sub500_noshuf/best_playbook.txt` | `d0d6db3e…` | 85 | 9 / 51 |

r3/bs20 is the batch-size run with batch size 20 and the default 3 reflection rounds.
Deletion counts round to the nearest integer, with halves rounded up (`prepare_variants.py`).

## Steps (from `ace-finer/`)

```bash
EXP=results/playbook_ablation/r3_bs20
SRC=results/batch_size/bs20_sub500_noshuf/best_playbook.txt

# 1. Variants (Part A conditions + run_manifest.json); the hash is checked against an independent record
python3 scripts/playbook_ablation/prepare_variants.py --source "$SRC" --output "$EXP" \
  --experiment r3_bs20 --expected-sha256 <full SHA256 of $SRC>

# 2. val250 calibration (paid step: run, and supplement only if references exits 3)
ACE_DIR="$ACE_DIR" python3 scripts/playbook_ablation/run_calibration.py check --exp "$EXP"
ACE_DIR="$ACE_DIR" LIMIT=30 python3 scripts/playbook_ablation/run_calibration.py run --exp "$EXP"
ACE_DIR="$ACE_DIR" python3 scripts/playbook_ablation/run_calibration.py collect --exp "$EXP"
ACE_DIR="$ACE_DIR" python3 scripts/playbook_ablation/run_calibration.py references --exp "$EXP"

# 3. Targeted drop (+ matched controls if 0 < U < K, or a skip record if U = 0)
python3 scripts/playbook_ablation/prepare_targeted_dedup.py targeted --output "$EXP"

# 4. Dedup: screen first
"$ACE_DIR/.venv/bin/python" -I scripts/playbook_ablation/prepare_targeted_dedup.py dedup --output "$EXP"
#    no exact duplicates and no candidates -> record the skip:
"$ACE_DIR/.venv/bin/python" -I scripts/playbook_ablation/prepare_targeted_dedup.py dedup --output "$EXP" --write
#    otherwise review every candidate, then:  ... dedup --output "$EXP" --decisions DECISIONS.json

# 5. test441 evaluations, one at a time (paid), each followed by collect_eval.py as in r1_bs4/README.md section 5
ACE_DIR="$ACE_DIR" python3 scripts/playbook_ablation/launch_eval.py --exp "$EXP" targeted_drop_s1 \
  --approved-budget <approved USD>

# 6. Analysis (stdlib, no API calls)
python3 scripts/playbook_ablation/summarize.py "$EXP" --part-a <name> --part-b <name>
```

`summarize.py` builds the planned comparisons from the conditions that exist:
- always: tag_shuffle, tag_strip, random_drop_10 and random_drop_60, each vs original;
- targeted_drop vs original, and vs its controls (random_drop_60, or random_drop_matched_<U> when U < K);
- dedup vs original, only when the review confirmed duplicates.

Holm runs over however many planned comparisons there are. A condition may be absent only if
`skipped_conditions.json` records it. Any other gap stops the script.

## Offline validation (Nov 28, no API calls)

- `test_part_b.py`, 15 tests on synthetic playbooks:
  - every targeted branch (U ≥ K, 0 < U < K, U = 0);
  - dedup confirmed, none, and unreviewed;
  - both skips recorded in one experiment;
  - old and new manifest schemas, and tampered folders;
  - `launch_eval.py --check`;
  - `summarize.py` with 4, 6 and 7 planned comparisons.

  `test_ablation.py` (Ginger) still passes.
- r1/bs4 reproduction on a copy: see `r1_bs4/README.md` section 4. Outputs match apart from the
  new metadata fields.
- r0/bs4 and r3/bs20 end to end, in a scratch folder:
  - `prepare_variants`, then calibration `check`;
  - calibration `run` through ACE's real eval path, with a fake OpenAI transport;
  - `collect` and `references`. For r3, two samples were forced broken, which exercised the
    supplement path;
  - `targeted`, the dedup screen and skip;
  - `launch_eval --check` on all 14 conditions;
  - `summarize` on synthetic test441 results.
- Real dedup screen: **no exact duplicates and no candidates at cosine ≥ 0.90 in r0/bs4 or
  r3/bs20**, so for both the planned dedup condition will be recorded as skipped.

## Optional sequential Part A queue

`run_a_queue.py` runs the 13 manifest conditions sequentially and collects each result
before starting the next. It reads the same `--exp` as the other tools; it does not
run calibration, targeted deletion or deduplication. No r1 cost-estimate file is needed.

From `ace-finer/`, set `ACE_DIR`, `EXP` and `PART_A_BUDGET` to your local ACE checkout,
prepared experiment directory and explicitly approved budget for this Part A queue.

```bash
python3 scripts/playbook_ablation/run_a_queue.py --ace-dir "$ACE_DIR" --exp "$EXP" \
  --approved-budget-usd "$PART_A_BUDGET" --check

# Paid: remove --check only when ready to run the queue.
python3 -u scripts/playbook_ablation/run_a_queue.py --ace-dir "$ACE_DIR" --exp "$EXP" \
  --approved-budget-usd "$PART_A_BUDGET"
```

Keep this terminal open while the queue is running. The default per-run threshold is
$30 (`--limit`), with a $3 reserve (`--reserve-usd`). Before each new launch the queue
requires enough remaining budget for that threshold plus the reserve; this is a
conservative launch rule, not a cost estimate or guaranteed billing cap. Costs are
summed from this experiment's Part A raw logs, including any existing queue smoke run.
Calibration and other Part B costs are separate. Cached-token discounts are not applied.

`--smoke` explicitly enables three additional paid training-split samples using the
frozen original. Without it, no smoke evaluation is launched. `--check` checks the
prepared files and lists run status without changing files or making API calls; it
is not a live API connectivity test. The real launch retains ACE and data checks.

On resume, completed local runs are collected without relaunching. Incomplete/failed
runs, orphaned logs/provenance or collected outputs without raw runs require inspection;
the queue does not silently rerun them. `queue_status.json` records progress and the
reason for stopping. Resume with the same command after resolving the recorded issue.
Existing provenance is never overwritten. Do not run a second launcher for the same
conditions while the queue is active.

`collect_eval.py` needs no change: its fixed val250/test441 data hashes are shared by
all experiments. Historical r1 provenance retains the hash of the queue version used
at the time; Git history preserves that version.

### Queue only selected prepared conditions

Use `--conditions` with `--batch` to run an additional test441 batch, such as targeted
and its count-matched random controls. Supply an independently approved budget for
this batch. The conditions must already have matching playbook and transformation
files. The original Part A manifest and results are not changed.

For example, after setting `ACE_DIR`, `EXP` and `BATCH_BUDGET`:

```bash
python3 -u -B scripts/playbook_ablation/run_a_queue.py \
  --ace-dir "$ACE_DIR" --exp "$EXP" --approved-budget-usd "$BATCH_BUDGET" \
  --limit 10 --batch targeted_matched_150 \
  --conditions targeted_drop_s1 random_drop_matched_150_s1 \
    random_drop_matched_150_s2 random_drop_matched_150_s3 --check
```

Remove `--check` to launch. Progress is saved in
`queue_targeted_matched_150_status.json`; budget settings in
`budget_approval_targeted_matched_150.json`. Costs include only the selected conditions,
including their prior calls on resume, not earlier Part A or calibration costs.
Resume with the same batch name and condition list. The shared experiment lock
prevents two queues from running concurrently. Selected batches do not run smoke tests.
The $10 per-run threshold in this example is a cost-monitor setting, not a model
parameter or hard billing cap; the same $3 reserve and stop-on-error rules apply.
