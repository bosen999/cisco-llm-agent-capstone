# Batch runs (Yuwei, Zimo)

This folder has everything for the batch-size part of the project (Part 1 batch sweep, owned by Yuwei and Zimo).

| Folder | What it is | Who |
|---|---|---|
| `part1/` | **Main results.** The planned Part 1 batch sweep: train on 30 tasks, freeze the playbook, evaluate on test_24. bs 1 (anchor) with 3 seeds, bs 4/8/16 with 2 seeds each. | Yuwei: seed 1 and anchor seed 3. Zimo: seed 2 |
| `align_3tasks/` | Pipeline check: Ginger's 3-task dry run reproduced with batch sizes 1–4 | Yuwei |
| `pilot_12tasks/` | Pipeline check: 12-task training pilot, bs 1 vs bs 4 | Yuwei |

## Part 1 results in short

Full table, setup and notes: `part1/README.md`. Mean across seeds on the 24 test tasks:

| Config | Seeds | Official TGC | Lenient TGC* |
|---|---|---|---|
| No-learning baseline | 3 | 56.9 | 61.1 |
| bs 1 (anchor) | 3 | 18.0 | 33.3 |
| bs 4 | 2 | 10.4 | 52.1 |
| bs 8 | 2 | 8.3 | 52.1 |
| bs 16 | 2 | 39.6 | 60.4 |

\* Ignores only the answer check on tasks whose ground-truth answer is null.

- In 8 of the 9 trained runs the playbook taught the agent to submit a summary on tasks that expect no answer, which fails the answer check. The exception (bs 16 seed 2) learned the correct rule and scored 70.8. Without ground truth, nothing in training corrects this.
- Batch size clearly changes what is learned: fewer Curator updates (30 → 8 → 4 → 2), smaller playbooks (96–140 → ~60 → ~35 → ~25 bullets), and less than half the training time. With 2–3 seeds, accuracy differences between batch sizes are within run-to-run noise.

---

The rest of this file is Yuwei's notes from the pipeline checks before Part 1 (`align_3tasks/`, `pilot_12tasks/`). I used Ginger's setup (ENVIRONMENT_SETUP.md) as-is, same pinned source, same two patches, same .venv1 and constraints, GPT-5-mini for generator / reflector / curator, no ground truth. The only extra thing is a third patch for batch_size > 1 (see below).

Those two checks are adaptation mode on train tasks, so their pass rates are "while learning" numbers, not held-out performance.

## Bug I hit with batch_size > 1

When batch_size > 1 the runner switches to `adaptation_react_parallel.py`. That code passes `extra_log_fields` (only meant for logging) into `generator.generate()`, and `LiteLLMGenerator` forwards it straight to the OpenAI client. OpenAI rejects it:

```
Completions.create() got an unexpected keyword argument 'extra_log_fields'
```

The parallel code catches the error, prints a warning and treats it as "0 operations", so the run still finishes normally. But the reflector and curator never actually run and the playbook never changes. My first bs=4 run looked fine until I noticed the playbook was still the initial 8 bullets. Ginger's dry run was bs=1, which uses the sequential code, so it never hit this.

Fix: `patches/03-extra-log-fields.patch`. It pops `extra_log_fields` before the API call and only keeps it in the LLM call log. Apply it after patches 01 and 02:

```bash
git apply "$PROJECT/patches/03-extra-log-fields.patch"
```

It doesn't change anything for bs=1. Anyone running batch should have it.

## Run 1: aligned with Ginger's dry run (3 tasks)

Exact same config as `ACE_dryrun_gpt5mini_3tasks_venv1` (tasks 82e2fac_1/2/3, max_steps 12, max_retries 1, no cache). Only batch_size changes.

| batch size | passed | runtime | cost | bullets (start 8) |
|---|---|---|---|---|
| Ginger's dry run (bs=1) | 3/3 | - | ~$0.10 | - |
| 1 | 3/3 | 7.2 min | $0.13 | 27 |
| 2 | 3/3 | 6.2 min | $0.16 | 24 |
| 3 | 3/3 | 3.9 min | $0.13 | 23 |
| 4 | 3/3 | 4.4 min | $0.13 | 16 |

