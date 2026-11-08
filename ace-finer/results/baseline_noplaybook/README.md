# No-learning baseline (Part 1, row 0): GPT-5 mini, empty playbook, FiNER test 441

Run by Bosen on 2026-11-08 · 3 repeats · total cost ≈ $4.32 · total runtime 18.6 min

This is the floor that every ACE training run is compared against: ACE's empty playbook, `eval_only` mode, no training, the full official 441-sample FiNER test set.

## Result (ACE default metrics)

| Repeat | Accuracy (per label) | Fully correct samples | No answer | LLM calls | Runtime | Est. cost |
|---|---|---|---|---|---|---|
| r1 | 0.7381 | 182 / 441 | 0 | 441 | 392 s | $1.44 |
| r2 | 0.7358 | 174 / 441 | 0 | 441 | 362 s | $1.43 |
| r3 | 0.7404 | 181 / 441 | 0 | 441 | 361 s | $1.45 |
| **Mean** | **0.7381** (sd 0.0023, range 0.7358–0.7404) | **179.0 (40.6%)**, range 174–182 | 0 | 441 | 6.2 min | $1.44 |

**What the metrics mean.**
- **Accuracy** is ACE's headline "Test Accuracy": correct labels ÷ all labels, over 1,764 labels (441 samples × 4).
- **Fully correct samples** are samples with all 4 labels right (`correct` / `total` in ACE's output).

## Run-to-run variation

The aggregate is very stable: the three repeats span only 0.45 accuracy points. Individual samples are not.

| Across the 3 repeats | Samples |
|---|---|
| Fully correct every time | 145 |
| Wrong every time | 225 |
| Correct in some repeats, wrong in others | **71 (16.1%)** |

**Implication for later comparisons:**
- Differences in mean accuracy below about 0.5 points are within baseline noise.
- Comparisons against ACE runs should be paired per sample, as the sponsor plan asks.

## Setup

- **Code:** official `ace-agent/ace` at `82709de` + `patches/01-gpt5-temperature.patch` + `patches/02-bullet-id-regex.patch`. No other changes; verified file by file.
- **Command:** `scripts/run_baseline.sh <r> run`, i.e. `run_finer.sh baseline_noplaybook_r<r> --mode eval_only`. These are the team's shared settings, with only the mode changed:
  - gpt-5-mini via OpenAI direct
  - `--json_mode`
  - `--max_tokens 16384` (sent as `max_completion_tokens`)
  - `--test_workers 20`
  - Training-only flags are recorded but unused.
- **Model behaviour:** only the Generator is called (one call per test sample). No temperature (GPT-5 default). No seed is sent to the API, so repeats measure run-to-run variation.
- **Test data:** `eval/finance/data/finer_test_subset_006_seed42.jsonl` (441 samples, sha256 `f6a13de6…`). Train and validation data are not used.
- **Environment:** Python 3.12.6 (uv), openai 2.21.0, macOS 14.3 arm64.

## Checks passed (all repeats)

- `total` = 441, and 441 calls with unique call IDs. ACE silently drops samples whose evaluation errors; none were dropped.
- 0 empty responses, 0 API errors or retries, 0 tracebacks.
- Largest response: 3,678 completion tokens, well below the 16,384 limit, so no truncation.

**Cost** is estimated from logged tokens at list price ($0.25 / 1M input, $2.00 / 1M output). ACE does not log cached-token discounts, so the real charge may be slightly lower.

## Files

`r1/`, `r2/`, `r3/` each contain:
- `summary.json`: ACE's test metrics, checks, token totals and ACE's run config
- `llm_usage.sanitized.json`: per call: id, role, model, tokens, seconds. No prompts or responses.
- `provenance.json`: commits, patch hashes, environment, test-data hash, command
- `runtime_sec.txt`

Raw ACE outputs (per-call prompts and responses, predictions) are kept locally and not committed.

**Limitation:** ACE logs the requested model name (`gpt-5-mini`), not the dated snapshot OpenAI served. The run date above is the best available record.
