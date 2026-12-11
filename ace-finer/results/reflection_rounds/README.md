# Reflection rounds sweep (FiNER, GPT-5 mini, batch size 4)

One run per setting. `max_num_rounds` is the only setting that changes.

| Setting | Run folder | Run by | Date |
|---|---|---|---|
| `max_num_rounds = 0` | `r0_bs4_sub500_noshuf/` | qiyangz1 | Nov 11, 2026 |
| `max_num_rounds = 1` | `r1_bs4_sub500_noshuf/` | qiyangz1 | Nov 12, 2026 |
| `max_num_rounds = 3` | `../batch_size/bs4_sub500_noshuf/` (shared with the batch size sweep) | Yuwei | Nov 8, 2026 |
| `max_num_rounds = 5` | `r5_bs4_sub500_noshuf/` | Bosen | Nov 13–14, 2026 |

## Setup

Shared settings from `scripts/run_finer.sh`, started with `scripts/run_train.sh`:

- ACE `82709de` + patch 01 only
- gpt-5-mini for Generator, Reflector and Curator, OpenAI direct
- offline, 1 epoch, `--batch_size 4 --no-augmented_shuffling`, `eval_steps=100`, `save_steps=50`, `test_workers=20`
- `--json_mode`, `--max_tokens 16384`, ground truth visible to the Reflector (no `--no_ground_truth`)
- Data: train 500 / val 250 (seed 42, `SPLIT=sub500`) / test 441 (full official set)

**Control check.** The r5 command was resolved with ACE's own argument parser and compared with the committed `run_config.json` of r0, r1 and r3. All 23 recorded settings are identical except `max_num_rounds`.

## What `max_num_rounds` does (ACE `ace/ace_batch.py`)

For each training sample the Generator answers first.
- **Wrong answer:** up to `max_num_rounds` rounds of *Reflector → Generator answers again*, stopping as soon as the answer is correct.
- **Correct answer:** the Reflector runs once to tag helpful bullets.
- **The Curator** updates the playbook after every batch in all settings.
- **With `max_num_rounds = 0`,** wrong answers get no reflection at all. The Curator still runs, but gets no reflection for those samples. So depth 0 means "no reflection on mistakes", not "no Reflector".
- **The Reflector sees the true labels** in all runs.

## Results

| Rounds | Test before training | Test after training | Gain | Fully correct samples | Best val (step) | Playbook at step 500 | LLM calls | Est. cost* | Runtime |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 0.7364 | 0.7681 | +3.17 pp | 175 → 204 | 0.796 (200) | 122k tokens / 581 bullets | 3,740 | $68.56 | 6.6 h |
| 1 | 0.7313 | 0.7812 | **+4.99 pp** | 171 → 210 | **0.804** (500) | 99k / 443 | 4,262 | $72.37 | 7.2 h |
| 3 | 0.7494 | 0.7766 | +2.72 pp | 183 → 210 | 0.798 (300) | 125k / 462 | 4,432 | $85.45 | 9.5 h |
| 5 | 0.7500 | **0.7891** | +3.91 pp | 187 → **216** | 0.801 (500) | 103k / 451 | 4,489 | $75.04 | 9.5 h |

\* Estimated from logged tokens at GPT-5 mini list price. ACE does not log prompt-caching discounts, so the real charge is lower.

- **Accuracy** is ACE's default per-label accuracy over 441 samples × 4 labels.
- **"Test after training"** uses the playbook with the best validation accuracy.
- **"Test before training"** is each run's own zero-shot evaluation with the empty playbook. Across these 4 runs it ranges from 0.7313 to 0.7500 (mean 0.7418), a 1.9 pp spread with no learning involved.

### Validation accuracy during training

| Step | r0 | r1 | r3 | r5 |
|---|---|---|---|---|
| 100 | 0.761 | 0.787 | 0.786 | 0.789 |
| 200 | **0.796** | 0.786 | 0.795 | 0.791 |
| 300 | 0.780 | 0.784 | **0.798** | 0.794 |
| 400 | 0.771 | 0.790 | 0.785 | 0.800 |
| 500 | 0.769 | **0.804** | 0.779 | **0.801** |

