# Small model transfer (FiNER, Qwen3.5-9B)

Run by Zimo, Nov 16, 2026. One run per setting. Steps 1 and 2 of the small-model part: does a playbook learned with GPT-5 mini help a small open model?

## Setup

- ACE `82709de` + patch 01, `SPLIT=sub500`, test set 441, started with `scripts/run_train.sh`
- `--mode eval_only` (Generator only, playbook frozen)
- All four runs use exactly the same arguments: `--api_provider together --generator_model Qwen/Qwen3.5-9B --json_mode --max_tokens 16384 --test_workers 20`
- Only `--initial_playbook_path` differs:
  - `*_empty`: none (empty playbook)
  - `*_pb_bs4`: `results/batch_size/bs4_sub500_noshuf/best_playbook.txt` (anchor bs4 + 3 rounds, best val at step 300, ~76k tokens). Checked that it was loaded: each prompt is ~81k tokens vs ~2.2k for the empty runs.
- ACE sends `temperature=0`.
- Thinking mode:
  - `qwen35_9b_nothink_*` (main result): **off**, with `patches/03-together-no-thinking.patch` (ACE commit `50d4455`). The patch only changes calls with `--api_provider together`; GPT-5 mini runs are unaffected.
  - `qwen35_9b_empty`, `qwen35_9b_pb_bs4`: Qwen default (thinking **on**), no patch 03 (ACE commit `b662a1c`). Kept as a finding.

## Main result (thinking off)

| Run | Test accuracy (official) | no_answer | Calls hitting the 16384 output limit | Accuracy on answered samples | Accuracy on the 393 samples answered in both | Runtime | Cost* |
|---|---|---|---|---|---|---|---|
| Qwen3.5-9B, empty playbook | 0.601 | 27 / 441 | 24 | 0.641 | 0.628 | 6 min | $0.33 |
| Qwen3.5-9B, bs4 best playbook | **0.643** | 21 / 441 | 21 | 0.675 | 0.662 | 11 min | $6.28 |
| Gain from the playbook | **+4.2 pp** | | | +3.4 pp | +3.4 pp | | |
| Reference: GPT-5 mini, empty → same playbook | 0.749 → 0.777 (+2.7 pp) | 0 | | | | | |

\* Together list price ($0.17 / $0.25 per 1M input / output tokens). The `cost_watch` line in the log uses GPT-5 mini prices and overstates it.

GPT-5 mini reference from `../batch_size/bs4_sub500_noshuf` (initial test and final test with the same best playbook).

## Thinking on (Qwen default)

| Run | Test accuracy (official) | no_answer | Calls hitting the 16384 output limit | Accuracy on answered samples | Accuracy on the 154 samples answered in both | Runtime | Cost* |
|---|---|---|---|---|---|---|---|
| Qwen3.5-9B, empty playbook | 0.441 | 176 / 441 | 185 | 0.734 | 0.745 | 30 min | $1.28 |
| Qwen3.5-9B, bs4 best playbook | 0.387 | 218 / 441 | 227 | 0.766 | 0.789 | 64 min | $7.36 |

## What we see

- **The GPT-5 mini playbook transfers to Qwen3.5-9B.** With thinking off, it raises test accuracy from 0.601 to 0.643 (+4.2 pp), and by +3.4 pp on the same 393 answered samples. This is at least as large as the gain for GPT-5 mini itself (+2.7 pp).
- Qwen3.5-9B without thinking is about 15 pp below GPT-5 mini (0.601 vs ~0.74). The playbook closes a bit over a quarter of that gap.
- **With thinking on, the official score is mostly a truncation measure.** With `temperature=0`, Qwen often loops in its reasoning ("Let's check if there is a tag X. Yes. ...") until it hits the 16384-token limit, so 40–49% of samples get no answer. The reasoning also appears in the response text, so `--json_mode` does not keep the output in JSON. Adding the playbook makes prompts ~81k tokens and truncation worse (176 → 218 no-answers), so official accuracy drops (0.441 → 0.387) even though answered samples get better (0.745 → 0.789 on the paired set). Turning thinking off fixes most of this (21–27 no-answers).
- When thinking does finish, it is more accurate than non-thinking (0.73–0.77 vs 0.64–0.68 on answered samples). It needs a non-zero temperature or a larger budget, which ACE's settings do not give.
- One run per setting. The GPT-5 mini baseline repeats vary by about 0.5 pp, so +4.2 pp is clearly above that noise, but it has not been repeated for Qwen yet.
- "Accuracy on answered samples" and the paired column are computed by `analyze_small_model.py` from `test_test_results.json`. They use a simple per-label match and can differ from ACE's own number by a few tenths of a point; all runs use the same method.

## Files

- `qwen35_9b_nothink_empty/`, `qwen35_9b_nothink_pb_bs4/`, `qwen35_9b_empty/`, `qwen35_9b_pb_bs4/`: `summary.json`, ACE's `final_results.json`, `test_test_results.json` (per-sample errors), `run_config.json`, `run_info.txt`
- `analyze_small_model.py`: computes the tables (`python3 analyze_small_model.py ACE_DIR/results/finer RUN_A RUN_B`; the output-limit count needs the local `detailed_llm_logs`)
- `../../patches/03-together-no-thinking.patch`: turns off thinking for the together provider

Not committed: `detailed_llm_logs/` (full prompts and responses).

## Reproduce (thinking off)

```bash
cd /path/to/ace-finer-work
git apply /path/to/ace-finer/patches/03-together-no-thinking.patch
git add llm.py && git commit -m "Apply capstone patch 03 (together: no thinking)"
grep -c enable_thinking llm.py   # 1

ACE_DIR=/path/to/ace-finer-work SPLIT=sub500 LIMIT=40 bash scripts/run_train.sh qwen35_9b_nothink_empty \
  --mode eval_only --api_provider together --generator_model Qwen/Qwen3.5-9B \
  --json_mode --max_tokens 16384 --test_workers 20
ACE_DIR=/path/to/ace-finer-work SPLIT=sub500 LIMIT=40 bash scripts/run_train.sh qwen35_9b_nothink_pb_bs4 \
  --mode eval_only --api_provider together --generator_model Qwen/Qwen3.5-9B \
  --json_mode --max_tokens 16384 --test_workers 20 \
  --initial_playbook_path /path/to/ace-finer/results/batch_size/bs4_sub500_noshuf/best_playbook.txt
```

`TOGETHER_API_KEY` goes in `ACE_DIR/.env`. `OPENAI_API_KEY` must also stay there, because `run_train.sh` checks for it. Use `git add llm.py`, not `git commit -a`, if your checkout has other local changes. Name further runs `qwen35_9b_nothink_<playbook>`.
