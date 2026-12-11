# ACE on FiNER (capstone)

This folder holds everything for our ACE experiments on FiNER: the setup every run must use, the scripts, the shared data split, the results and the issues we found along the way. Every experiment changes only the parameter it tests, so results are directly comparable.

Last updated: Nov 26, 2026.

## Status

| Experiment | Setting | Status |
|---|---|---|
| Batch size sweep | bs = 4, 10, 20 (3 reflection rounds) | Done: [`results/batch_size/`](results/batch_size/README.md) |
| Reflection-round sweep | rounds = 0, 1, 3, 5 (batch size 4) | Done: [`results/reflection_rounds/`](results/reflection_rounds/README.md) |
| Batch size 1 (ACE default) | — | Not feasible: runs out of context around step 250 (see Findings) |
| Zero-shot baseline | empty playbook, test set | Comes free with every training run; reported as mean and variation across runs |
| Playbook ablations (Part 2) | r1/bs4 playbook: tag shuffle / strip, random drop 10% / 60%, targeted drop, dedup | Done: [`results/playbook_ablation/r1_bs4/`](results/playbook_ablation/r1_bs4/README.md) |
| Small-model transfer (Part 3) | Qwen3.5-9B: no playbook, full, pruned, compressed r1/bs4 playbook | Done: [`results/small_model/`](results/small_model/README.md) |

## How we got here

- **Oct 2026, AppWorld.** We first ran ACE on AppWorld. That version of ACE has no reflection-rounds parameter, does not use the helpful/harmful counters, and its Curator only adds rules, so several design choices we wanted to test could not be varied there.
- **Nov 4.** We moved the design-choice experiments to FiNER on the official ACE repo, where these mechanisms exist, and agreed that everyone must run the same code.
- **Nov 7.** GPT-5 mini needs a small patch (it rejects `temperature=0`). Smoke tests showed that in ACE's default setting the Generator's cited rule IDs are never parsed. We fixed this by turning on ACE's built-in `json_mode`.
- **Nov 8.** Pinned ACE to commit `82709de`, which rewrote the batched Curator; older checkouts give different batch-size results. Cut a shared data subset (first 300 / 150, then 500 / 250 to give larger batches enough Curator updates). Dropped patch 02, since `json_mode` makes it unnecessary. Added scripts that check code version, patch and data before every run.
- **Nov 8–9.** Ran batch size 4 and 10 (3 reflection rounds). Both improved test accuracy by +2.7 pp.
- **Nov 9–10.** Batch size 1 runs (0 and 1 reflection rounds) stopped around step 250: the prompt exceeded GPT-5 mini's 272k-token input limit because the playbook kept growing.
- **Nov 10–11.** Revised plan: batch size sweep 4 / 10 / 20; reflection-round sweep at batch size 4, the closest feasible setting to ACE's default; report batch size 1 running out of context as a finding. The zero-shot baseline is taken from each run's own initial evaluation.
- **Nov 11–14.** Batch size 20 and reflection rounds 0, 1 and 5 done. Every setting improves over its own zero-shot evaluation (+2.7 to +5.0 pp), but the differences between settings are within run-to-run noise.
- **Nov 16.** Small model: Qwen3.5-9B on Together. In thinking mode at `temperature=0` it loops until the output limit (40–49% no answer), so patch 03 turns thinking off for the together provider.
- **Nov 17–20.** Playbook ablations on the r1/bs4 playbook with GPT-5 mini. Helpful/harmful counts make no measurable difference; deleting 60% of rules at random hurts, deleting rules never cited on val250 does not; no confirmed duplicates.
- **Nov 25–26.** Small-model ladder on the same r1/bs4 playbook, with repeats: the full playbook helps Qwen3.5-9B (+5.2 pp), the pruned one keeps most of that, the 20-rule compressed one none of it.

## Setup (all runs)

