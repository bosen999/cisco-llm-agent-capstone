# AppWorld Small-Model Feasibility: Qwen3-30B-A3B vs GPT-5 mini, No Playbook

Zimo Jiang · Qwen run 2026-10-27, GPT-5 mini run 2026-10-28

On the first 24 tasks of AppWorld `test_normal` with an **empty playbook** (eval only), the open-source model `qwen/qwen3-30b-a3b-instruct-2507` reaches **TGC 45.8 / SGC 25.0**, and GPT-5 mini (`openai/gpt-5-mini`) reaches **TGC 66.7 / SGC 37.5**. This is the Part 3 pre-check: Qwen is well above floor, and the ~21-point gap to GPT-5 mini leaves room for the transfer ladder.

## Files in this folder

| File | What it is |
|---|---|
| `README.md` | This file: the full process, step by step |
| `Small_Model_Feasibility_Zimo.md` | Results, setup, model choice, caveats |
| `AppWorld_setup_notes.md` | Install steps, version pins, and the `run.py` bug fix |
| `small_noplaybook_eval.jsonnet` | Experiment config (goes in `experiments/configs/`) |
| `test_24_task_ids.txt` | The 24 task IDs (goes in `data/datasets/test_24.txt`) |
| `test_24_scores.txt`, `test_24.json` | AppWorld evaluation report (text and JSON) |
| `per_task_results.md` | Pass/fail per task, Qwen vs GPT-5 mini |
| `gpt5mini_noplaybook_eval.jsonnet`, `gpt5mini_test_24_scores.txt`, `gpt5mini_test_24.json` | GPT-5 mini no-playbook config and scores on the same 24 tasks (TGC 66.7, SGC 37.5) |
| `run_py_fixed.py` | `experiments/code/ace/run.py` with the bug fix applied |
| `part1_baseline/` | Part 1 row 0 no-learning baseline: GPT-5 mini + starter playbook, 3 seeds (TGC mean 56.9, range 45.8–62.5); see its own README |
| `task_logs.zip` | Per task: full model calls (`lm_calls.jsonl`), agent trajectory (`environment_io.md`), API calls, and evaluation report |

## Process

### 1. API access

- Created an OpenRouter account (https://openrouter.ai), added $10 credit, and created a normal API key at https://openrouter.ai/settings/keys.
- Management/provisioning keys return `401 User not found` for model calls; a normal API key is required.
- The code's `openai` provider is pointed at OpenRouter through environment variables, so no code change is needed for the model provider.

### 2. Environment (macOS, Python 3.11, VS Code terminal)

```bash
git lfs install
git clone https://github.com/ace-agent/ace-appworld.git ace-appworld   # @ 928e868
cd ace-appworld
git lfs pull
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m pip install -e "experiments[simplified]"
python -m pip install "openai>=1.74,<2" "httpx>=0.27,<0.28" "litellm>=1.74,<1.79" \
  "pydantic>=2.10.1,<2.12" "click<8.2" "together>=1.5.5,<1.6" "huggingface-hub<1.0"
export APPWORLD_PROJECT_PATH="$(pwd)"
python -m appworld.cli install --repo
python -m appworld.cli download data
```

Why each version pin is needed, and the one code fix, are in `AppWorld_setup_notes.md`.

### 3. Code fix

`experiments/code/ace/run.py` passes `batch_size` to every agent, but the evaluation agent does not accept it, so eval-only runs crash. The final `agent.solve_tasks(...)` call was changed to pass `batch_size` only for adaptation with `batch_size > 1` (exact code in `AppWorld_setup_notes.md`).

### 4. Inputs

```bash
cp small_noplaybook_eval.jsonnet experiments/configs/
touch experiments/playbooks/empty_playbook.txt                         # "no playbook"
head -3  data/datasets/test_normal.txt > data/datasets/test_smoke.txt  # smoke test
head -24 data/datasets/test_normal.txt > data/datasets/test_24.txt     # main test set
```

Config settings: model `qwen/qwen3-30b-a3b-instruct-2507`, provider `openai` (via OpenRouter), temperature 0, seed 100, max 40 steps per task, empty playbook, generator prompt `appworld_react_generator_prompt.txt`, run type `ace-evaluation`.

### 5. Runs

Every new terminal first runs:

```bash
source .venv/bin/activate
export APPWORLD_PROJECT_PATH="$(pwd)"
export OPENAI_BASE_URL="https://openrouter.ai/api/v1"
export OPENAI_API_KEY="<OpenRouter API key>"
```

Smoke test (config `DATASET = "test_smoke"`):

```bash
python -m appworld.cli run small_noplaybook_eval
python -m appworld.cli evaluate small_noplaybook_eval test_smoke
```

Result: 3/3 tasks completed in 3.4 min, TGC 33.3, SGC 0.0. The pipeline works.

Main run (config `DATASET = "test_24"`):

```bash
python -m appworld.cli run small_noplaybook_eval
python -m appworld.cli evaluate small_noplaybook_eval test_24
```

Result: 24/24 tasks completed in 22.3 min (15:09–15:32 CT). The first 3 tasks came from the response cache.

#### GPT-5 mini on the same tasks (config `gpt5mini_noplaybook_eval.jsonnet`)

Same setup, except the model is `openai/gpt-5-mini` and the config leaves out `temperature`, `stop`, `logprobs`, and the penalty parameters, because GPT-5 mini is a reasoning model that only accepts its defaults. It ran through OpenRouter with no errors.

```bash
python -m appworld.cli run gpt5mini_noplaybook_eval        # DATASET = "test_smoke", then "test_24"
python -m appworld.cli evaluate gpt5mini_noplaybook_eval test_smoke
python -m appworld.cli evaluate gpt5mini_noplaybook_eval test_24
```

Smoke test: 3/3 tasks completed in 3.8 min, TGC 0.0. All 3 tasks are one Venmo scenario; the logs show GPT-5 mini read only the first page of Venmo friends, so this is a model error, not a pipeline error. Main run: 24/24 tasks completed in 24.8 min.

### 6. Results

| type | Qwen3-30B-A3B TGC | Qwen SGC | GPT-5 mini TGC | GPT-5 mini SGC |
|---|---|---|---|---|
| aggregate | 45.8 | 25.0 | 66.7 | 37.5 |
| difficulty_1 | 44.4 | 33.3 | 77.8 | 33.3 |
| difficulty_2 | 50.0 | 25.0 | 50.0 | 25.0 |
| difficulty_3 | 33.3 | 0.0 | 100.0 | 100.0 |

Per task: both solve 6, only GPT-5 mini solves 10, only Qwen solves 5, neither solves 3 (see `per_task_results.md`). Difficulty 3 is a single scenario (3 tasks), so those rows are very noisy.

OpenRouter cost, including each smoke test: Qwen $0.45 (408 requests, 4.62M tokens), GPT-5 mini $0.48.

Caveats: one seed per model; GPT-5 mini runs at its default temperature (not deterministic) while Qwen runs at temperature 0; this GPT-5 mini run uses an empty playbook, not the starter playbook used for the Part 1 no-learning baseline.

## Reproducing or extending

- Same 24 tasks: `head -24 data/datasets/test_normal.txt > data/datasets/test_24.txt`, and always evaluate with `test_24` (evaluating with `test_normal` scores all 168 tasks).
- New seed: change `"seed"` in the config and set `"use_cache": false`, otherwise cached answers are returned.
- Different model: change the model name in the config, and save it under a new config name so outputs do not overwrite.
