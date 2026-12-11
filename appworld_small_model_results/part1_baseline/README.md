# Part 1 Row 0: No-Learning Baseline (GPT-5 mini + starter playbook)

Zimo Jiang · run on 2026-10-28

GPT-5 mini with the starter playbook, eval only, on the 24 `test_24` tasks, reaches a mean **TGC of 56.9** (range 45.8–62.5) and a mean **SGC of 29.2** (range 25.0–37.5) over 3 seeds. This is the no-learning baseline (Part 1, row 0) that every ACE training result is compared against.

**Status:** provisional until the team confirms the seed rule, the test-task list, and whether Ginger's patch 03 changes evaluation. If any of these change, rerun (about 75 min, about $1.5).

## Results

| Seed | Model seed | TGC | SGC |
|---|---|---|---|
| 1 | 100 | 45.8 | 25.0 |
| 2 | 200 | 62.5 | 25.0 |
| 3 | 300 | 62.5 | 37.5 |
| **Mean (range)** | | **56.9** (45.8–62.5) | **29.2** (25.0–37.5) |

The three seeds differ by up to 16.7 TGC points with nothing changed, so single-seed differences of this size between configurations are not meaningful.

## Setup

| Item | Value |
|---|---|
| Model | `openai/gpt-5-mini` via OpenRouter, default temperature (the model rejects temperature 0) |
| Playbook | `experiments/playbooks/appworld_initial_playbook.txt` (ACE starter playbook) |
| Run type | `ace-evaluation` (no Reflector, no Curator, playbook frozen) |
| Test tasks | `test_24` = first 24 task IDs of `test_normal` (8 scenarios × 3 tasks) |
| Seeds | model `seed` = 100 / 200 / 300; AppWorld `random_seed` fixed at 123; `use_cache: false` |
| Max steps | 40 per task |
| Code | `ace-agent/ace-appworld` @ `928e868` + the `run.py` fix |

## Per-task results

| Task | Difficulty | Seed 1 | Seed 2 | Seed 3 | Solved |
|---|---|---|---|---|---|
| 3d9a636_1 | 2 | no | no | no | 0/3 |
| 3d9a636_2 | 2 | no | no | no | 0/3 |
| 3d9a636_3 | 2 | no | no | no | 0/3 |
| fd1f8fa_1 | 1 | yes | yes | yes | 3/3 |
| fd1f8fa_2 | 1 | yes | yes | yes | 3/3 |
| fd1f8fa_3 | 1 | yes | yes | yes | 3/3 |
| 325d6ec_1 | 2 | no | yes | yes | 2/3 |
| 325d6ec_2 | 2 | yes | no | yes | 2/3 |
| 325d6ec_3 | 2 | no | no | yes | 1/3 |
| 29a7b7e_1 | 1 | no | yes | yes | 2/3 |
| 29a7b7e_2 | 1 | yes | yes | no | 2/3 |
| 29a7b7e_3 | 1 | no | yes | yes | 2/3 |
| 21abae1_1 | 1 | yes | yes | yes | 3/3 |
| 21abae1_2 | 1 | yes | yes | yes | 3/3 |
| 21abae1_3 | 1 | no | no | no | 0/3 |
| 634f342_1 | 2 | yes | yes | yes | 3/3 |
| 634f342_2 | 2 | no | yes | no | 1/3 |
| 634f342_3 | 2 | no | no | no | 0/3 |
| 8749218_1 | 2 | yes | no | yes | 2/3 |
| 8749218_2 | 2 | yes | yes | yes | 3/3 |
| 8749218_3 | 2 | yes | yes | yes | 3/3 |
| 2d9f728_1 | 3 | no | yes | yes | 2/3 |
| 2d9f728_2 | 3 | no | no | no | 0/3 |
| 2d9f728_3 | 3 | no | yes | no | 1/3 |

## Files

| File | What it is |
|---|---|
| `gpt5mini_starter_s1/s2/s3.jsonnet` | Configs for the three seeds |
| `s1/s2/s3_test_24_scores.txt`, `s1/s2/s3_test_24.json` | AppWorld evaluation reports per seed |
| `baseline_task_logs.zip` | Per seed and task: agent trajectory (`environment_io.md`) and evaluation report |

Full model-call logs (`lm_calls.jsonl`) are kept on Zimo's machine.