- **Code:** official ACE, https://github.com/ace-agent/ace, commit `82709de` (2026-08-24), plus two patches that only change API parameters, not ACE logic. `patches/01-gpt5-temperature.patch`: ACE always sends `temperature=0.0`, which GPT-5 models reject, so the patch drops it for `gpt-5*` models. `patches/03-together-no-thinking.patch` (small-model transfer only): Qwen3.5 on Together runs in thinking mode by default; at temperature 0 it loops until the 16,384-token limit and mixes its reasoning into the answer (40–49% of test items had no answer), so the patch turns thinking off for `--api_provider together`. It has no effect on GPT-5 mini runs, which use `openai`. See `results/small_model/README.md`.
- **Model:** GPT-5 mini for Generator, Reflector and Curator, OpenAI API (not OpenRouter), default temperature, no seed.
- **Data:** FiNER train 500 / val 250 (sampled once with seed 42) / test 441 (full official set). See [Data split](#data-split).
- **Training:** offline, 1 epoch, ground-truth feedback, empty initial playbook, `curator_frequency=1`.
- **Shared flags** (`scripts/run_finer.sh`): `--json_mode`, `--max_tokens 16384`, `--max_num_rounds 3`, `--eval_steps 100`, `--save_steps 50`, `--test_workers 20`.
- **Added per experiment:** `--batch_size N --no-augmented_shuffling` (shuffling off for every run with batch size > 1; ACE's default is on), and `--max_num_rounds R` for the rounds sweep.
- **Left at ACE defaults:** de-duplication off (`use_bulletpoint_analyzer=false`), `playbook_token_budget=80000` (prompt hint only), `curator_batch_size` and `curator_num_groups`.
- **Evaluation:** validation every 100 steps; the final test uses the playbook with the best validation accuracy. Metric: ACE's default FiNER accuracy.
- **Repeats:** one run per configuration so far.

## How to run

```bash
# once: ACE 82709de + patches 01, 03 + uv sync, and copy your OpenAI key
bash scripts/setup_ace.sh /path/to/ace-finer-work /path/to/.env

# once: point ACE at the shared 500 / 250 / 441 split (checks file hashes)
ACE_DIR=/path/to/ace-finer-work bash scripts/use_split.sh

# one run (example: reflection rounds = 5 at batch size 4)
ACE_DIR=/path/to/ace-finer-work SPLIT=sub500 LIMIT=200 \
  bash scripts/run_train.sh r5_bs4_sub500_noshuf --batch_size 4 --no-augmented_shuffling --max_num_rounds 5

# several runs back to back, unattended
ACE_DIR=/path/to/ace-finer-work SPLIT=sub500 LIMIT=200 nohup caffeinate -dims bash scripts/run_queue.sh \
  "bs20_sub500_noshuf --batch_size 20 --no-augmented_shuffling" > queue.log 2>&1 &

# after a run finishes: copy the reviewable outputs into this repo
python3 scripts/collect_run.py /path/to/ace-finer-work/results/finer/NAME results/<group>/NAME
```

- `run_train.sh` refuses to start unless the ACE commit, patch 01 (and no patch 02), the API key and all data hashes are correct. It runs in the background with `caffeinate` (no idle sleep) and `nohup` (survives closing the terminal), plus a cost watch that stops the run above `LIMIT`. Log: `$ACE_DIR/results/finer/NAME.log`.
- A batch size 4 run takes ~9.5 h. Keep the laptop plugged in and the lid open.
- Use `LIMIT=200` per run.
- Do not commit `detailed_llm_logs/` (about 1 GB per run). `collect_run.py` leaves it out.

## Findings along the way

### 1. Rule-usage tracking was off by default

The Generator is asked to cite the playbook rules it used as `"bullet_ids": ["xxx-00001", ...]`, so the Reflector can tag them helpful or harmful. With `json_mode` off (ACE's default), these IDs are parsed with the regex `\[([a-z]{3,}-\d{5})\]`, which expects `[xxx-00001]` without quotes, so it never matches.

Our earlier FiNER runs (gpt-4o-mini, `json_mode` off), checked with `scripts/check_old_runs.py`:

| Run | Generator calls citing rule IDs | Captured by the default parser | Usage-log entries with rule IDs |
|---|---|---|---|
| online, rounds=1 | 1049 / 1226 | 0 | 0 / 538 |
| online, rounds=0 | 767 / 882 | 0 | 0 / 504 |
| online, bs=4 | 1079 / 1244 | 0 | 0 / 520 |
| offline, bs=4 | 439 / 1151 | 0 | 0 / 493 |

With `json_mode` on, rule IDs were captured for 738 / 743 (bs=4) and 719 / 733 (bs=10) training samples. `json_mode` is a built-in ACE option; the prompts already ask for JSON, so it only enforces valid JSON output. We don't know whether the paper's runs used it.

### 2. GPT-5 mini needs a larger output limit

GPT-5 mini counts reasoning tokens toward the output limit. In the smoke test one call used 4,116 output tokens, above ACE's default of 4,096, so we set `--max_tokens 16384`. Even so, 5 of ~8,650 calls in the bs=4 and bs=10 runs hit 16,384 tokens and returned empty responses (effect on reported accuracy at most ~0.2 pp).

### 3. The playbook grows until it outgrows the context window

The whole playbook goes into every prompt, and it keeps growing:

| | Step 100 | Step 300 | Step 500 |
|---|---|---|---|
| bs=4 playbook | 22k tokens | 76k | 125k |
| bs=10 playbook | 12k tokens | 38k | 61k |

- With batch size 1, the Curator updates after every sample and the prompt passes GPT-5 mini's 272k-token input limit around step 250. This happened with both 0 and 1 reflection rounds, so it comes from playbook growth, not reflection.
- With bs=4, validation accuracy peaked at step 300 and then declined as the playbook kept growing; bs=10 was still improving at step 500.
- `playbook_token_budget=80000` is only passed to the Curator as a prompt hint and is not enforced.
- The released code includes the embedding-based de-duplication from the paper (`--use_bulletpoint_analyzer`), but it is off by default and we did not enable it. We couldn't find the length-triggered pruning described in the paper's appendix (A.6) in the released implementation.
- GPT-5 mini writes much longer rules than gpt-4o-mini did in our earlier runs (rough estimate from text length):

| Model | Run | Rules | Avg. tokens per rule |
|---|---|---|---|
| gpt-4o-mini | earlier online runs (bs=1, 4, 8) | 400–860 | ~52–65 |
| GPT-5 mini | bs=10 | 324 | ~226 |
| GPT-5 mini | bs=4 | 462 | ~303 |

### 4. Validation timing depends on batch size

Validation only runs at batch boundaries where the step count is a multiple of `eval_steps=100`. Batch sizes 4, 10 and 20 divide 100 and 500, so they all validate at steps 100–500. Sizes such as 8 or 16 would validate less often and pick the best playbook from fewer checkpoints.

### 5. Zero-shot accuracy varies between runs

Each training run starts with a zero-shot evaluation (empty playbook) under identical settings. The two runs so far gave 0.749 and 0.738, so we compare the gain within each run and will report the mean and variation across all runs as the common baseline.

## Cost (measured)

Later steps cost more than early ones because the playbook is in every prompt.

- bs=4, 500 / 250 / 441: ~$85, 9.5 h
- bs=10, 500 / 250 / 441: ~$49, 3.7 h
- Zero-shot evaluation (441 test, empty playbook): ~$1.45, included at the start of every training run

Estimated from logged tokens at list price without prompt caching, so the real charge is lower.

## Data split

| Split | File | Samples | sha256 (first 8) |
|---|---|---|---|
| train | `data/finer_train_500_seed42.jsonl` | 500 of the official 1000 | `d7fcd940` |
| val | `data/finer_val_250_seed42.jsonl` | 250 of the official 500 | `be8225ce` |
| test | ACE's `finer_test_subset_006_seed42.jsonl` (full official test set) | 441 | `f6a13de6` |

- Cut once with `scripts/make_split.py ... 500 250`: `random.seed(42)`, sampling without replacement, original order kept. Do not re-cut.
- Source files are ACE's official `finer_train_batched_1000_samples.jsonl` (`2b8d194e`) and `finer_val_batched_500_samples.jsonl` (`80ef2f05`) at `82709de`. `SPLIT=full` in `run_train.sh` uses these instead.
- `data/finer_train_300_seed42.jsonl` and `data/finer_val_150_seed42.jsonl` are an earlier 300 / 150 cut and are not used.

## Smoke test (Nov 7)

20 train / 10 val / 10 test, GPT-5 mini, offline, bs=1 (`scripts/run_smoke.sh`, outputs in `results/smoke/`).

| | json_mode off + patch 02 | json_mode on |
|---|---|---|
| Samples with rule IDs captured | 31 / 32 | 33 / 34 |
| Rules with helpful/harmful > 0 | 28 / 79 | 34 / 87 |
| Empty responses | 0 | 0 |

Both fixed the parsing problem; we kept `json_mode` because it is a built-in ACE option and needs no code change.

## Folder contents

- `patches/`: `01-gpt5-temperature.patch` (used), `03-together-no-thinking.patch` (used for Qwen3.5 transfer runs), `02-bullet-id-regex.patch` (not used)
- `data/`: the shared train / val subsets
- `scripts/`: `setup_ace.sh`, `use_split.sh`, `run_finer.sh` (shared settings), `run_train.sh` (checks + unattended run), `run_queue.sh`, `cost_watch_finer.py`, `collect_run.py`, `make_split.py`, `run_smoke.sh`, `check_smoke.py`, `check_old_runs.py`
- `results/batch_size/`: batch size runs, with their own README
- `results/smoke/`: smoke test outputs
