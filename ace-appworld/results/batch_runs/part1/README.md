# Part 1 batch sweep

Yuwei ran seed 1 (bs 1, 4, 8, 16) and anchor seed 3. Zimo ran seed 2 (bs 1, 4, 8, 16). Each run has its own folder here (`bs<B>_s<S>/`: evaluation report and trained playbook), and `summary.md` / `summary.csv` list every run.

## Setup

Follows the planner and Zimo's baseline (`appworld_small_model_results/part1_baseline/`):

- Train on `train_30` (10 training scenarios, all 3 variants, stratified by difficulty with seed 42: 12/12/6 tasks at difficulty 1/2/3). Not the first 30 of `train.txt`.
- Freeze the playbook and evaluate on `test_24` (first 24 of `test_normal`, same as the baseline).
- GPT-5 mini for all three roles, offline, no ground truth, one reflection per task (depth 1), max_steps 40.
- Model seed 100 / 200 / 300 for seeds 1 / 2 / 3, AppWorld random_seed 123, use_cache false, max_retries 5.
- curator_batch_size default, curator_parallel true, augmented_shuffling_factor 1.
- Code: commit 928e868 with patches 01, 02 and 03 (03 is required for any batch size above 1). Seed 2 also used patch 04, which retries empty responses from OpenRouter.
- Seeds 1 and 3 call OpenAI directly (`gpt-5-mini`). Seed 2 and the baseline go through OpenRouter (`openai/gpt-5-mini`).

Configs are in `configs/part1_batch/` (the `*_openrouter` files are the seed 2 versions, plus the resume config and `train_30_from18.txt` for anchor seed 2), patch 04 is in `patches/`, and scripts are in `scripts/part1/` (`run_part1_openrouter.sh` is Zimo's OpenRouter version of `run_sweep.sh`).

## Results

Official TGC/SGC come from `appworld evaluate <exp> test_24`. Lenient TGC ignores only the answer check on tasks whose ground-truth answer is null; every other unit test still has to pass. It is a diagnostic, not a replacement for the official score. Mean (range) across seeds:

| Config | Seeds | Official TGC | Lenient TGC | Answered a no-answer task | Train time (min) | Playbook bullets |
|---|---|---|---|---|---|---|
| Baseline (no learning) | 3 | 56.9 (45.8–62.5) | 61.1 (50.0–70.8) | 0–2 / 21 | – | 8 |
| bs 1 (anchor) | 3 | 18.0 (0.0–33.3) | 33.3 (16.7–50.0) | 9–21 / 21 | 99, 188*, 132 | 96–140 |
| bs 4 | 2 | 10.4 (0.0–20.8) | 52.1 (50.0–54.2) | 15–21 / 21 | 43, 45 | 56–62 |
| bs 8 | 2 | 8.3 (0.0–16.7) | 52.1 (41.7–62.5) | 14–21 / 21 | 43†, 41 | 33–36 |
| bs 16 | 2 | 39.6 (8.3–70.8) | 60.4 (50.0–70.8) | 0–19 / 21 | 36, 33 | 24–26 |

\* Anchor seed 2 stopped at training task 18 on an empty OpenRouter response and was resumed from the playbook saved after task 17, so its time covers both parts.
† bs 8 seed 1 training overlapped for about 28 minutes with another eval-only job.

What we see:

- 21 of the 24 test tasks expect no answer. In 8 of the 9 trained runs, the playbook taught the agent to submit a summary through `complete_task` anyway, which fails the answer check. This is the main reason official TGC is far below the baseline. Without ground truth the Reflector never sees that answer test fail, so nothing corrects it.
- The one exception is bs 16 seed 2. Its playbook learned the opposite rule ("for action-only tasks call `complete_task()` with no argument"), answered none of the no-answer tasks, and reached 70.8, above the baseline mean. Whether a run learns the right or the wrong answer rule seems to vary by run and largely decides its official score.
- Ignoring that answer check, the batch runs (lenient 52–60) are close to the baseline (61.1), so they mostly do the actions right. The anchor is lower (33.3); its playbooks are the longest (96–140 bullets, up to ~116 KB) and seem to hurt the actions too.
- Training time roughly halves from bs 1 to bs 4 and then flattens. The playbook shrinks steadily with batch size because the Curator updates it fewer times (30 → 8 → 4 → 2).
- Run-to-run variance is large (bs 16: 8.3 vs 70.8; baseline: 16.7 points), so two seeds are not enough to rank batch sizes on accuracy.

Other notes:

- Tasks that hit the 40-step limit during training are neither evaluated nor reflected on, so ACE does not learn from them.
- Diagnostic (not part of the planned grid): removing the 9 `complete_task` rules from the anchor seed 1 playbook gave TGC 12.5 / lenient 45.8, so the behavior is not caused by those rules alone.

## How to run

```bash
export WORK=/path/to/your/ace-appworld-work    # execution checkout with .venv1 and patches 01-03
cd <somewhere for logs>
bash /path/to/repo/ace-appworld/scripts/part1/run_sweep.sh SEED BS [BS ...]    # e.g. 2 1, then 2 4 8 16
```

`.env` in `$WORK` must contain `OPENAI_API_KEY` (plus `OPENAI_BASE_URL` for OpenRouter). For OpenRouter, regenerate the configs with `python scripts/part1/gen_configs.py --model openai/gpt-5-mini` and apply patch 04. Don't run other jobs at the same time, since training time is one of the metrics. `scripts/part1/summarize_part1.py` rebuilds the summary table.
