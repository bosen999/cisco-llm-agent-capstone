# Part 1 batch sweep (Yuwei: seed 1 for bs 1/4/8/16, anchor seed 3)

Setup follows the planner and Zimo's baseline (`appworld_small_model_results/part1_baseline/`):

- Train on `train_30` (10 training scenarios, all 3 variants, stratified by difficulty with seed 42: 12/12/6 tasks at difficulty 1/2/3). Not the first 30 of `train.txt`.
- Freeze the playbook and evaluate on `test_24` (first 24 of `test_normal`, same as the baseline).
- GPT-5 mini for all three roles, offline, no ground truth, one reflection per task (depth 1), max_steps 40.
- Model seed 100 / 200 / 300 for seeds 1 / 2 / 3, AppWorld random_seed 123, use_cache false, max_retries 5.
- curator_batch_size default, curator_parallel true, augmented_shuffling_factor 1.
- Code: commit 928e868 with patches 01, 02 and 03. Patch 03 is required for any batch size above 1.
- I call OpenAI directly (model name `gpt-5-mini`). Zimo's baseline went through OpenRouter (`openai/gpt-5-mini`).

Configs are in `configs/part1_batch/` (all seeds), scripts in `scripts/part1/`.

## Results so far

See `summary.md` / `summary.csv`. Official TGC/SGC come from `appworld evaluate <exp> test_24`. Lenient TGC/SGC ignore only the answer check on tasks whose ground-truth answer is null; every other unit test still has to pass. It is a diagnostic, not a replacement for the official score.

Every trained playbook made the agent submit a summary through `complete_task` on tasks that expect no answer (14 to 21 of the 21 such tasks, versus 0 to 2 for the baseline), so official TGC is far below the baseline. The batch runs mostly do the actions right (lenient TGC close to the baseline); the anchor playbook (136 bullets, ~116 KB) also hurts the actions. Without ground truth the Reflector never sees the failing answer test, so nothing corrects this.

All numbers are single runs per seed. The baseline alone moves 16.7 TGC points across seeds.

Notes:
- The bs8 seed 1 training overlapped for about 28 minutes with another eval-only job, so its wall-clock time may be slightly inflated.
- Tasks that hit the 40-step limit during training are neither evaluated nor reflected on, so ACE does not learn from them.
- Diagnostic (not part of the planned grid): removing the 9 `complete_task` rules from the anchor seed 1 playbook gave TGC 12.5 / lenient 45.8, so the behavior is not caused by those rules alone.

## How to run (seed 2 = Zimo)

```bash
export WORK=/path/to/your/ace-appworld-work    # execution checkout with .venv1 and patches 01-03
cd <somewhere for logs>
bash /path/to/repo/ace-appworld/scripts/part1/run_sweep.sh 2 1     # anchor seed 2 first
bash /path/to/repo/ace-appworld/scripts/part1/run_sweep.sh 2 4 8 16
```

`.env` in `$WORK` must contain `OPENAI_API_KEY` (plus `OPENAI_BASE_URL` for OpenRouter). For OpenRouter, regenerate the configs first with `python scripts/part1/gen_configs.py --model openai/gpt-5-mini`. Don't run other jobs at the same time, since training time is one of the metrics.