My bs=1 reproduces Ginger's result (every task 2/2 tests), so the two environments match. bs=2/3/4 also run fine with patch 03. With only 3 tasks, bs=3 and bs=4 are both a single batch, so they're basically the same run. All four are 3/3 so this can't say anything about accuracy.

Configs: `configs/ACE_align_dryrun_bs{1,2,3,4}.jsonnet`

## Run 2: 12-task pilot

First 12 tasks of our pilot_train subset (4 scenarios x 3 variants: 07b42fd, 27e1026, 29caf6f, 2a163ab). max_steps 40 like the planned full runs, max_retries 3.

| batch size | tasks passed (TGC) | scenarios passed (SGC) | runtime | cost | cost/task | bullets (start 8) |
|---|---|---|---|---|---|---|
| 1 | 6/12 (50%) | 1/4 | 34.3 min | $0.71 | $0.059 | 58 |
| 4 | 7/12 (58%) | 2/4 | 17.2 min | $0.75 | $0.062 | 46 |

- bs=4 is about 2x faster for about the same cost. Less than the 3.6x we saw on FiNER, probably because each AppWorld task takes many steps and a batch waits for its slowest task.
- bs=4 adds fewer bullets than bs=1, same direction as FiNER and as Run 1.
- 1 task difference in accuracy is noise at this size. I wouldn't read anything into it.
- With augmented shuffling (default factor 2) the batch path calls the reflector twice per task (24 reflector calls for 12 tasks), so bs=4 isn't cheaper even though it's faster.

Configs: `configs/ACE_pilot_bs{1,4}.jsonnet`, task list `configs/pilot_train12.task_ids.json`

## Cost

Real cost is lower than what I estimated before: about $0.06 per task for training (all three roles) and about $0.03 per task for generator only. Everything in this folder plus the failed attempts was about $2.6 total.

The `max_cost_per_task` / `max_cost_overall` settings are not real caps (Ginger already noted this): only generator cost is counted. Set a usage limit on the OpenAI account instead.

## Things to watch out for

- `uv pip install -c "$PROJECT/constraints.txt"` fails if the path has a space in it (mine has "26 SP/capstone I"). Copying constraints.txt into the execution checkout first and passing the local name works.
- With max_retries 1, a short Wi-Fi drop kills the task (shows as `[ERROR]`, `nodename nor servname provided`). Two of my align runs had to be redone because of this. For long runs I'd use max_retries 3 with retry_after_n_seconds 10.
- In the batch path a failed curator call also just prints "skipping chunk, playbook unchanged" and keeps going, so check the log for "failed" after every run.

## What's in the pipeline-check folders

```
pilot_12tasks/ and align_3tasks/
  summary.csv                         one row per run
  bs*/evaluation_reports/<task>.md    AppWorld test report per task
  bs*/final_playbook.txt              playbook after the run
  bs*/llm_usage.sanitized.json        per call: source, role, tokens, cost (no prompts/responses)
  bs*/runtime_sec.txt
scripts/batch/                        what I used for these checks (paths point to my laptop, change CAP at the top)
scripts/part1/                        scripts for the Part 1 sweep (see part1/README.md)
```

Raw terminal logs and full LLM call logs are not uploaded (they have the full prompts and outputs). I have them locally if anyone needs them.

## About "no performance"

The pipeline checks above (and the 3-task dry run) are all adaptation mode, so each task is scored while the playbook is still being built. ACE's effect shows up only in the second step: train a playbook, freeze it, and evaluate it on unseen tasks against the starter playbook. Part 1 (`part1/`) does exactly that. Note that `appworld evaluate <exp> <dataset>` scores the whole split, so evaluating a subset needs its own dataset file (we use `test_24`).
