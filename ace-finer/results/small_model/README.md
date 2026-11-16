# Small model transfer (FiNER, Qwen3.5-9B)

Run by Zimo, Nov 16, 2026. One run per setting. Steps 1 and 2 of the small-model part: does a playbook learned with GPT-5 mini help a small open model?

## Setup

- ACE `82709de` + patch 01 only (local commit `b662a1c`, same checkout as the batch-size runs), `SPLIT=sub500`, test set 441
- `--mode eval_only` (Generator only, playbook frozen), started with `scripts/run_train.sh`
- Both runs use exactly the same arguments: `--api_provider together --generator_model Qwen/Qwen3.5-9B --json_mode --max_tokens 16384 --test_workers 20`
- Only `--initial_playbook_path` differs:
  - `qwen35_9b_empty`: none (empty playbook)
  - `qwen35_9b_pb_bs4`: `results/batch_size/bs4_sub500_noshuf/best_playbook.txt` (anchor bs4 + 3 rounds, best val at step 300, ~76k tokens). Checked that it was loaded: each prompt is ~81k tokens vs ~2.2k for the empty run.
- ACE sends `temperature=0`. Qwen3.5 has thinking mode on by default and ACE cannot turn it off.

## Results

| Run | Test accuracy (official) | no_answer | Calls hitting the 16384 output limit | Accuracy on answered samples | Accuracy on the 154 samples answered in both runs | Runtime | Cost* |
|---|---|---|---|---|---|---|---|
| Qwen3.5-9B, empty playbook | 0.441 | 176 / 441 | 185 | 0.734 (265 samples) | 0.745 | 30 min | $1.28 |
| Qwen3.5-9B, bs4 best playbook | 0.387 | 218 / 441 | 227 | 0.766 (223 samples) | 0.789 | 64 min | $7.36 |
| Reference: GPT-5 mini, empty → same playbook | 0.749 → 0.777 | 0 | | | | | |

\* Together list price ($0.17 / $0.25 per 1M input / output tokens). The `cost_watch` line in the log uses GPT-5 mini prices and overstates it.

GPT-5 mini reference from `../batch_size/bs4_sub500_noshuf` (initial test and final test with the same best playbook).

## What we see

- Most of the lost score is missing answers, not wrong answers. In thinking mode with `temperature=0`, Qwen often loops in its reasoning ("Let's check if there is a tag X. Yes. ...") until it hits the 16384-token limit, so no JSON answer is produced. The reasoning also appears in the response text, so `--json_mode` does not keep the output in JSON.
- With the playbook, official accuracy drops 5.4 pp because 42 more samples get no answer (about 81k-token prompts, longer reasoning).
- On the same 154 samples answered in both runs, the playbook raises accuracy from 0.745 to 0.789 (+4.4 pp), the same direction as GPT-5 mini with this playbook (+2.7 pp). So the learned rules seem to transfer, but under these settings they also make truncation worse.
- When Qwen answers, it is close to GPT-5 mini (0.734 vs about 0.74 with an empty playbook).
- One run per setting and only 154 paired samples, so +4.4 pp is a signal, not a firm result. If truncation were independent of the sample, about 134 samples would be answered in both runs; we see 154, so the paired subset is only mildly easier than the full set.
- "Accuracy on answered samples" and "accuracy on both answered" are computed by `analyze_small_model.py` from `test_test_results.json`. They use a simple per-label match and can differ from ACE's own number by a few tenths of a point; both runs use the same method.

## Possible next step (needs a team decision)

Turning off Qwen's thinking mode (pass `chat_template_kwargs: {"enable_thinking": false}` for the together provider, a ~3-line patch) should remove most truncation. It changes the shared code, so all Qwen runs would need to be redone with it.

## Files

- `qwen35_9b_empty/`, `qwen35_9b_pb_bs4/`: `summary.json`, ACE's `final_results.json`, `test_test_results.json` (per-sample errors), `run_config.json`, `run_info.txt`
- `analyze_small_model.py`: computes the table above (`python3 analyze_small_model.py ACE_DIR/results/finer`; the output-limit count needs the local `detailed_llm_logs`)

Not committed: `detailed_llm_logs/` (full prompts and responses).

## Reproduce

```bash
ACE_DIR=/path/to/ace-finer-work SPLIT=sub500 LIMIT=20 bash scripts/run_train.sh qwen35_9b_empty \
  --mode eval_only --api_provider together --generator_model Qwen/Qwen3.5-9B \
  --json_mode --max_tokens 16384 --test_workers 20
ACE_DIR=/path/to/ace-finer-work SPLIT=sub500 LIMIT=40 bash scripts/run_train.sh qwen35_9b_pb_bs4 \
  --mode eval_only --api_provider together --generator_model Qwen/Qwen3.5-9B \
  --json_mode --max_tokens 16384 --test_workers 20 \
  --initial_playbook_path /path/to/ace-finer/results/batch_size/bs4_sub500_noshuf/best_playbook.txt
```

`TOGETHER_API_KEY` goes in `ACE_DIR/.env`. `OPENAI_API_KEY` must also stay there, because `run_train.sh` checks for it.
