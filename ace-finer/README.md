# ACE on FiNER (capstone setup)

All FiNER experiments use this setup. Each experiment changes only the parameter it tests.

## Code

- Official ACE repo: https://github.com/ace-agent/ace, commit `82709de` (2026-08-24)
- Note: `82709de` rewrote the batched Curator (batch_size > 1) into a ComBEE-style propose-and-reduce step. Older checkouts such as `bcb7cea` give different batch-size results, so everyone must use `82709de`.
- Our changes are in `patches/`:
  - `01-gpt5-temperature.patch` (required): ACE always sends `temperature=0.0`. GPT-5 models only accept the default temperature, so we drop it for `gpt-5*` models. No change to ACE logic.
  - `02-bullet-id-regex.patch` (optional): fixes the bullet-ID regex used when `json_mode` is off. With `json_mode` on (our default) it is only a fallback if JSON parsing fails.

Setup:

```bash
git clone https://github.com/ace-agent/ace.git && cd ace
git checkout -b capstone 82709de
git apply /path/to/ace-finer/patches/01-gpt5-temperature.patch /path/to/ace-finer/patches/02-bullet-id-regex.patch
git commit -am "Apply capstone patches 01 and 02"
uv sync
cp .env.example .env   # add OPENAI_API_KEY, never commit .env
```

## Running

```bash
bash scripts/setup_ace.sh /path/to/ace-finer-work /path/to/.env      # once: ACE 82709de + patches + uv sync
ACE_DIR=/path/to/ace-finer-work SPLIT=full LIMIT=80 \
  bash scripts/run_train.sh bs8_full_noshuf_s1 --batch_size 8 --no-augmented_shuffling
```

`run_train.sh` checks the ACE commit, patches, API key and data hashes, then starts `run_finer.sh` in the background with `caffeinate` (no idle sleep), `nohup` (survives closing the terminal) and Bosen's cost watch (stops the run above `LIMIT`). Log: `$ACE_DIR/results/finer/NAME.log`.

Note on `eval_steps` with batch_size > 1: validation only runs at batch boundaries where the step count is a multiple of 100. With bs=8 that is steps 200, 400, 600, 800, 1000 (5 times instead of 10).

## Run settings

`scripts/run_finer.sh` holds the shared settings:

- GPT-5 mini for Generator, Reflector and Curator (OpenAI API)
- offline mode, 1 epoch, `max_num_rounds=3`, `batch_size=1`, `eval_steps=100`, `save_steps=50`
- `--json_mode` on
- `--max_tokens 16384`
- ACE defaults otherwise (e.g. `augmented_shuffling=true`, `playbook_token_budget=80000`)

Why `max_tokens 16384`: GPT-5 mini counts reasoning tokens toward the output limit. In the smoke test a single call used up to 4,116 output tokens, above ACE's default of 4,096, so the default would cut some responses off.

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

## Cost estimate (from the smoke test)

About $0.006 per LLM call and $0.025 per training sample (bs=1, rounds=3).

- 300 / 150 / 441 split: about $15 per run
- full 1000 / 500 / 441 split: about $60 per run (validation every 100 steps is the largest part)

## Data split

All training runs use the same files:

| Split | File | Samples | sha256 (first 8) |
|---|---|---|---|
| train | `data/finer_train_300_seed42.jsonl` | 300 of the official 1000 | `440d7559` |
| val | `data/finer_val_150_seed42.jsonl` | 150 of the official 500 | `d3af7baa` |
| test | ACE's `finer_test_subset_006_seed42.jsonl` (full official test set) | 441 | `f6a13de6` |

- Cut once with `scripts/make_split.py`: `random.seed(42)`, sampling without replacement, original order kept. Do not re-cut.
- Source files are ACE's `finer_train_batched_1000_samples.jsonl` and `finer_val_batched_500_samples.jsonl` at `82709de`.
- Before a training run, point your ACE checkout at this split: `ACE_DIR=/path/to/ace bash scripts/use_split.sh`. It checks all three hashes.
