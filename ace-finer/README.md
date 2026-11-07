# ACE on FiNER (capstone setup)

All FiNER experiments use this setup. Each experiment changes only the parameter it tests.

## Code

- Official ACE repo: https://github.com/ace-agent/ace, commit `bcb7cea` (2026-05-20)
- Our changes are in `patches/`:
  - `01-gpt5-temperature.patch` (required): ACE always sends `temperature=0.0`. GPT-5 models only accept the default temperature, so we drop it for `gpt-5*` models. No change to ACE logic.
  - `02-bullet-id-regex.patch` (optional): fixes the bullet-ID regex used when `json_mode` is off. With `json_mode` on (our default) it is only a fallback if JSON parsing fails.

Setup:

```bash
git clone https://github.com/ace-agent/ace.git && cd ace
git checkout bcb7cea
git apply /path/to/ace-finer/patches/01-gpt5-temperature.patch
git apply /path/to/ace-finer/patches/02-bullet-id-regex.patch
uv sync
cp .env.example .env   # add OPENAI_API_KEY, never commit .env
```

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

To be added: the 300 / 150 train / val subsets (fixed seed) and the full 441 test set config.
