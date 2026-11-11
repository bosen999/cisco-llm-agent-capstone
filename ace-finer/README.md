# ACE on FiNER (capstone setup)

All FiNER experiments use this setup. Each experiment changes only the parameter it tests.

## Code

- Official ACE repo: https://github.com/ace-agent/ace, commit `82709de` (2026-08-24)
- Note: `82709de` rewrote the batched Curator (batch_size > 1) into a ComBEE-style propose-and-reduce step. Older checkouts such as `bcb7cea` give different batch-size results, so everyone must use `82709de`.
- Our changes are in `patches/`:
  - `01-gpt5-temperature.patch` (required): ACE always sends `temperature=0.0`. GPT-5 models only accept the default temperature, so we drop it for `gpt-5*` models. No change to ACE logic.
  - `02-bullet-id-regex.patch` (not used): fixes the bullet-ID regex used when `json_mode` is off. Since all runs use `json_mode`, the team applies patch 01 only (decided Nov 8, 2026). With json_mode on, the regex is only a fallback when JSON parsing fails.

Setup:

```bash
git clone https://github.com/ace-agent/ace.git && cd ace
git checkout -b capstone 82709de
git apply /path/to/ace-finer/patches/01-gpt5-temperature.patch
git commit -am "Apply capstone patch 01"
uv sync
cp .env.example .env   # add OPENAI_API_KEY, never commit .env
```

## Running

```bash
bash scripts/setup_ace.sh /path/to/ace-finer-work /path/to/.env      # once: ACE 82709de + patch 01 + uv sync
ACE_DIR=/path/to/ace-finer-work SPLIT=full LIMIT=300 \
  bash scripts/run_train.sh bs8_full_noshuf_s1 --batch_size 8 --no-augmented_shuffling
```

`run_train.sh` checks the ACE commit, patch 01 (and that patch 02 is not applied), API key and data hashes, then starts `run_finer.sh` in the background with `caffeinate` (no idle sleep), `nohup` (survives closing the terminal) and a cost watch (stops the run above `LIMIT`). Log: `$ACE_DIR/results/finer/NAME.log`.

Note on `eval_steps` with batch_size > 1: validation only runs at batch boundaries where the step count is a multiple of 100. With bs=8 that is steps 200, 400, 600, 800, 1000 (5 times instead of 10).

## Run settings

`scripts/run_finer.sh` holds the shared settings:

- GPT-5 mini for Generator, Reflector and Curator (OpenAI API)
- offline mode, 1 epoch, `max_num_rounds=3`, `batch_size=1`, `eval_steps=100`, `save_steps=50`
- `--json_mode` on
- `--max_tokens 16384`
- ACE defaults otherwise (e.g. `augmented_shuffling=true`, `playbook_token_budget=80000`)

Why `max_tokens 16384`: GPT-5 mini counts reasoning tokens toward the output limit. In the smoke test a single call used up to 4,116 output tokens, above ACE's default of 4,096, so the default would cut some responses off.

## Results so far

- `results/batch_size/`: batch size 4 and 10 on the 500 / 250 / 441 split. See its README.
- Zero-shot baseline: every training run first evaluates the empty playbook on the test set (`initial_test_results.json`). We report the mean and variation across runs as the common baseline.
- To add a finished run: `python3 scripts/collect_run.py $ACE_DIR/results/finer/NAME results/<group>/NAME`

## Bullet-ID bug and why we use json_mode

The Generator is asked to list the playbook bullets it used as `"bullet_ids": ["xxx-00001", ...]`. With `json_mode` off (the default), these IDs are read with the regex `\[([a-z]{3,}-\d{5})\]`, which needs the form `[xxx-00001]`. Since the IDs come with quotes, the regex never matches, so the Reflector is never told which bullets the Generator used.

We checked our earlier FiNER runs (gpt-4o-mini, json_mode off) with `scripts/check_old_runs.py`:

| Run | Generator calls listing bullet IDs | Captured by original regex | Usage-log entries with bullet IDs |
|---|---|---|---|
| online, rounds=1 | 1049 / 1226 | 0 | 0 / 538 |
| online, rounds=0 | 767 / 882 | 0 | 0 / 504 |
| online, bs=4 | 1079 / 1244 | 0 | 0 / 520 |
| offline, bs=4 | 439 / 1151 | 0 | 0 / 493 |

Some helpful/harmful counts were still non-zero in those runs, because the Reflector tags bullets on its own, but the Generator-to-Reflector link was always empty.

With `json_mode` on, both the Generator's `bullet_ids` and the Reflector's `bullet_tags` are parsed as JSON, so the regex is not needed. The prompts already ask for JSON output, so json_mode only enforces valid JSON. We do not know whether the ACE paper's runs used json_mode; the paper and README do not say.

## Smoke test (Nov 7, 2026)

20 train / 10 val / 10 test samples, GPT-5 mini, offline, bs=1. Script: `scripts/run_smoke.sh`. Outputs: `results/smoke/`.

| | json_mode off + patch 02 | json_mode on |
|---|---|---|
| Samples with bullet IDs captured | 31 / 32 | 33 / 34 |
| Bullets with helpful/harmful > 0 | 28 / 79 | 34 / 87 |
| Empty responses | 0 | 0 |
| Max output tokens in one call | 4,116 | 3,969 |
| Cost | ~$0.76 | ~$0.74 |

Both fix the problem. We use json_mode on because it is a built-in ACE option and needs no change to ACE code. Accuracy on 10 test samples is not meaningful.

## Cost (measured)

The playbook is in every prompt and keeps growing, so later steps cost much more than early ones. Smoke-test numbers underestimate full runs.

- bs=4, 500 / 250 / 441: ~$85, 9.5 h
- bs=10, 500 / 250 / 441: ~$49, 3.7 h
- Zero-shot evaluation (441 test, empty playbook): ~$1.45, included at the start of every training run

Estimates use logged tokens at list price without prompt caching. Use a cost limit of at least $200 per training run.

## Data split

Training runs use either the full official split or the shared subset below. Test is always the full official set.

| Split | File | Samples | sha256 (first 8) |
|---|---|---|---|
| train (subset) | `data/finer_train_500_seed42.jsonl` | 500 of the official 1000 | `d7fcd940` |
| val (subset) | `data/finer_val_250_seed42.jsonl` | 250 of the official 500 | `be8225ce` |
| train (full) | ACE's `finer_train_batched_1000_samples.jsonl` | 1000 | `2b8d194e` |
| val (full) | ACE's `finer_val_batched_500_samples.jsonl` | 500 | `80ef2f05` |
| test | ACE's `finer_test_subset_006_seed42.jsonl` (full official test set) | 441 | `f6a13de6` |

- The subset was cut once with `scripts/make_split.py ... 500 250`: `random.seed(42)`, sampling without replacement, original order kept. Do not re-cut.
- `data/finer_train_300_seed42.jsonl` and `data/finer_val_150_seed42.jsonl` are an earlier 300 / 150 cut. They are not used.
- Source files are ACE's official train/val files at `82709de` (hashes above).
- Full split: a fresh `setup_ace.sh` checkout already points `sample_config.json` at it. Run with `SPLIT=full`.
- Subset: run `ACE_DIR=/path/to/ace bash scripts/use_split.sh` once, then run with `SPLIT=sub500`. To go back to the full split, `git checkout eval/finance/data/sample_config.json` in your ACE checkout.
- `run_train.sh` checks all hashes before starting.