### Paired comparisons on the 441 test samples (fully correct samples)

| Comparison | Only the first is correct | Only the second is correct | Net | Two-sided sign test |
|---|---|---|---|---|
| r5 after vs r5 before training | 68 | 39 | +29 | p = 0.007 |
| r3 after vs r3 before training | 58 | 31 | +27 | p = 0.006 |
| r5 after vs r3 after | 29 | 23 | +6 | p = 0.49 |
| r5 after vs r1 after | 33 | 27 | +6 | p = 0.52 |
| r5 after vs r0 after | 42 | 30 | +12 | p = 0.20 |

Within each run, training helps clearly. Between the rounds settings, the per-sample differences are not distinguishable from noise.

### How many reflection rounds were actually used (training)

| Rounds cap | Wrong first answers | Reflection rounds run | Samples by rounds used (1 / 2 / 3 / 4 / 5) | Samples that used every allowed round |
|---|---|---|---|---|
| 0 | 267 / 500 | 0 | — | — |
| 1 | 255 / 500 | 255 | 255 | 255 |
| 3 | 257 / 500 | 341 | 203 / 24 / 30 | 30 |
| 5 | 242 / 500 | 362 | 196 / 16 / 6 / 4 / 20 | 20 |

A sample stops early once its new answer is correct.

## What we see

Observations, measured:
- **Higher caps are barely used.** About 80% of wrong answers stop after one round, because the second answer is already correct. Raising the cap from 3 to 5 added only 21 reflection rounds (341 → 362), and only 20 samples used all 5. With the true label visible to the Reflector, one round is usually enough to fix the answer.
- **Cost and runtime follow playbook size, not the number of rounds.** The playbook is in every Generator and Curator prompt. The Reflector prompt does not include the full playbook, so all reflection calls together make up only about 1% of prompt tokens. r5 cost less than r3 ($75 vs $85) because its playbook was smaller at the end (103k vs 125k tokens). Both took 9.5 h.
- **r0 grows the largest playbook** (581 bullets) and has the lowest final test score (0.768). Its validation peaks early, at step 200, and then declines. r1 and r5 are still rising at step 500; r3 peaks at step 300.
- **r5 has the highest final test score (0.789) and r1 the largest gain (+4.99 pp).** But the zero-shot score alone varies by 1.9 pp across runs, and the paired per-sample differences between settings are not significant (p ≥ 0.2).

Interpretation, with one run per setting:
- Some reflection (≥ 1 round) looks better than none on final score and playbook size.
- Beyond one round there is no clear trend: 1, 3 and 5 rounds are within noise of each other.
- More seeds would be needed to separate them.

## Files (per run folder)

Same layout as `../batch_size/`:
- `summary.json`
- ACE's own outputs: `final_results.json`, `train_results.json`, `val_results.json`, `initial_test_results.json`, `final_test_results.json`, `pre_train_post_train_results.json`, `run_config.json`
- `best_playbook.txt`, `final_playbook.txt`, `intermediate_playbooks/`
- `curator_operations_diff.jsonl`, `bullet_usage_log.jsonl.gz`
- `llm_usage.sanitized.json` (no prompts or responses)
- `run_info.txt`

`detailed_llm_logs/` is not committed.

**r5 details:**
- ACE commit `58dfa95` (82709de + patch 01; git tree `28ca2ac9`, the same content as the other checkouts)
- Started Nov 13, 15:46; finished Nov 14, 01:18 with exit code 0
- 0 Curator failures, 0 empty responses, 0 failed calls or retries

## Reproduce r5

```bash
bash scripts/setup_ace.sh /path/to/ace-finer-team /path/to/.env
ACE_DIR=/path/to/ace-finer-team bash scripts/use_split.sh
ACE_DIR=/path/to/ace-finer-team SPLIT=sub500 LIMIT=200 \
  bash scripts/run_train.sh r5_bs4_sub500_noshuf --batch_size 4 --no-augmented_shuffling --max_num_rounds 5
python3 scripts/collect_run.py /path/to/ace-finer-team/results/finer/r5_bs4_sub500_noshuf results/reflection_rounds/r5_bs4_sub500_noshuf
```
