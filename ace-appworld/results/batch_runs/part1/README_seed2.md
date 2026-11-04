# Part 1 batch sweep, seed 2 (Zimo): bs 1 / 4 / 8 / 16

## Setup

- Train on train_30, freeze the playbook, evaluate on test_24. GPT-5 mini for generator / reflector / curator, offline, no ground truth, one reflection per task.
- Model seed 200, AppWorld random_seed 123, use_cache false, max_steps 40, max_retries 5, retry_after_n_seconds 10, augmented_shuffling_factor 1.
- Code: commit 928e868 with patches 01-03, plus patch 04 (see below).
- Calls go through OpenRouter, so the model name is `openai/gpt-5-mini`. Configs: `configs/part1_batch/*_s2_openrouter.jsonnet`. Script: `scripts/part1/run_part1_openrouter.sh` (`bash run_part1_openrouter.sh 2 1`, then `bash run_part1_openrouter.sh 2 4 8 16`).
- Run on a MacBook Air, one job at a time.

## Results

Full table: `summary_seed2.md` / `summary_seed2.csv`. Scores use the same logic as `summarize_part1.py`; costs are read from `usage.cost` in `lm_calls.jsonl` (OpenRouter puts the cost there).

| run | TGC | SGC | lenient TGC | answered no-answer tasks | train min | eval min | bullets | train + eval cost |
|---|---|---|---|---|---|---|---|---|
| baseline s2 (no training) | 62.5 | 25.0 | 70.8 | 2/21 | | | 8 | |
| bs1 s2 | 33.3 | 12.5 | 50.0 | 9/21 | 188 | 86 | 96 | $4.38 |
| bs4 s2 | 20.8 | 0.0 | 50.0 | 15/21 | 45 | 62 | 56 | $2.15 |
| bs8 s2 | 16.7 | 0.0 | 62.5 | 14/21 | 41 | 40 | 33 | $1.96 |
| bs16 s2 | 70.8 | 37.5 | 70.8 | 0/21 | 33 | 45 | 26 | $1.87 |

Per-run files: `bs{1,4,8,16}_s2/eval_test_24.json`, `eval_test_24.txt`, `trained_playbook.txt`.

## What I found

- bs1, bs4, bs8: most of the official loss comes from the agent submitting a summary through `complete_task` on tasks that expect no answer (9, 15 and 14 of the 21 such tasks). Lenient TGC stays at 50-62.5.
- bs4 and bs8 also change how the agent works: it writes one long defensive script per step (about 6-8 steps per task vs 12 for bs1), so one error inside the script wastes the whole step.
- bs1 also loses 5 of 24 test tasks to "ask the user" loops that run to the 40-step limit. The playbook contains `[shr-00061] Never perform blind username-guessing for authentication; require user confirmation first`, and nobody answers in AppWorld.
- bs16 is the only run above its baseline (70.8 vs 62.5), with 0/21 answered no-answer tasks. Its playbook has an unconditional checklist rule `[vc-00013] ... For action-only tasks call apis.supervisor.complete_task() with NO argument` and no rule that conflicts with it. The bs4 and bs8 playbooks also mention calling `complete_task()` with no argument, but next to rules that tell the agent to report diagnostics or a summary string, and the agent follows those.
- Single seed and 24 tasks (one task = 4.2 TGC points). The rule-level explanations come from reading the trajectories and are not yet tested causally.

## Problems and fixes

- **Empty responses from OpenRouter.** Sometimes the API returns an empty / whitespace-only body. That raises `json.JSONDecodeError` (a `ValueError`), which is not in `RETRY_ERROR`, so the run crashed. `patches/04-empty-response-retry.patch` retries it like any other transient LM error. Apply after 01-03. Not needed for OpenAI direct, harmless if applied.
- **bs1 resumed after a crash.** bs1 crashed on training task 18 (6ea6792_3) because of the error above. bs1 training is sequential and depends only on the current playbook, so I resumed from the playbook saved after task 17 (66 bullets) and trained tasks 18-30 with `ACE_train30_bs1_s2_resume_openrouter.jsonnet` (task list `configs/part1_batch/train_30_from18.txt`), writing to the same output playbook. Train time 188 min is about 87 + 101. Cost and call counts include both segments.
- bs1 has 22 reflector / curator calls instead of 30, because tasks that hit the 40-step limit during training are not reflected on.

## Next check (eval-only, about 1 hour each)

- Remove `shr-00061` from the bs1 s2 playbook and re-evaluate on test_24.
- Add `vc-00013` to the bs4 s2 playbook, or remove it from bs16 s2, and re-evaluate.
