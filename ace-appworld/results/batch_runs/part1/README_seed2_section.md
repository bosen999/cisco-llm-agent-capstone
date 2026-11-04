Seed 2 (Zimo): bs 1/4/8/16

Same setup as seed 1/3 above (train_30 -> frozen playbook -> test_24, GPT-5 mini for all three roles, model seed 200, AppWorld random_seed 123, use_cache false, max_steps 40, max_retries 5, augmented_shuffling_factor 1, commit 928e868 + patches 01-03). Rows `bs* s2` in summary.md / summary.csv were computed with the same scoring logic as summarize_part1.py (official, lenient, answered_no_answer_tasks, role counts from lm_calls.jsonl).

Differences from seed 1/3

- Calls go through OpenRouter, so the model name is `openai/gpt-5-mini` (configs in configs/part1_batch/*_s2_openrouter.jsonnet). Same model as `gpt-5-mini` on OpenAI. OpenRouter reports cost under `usage.cost`, so train_cost / eval_cost for seed 2 are read from there.
- Patch 04 (patches/04-empty-response-retry.patch): OpenRouter occasionally returns an empty / whitespace-only body. That raises json.JSONDecodeError (a ValueError), which is not in RETRY_ERROR, so the whole run crashes. Patch 04 retries it like any other transient LM error. Apply after 01-03. Not needed for OpenAI direct, harmless if applied.
- bs1 seed 2 was trained in two segments. The first run crashed on task 18 (6ea6792_3) because of the empty-response error above (before patch 04). Since bs1 training is sequential and depends only on the current playbook, I resumed from the playbook saved after task 17 (66 bullets) and trained tasks 18-30 with ACE_train30_bs1_s2_resume_openrouter.jsonnet (task list train_30_from18.txt), writing to the same output playbook. train_min 188 = about 87 + 101. Cost and call counts include both segments (including the crashed attempt at task 18).
- bs1 seed 2 has 22 reflector / curator calls instead of ~30: tasks that hit the 40-step limit during training are not reflected on (see note above).
- Runs were on a MacBook Air, so times are not directly comparable to seed 1/3 across machines; compare within a seed.

What seed 2 shows

- Same pattern as seed 1/3 for bs1/4/8: the trained playbook makes the agent submit a summary through complete_task on no-answer tasks (9/21, 15/21, 14/21), so official TGC drops (33.3 / 20.8 / 16.7) while lenient TGC stays near the baseline (50.0 / 50.0 / 62.5).
- bs1 seed 2 also loses tasks to "ask the user" loops: 5/24 test tasks repeat a request for user confirmation until the 40-step limit. The playbook has a rule `[shr-00061] Never perform blind username-guessing for authentication; require user confirmation first`, and nobody answers in AppWorld.
- bs16 seed 2 is the exception: 70.8 / 37.5, answered_no_answer_tasks 0/21, above the baseline mean (56.9). Its playbook (26 bullets) has an unconditional checklist rule `[vc-00013] ... For action-only tasks call apis.supervisor.complete_task() with NO argument`, and no rules that push the agent to return counts or summaries. The bs4/bs8 seed 2 playbooks also mention calling complete_task() with no arguments, but next to rules that recommend reporting diagnostics or a scalar summary (e.g. "retry with a scalar serialization (CSV or summary count)"), and the agent follows those instead. bs16 seed 1 (8.3, 19/21) did not learn such a rule, so this looks like which rules a run happens to learn, not an effect of batch size.
- Not a causal test yet. A cheap check (eval-only, ~1 h each): add vc-00013 to another trained playbook, or remove it from bs16 seed 2, and re-evaluate on test_24.
