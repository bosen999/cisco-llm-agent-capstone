# Cisco LLM Agent Capstone

## Overview
This project explores how LLM agents can improve performance through evolving context at inference time, rather than through model fine-tuning.

## Current Focus (Week 1–2)
- Understand the project scope and research direction
- Review relevant literature on:
  - LLM agents
  - memory and context management
  - long-horizon task solving
- Explore the AppWorld benchmark

## Resources
- AppWorld: https://github.com/stonybrooknlp/appworld/

## Team
- Bosen Yang
- Ginger Zhou
- Zimo Jiang
- Yuwei Tang

# Mini ACE Baseline

This project is a small-scale baseline implementation inspired by the ACE (Agentic Context Engineering) framework.

## Current Goal
Build a minimal Generator–Reflector–Curator pipeline that:
- runs tasks
- stores trajectories
- reflects on outcomes
- updates a structured playbook

## Structure
- `data/`: task subset
- `playbook/`: structured context memory
- `src/`: pipeline scripts
- `logs/`: generated trajectories and reflections
- `results/`: summary outputs

## Current Status

- Mini ACE baseline pipeline is running locally.
- Added AppWorld-specific playbook schema.
- Implemented AppWorld trajectory logging.
- Successfully ran AppWorld task `82e2fac_1` with `Success=True` and `Pass=100%`.
- Implemented a rule-based Reflector/Curator that reads trajectory logs, extracts reusable lessons, saves reflection logs, and updates the structured playbook.

### 2026.4.29:

- Successfully cloned and ran the ACE open-source repository from https://github.com/ace-agent/ace locally.
- Environment setup:
  - Used `uv sync` to install project dependencies and create the local `.venv` environment.
  - Configured OpenAI API access through a local `.env` file.
  - Used `gpt-4o-mini` as the Generator, Reflector, and Curator model.

- Task: FiNER
  - FiNER is a financial named entity recognition / tagging task.
  - Given a financial sentence and a target entity, the model predicts the most appropriate financial tag for that entity.

- Baseline evaluation:
  - Mode: `eval_only` (model only for evaluation purposes)
  - Task: `finer`
  - Model: `gpt-4o-mini`
  - Test set size: 441 evaluation units
  - Baseline accuracy reported by the ACE evaluator: `0.4813` / `48.13%`
  - Results saved under:
    - `full_data_eval_only/ace_run_20260429_160647_finer_eval_only`

- Mini ACE offline training:
  - Created a small local subset for smoke testing:
    - Train: 5 samples
    - Validation: 3 samples
    - Test: 3 samples
  - Since the repo's data processor only recognizes the original task name `finer`, we temporarily redirected the `finer` entry in `sample_config.json` to the mini data files instead of creating a new task name.
  - Mode: `offline`
  - Task: `finer`
  - Model: `gpt-4o-mini`
  - Number of epochs: 1
  - Results saved under:
    - `mini_batch_offline/ace_run_20260430_000809_finer_offline`

- Mini ACE results:
  - Initial test accuracy: `0.500`
  - Best validation accuracy: `0.083`
  - Final test accuracy with best playbook: `0.500`
  - The mini run successfully generated ACE output artifacts, including:
    - `best_playbook.txt`
    - `final_playbook.txt`
    - `curator_operations_diff.jsonl`
    - `bullet_usage_log.jsonl`
    - `detailed_llm_logs/`
  - `best_playbook.txt` and `final_playbook.txt` are identical in this mini run, likely because the experiment used only 5 training samples and 1 epoch.

- Interpretation:
  - The baseline eval confirms that the model and API pipeline work end-to-end.
  - The mini offline run confirms that the ACE Generator–Reflector–Curator workflow can run locally and produce an evolving playbook.
  - The mini result should not be interpreted as a reliable performance benchmark because the sample size is extremely small.

Note: For FiNER, the reported `accuracy` should be interpreted as the metric computed by the ACE evaluator, not necessarily as a simple `correct / total` ratio.

### 2026.4.30

**Medium Batch Offline Training Summary**
  - Verified output artifacts for the 100/50/100 offline run:
  - `final_results.json` records the initial, validation, and final test metrics.
  - `best_playbook.txt` contains the selected evolved playbook, including strategies, common mistakes, heuristics, and context clues.
  - `curator_operations_diff.jsonl` records Curator updates such as adding new strategies and common mistakes into the playbook.
  - `detailed_llm_logs/` stores individual LLM call logs for traceability.

- Medium ACE offline training:
  - Created a 100/50/100 subset:
    - Train: 100 samples
    - Validation: 50 samples
    - Test: 100 samples
  - Mode: `offline`
  - Task: `finer`
  - Model: `gpt-4o-mini`
  - Results saved under:
    - `medium_batch_offline/ace_run_20260430_145001_finer_offline`

- Medium run results:
  - Initial test accuracy: `0.492`
  - Best validation accuracy: `0.615`
  - Final test accuracy with best playbook: `0.560`
  - Absolute improvement: `+0.068` / `+6.8 percentage points`
  - Relative improvement: approximately `+13.8%`

- Interpretation:
  - The medium run suggests that ACE's evolving playbook can improve FiNER performance compared with the initial baseline.
  - Unlike the mini run, this subset is large enough to provide a more meaningful preliminary signal, although it is still not a full-scale benchmark.
  - Next step: run full offline training on the complete FiNER training/validation/test split, after restoring `sample_config.json` to the original full-data configuration.

**Medium Batch Online Training Summary**

- Ran ACE online training on the same 100-sample FiNER test subset.
- Mode: `online`
- Task: `finer`
- Model: `gpt-4o-mini`
- Results saved to:
  - `medium_batch_online/ace_run_20260430_170207_finer_online`

Results:
- Initial test accuracy: `0.4575`
- Final online test accuracy: `0.5325`
- Absolute improvement: `+0.0750` / `+7.5 percentage points`
- Relative improvement: approximately `+16.4%`

Interpretation:
- Online mode treats the test subset as a streaming sequence of incoming tasks.
- The agent first makes predictions, receives feedback, and then updates the playbook through the Generator–Reflector–Curator loop.
- The result shows that ACE can improve performance through online/streaming context adaptation.
- Compared with the 100/50/100 offline run, online training achieved a lower final accuracy (`0.5325` vs. `0.5600`) but a slightly larger improvement from its own initial baseline (`+7.5` vs. `+6.75` percentage points).
- `final_playbook.txt` confirms that the online run generated task-specific rules and context clues.
- `curator_operations_diff.jsonl` confirms that the Curator dynamically added new playbook entries during the online training stream.

**FiNER Subset Eval-Only Baseline Summary**

- Ran an eval-only baseline on the same 100-sample FiNER test subset used in the offline and online ACE experiments.
- Mode: `eval_only`
- Task: `finer`
- Model: `gpt-4o-mini`
- Results saved to:
  - `medium_batch_baseline/ace_run_20260430_214254_finer_eval_only`

Results:
- Test accuracy: `0.4825`
- Total evaluation units: `100`
- No-answer count: `0`

Interpretation:
- This run serves as the no-ACE-adaptation baseline on the 100-sample subset.
- Compared with this eval-only baseline, offline ACE reached `0.5600` and online ACE reached `0.5325`.
- This suggests that ACE's evolving playbook improves FiNER tagging performance over direct model-only inference on the same subset.
See `ace_experiment_results` for detailed results.
* Detailed per-call LLM logs (`detailed_llm_logs/`) were excluded from this repository to keep the repo lightweight. Core experiment artifacts are preserved, including final results, run configs, playbooks, curator operation logs, and train/validation/test summaries.

### 2026.5.16
We confirmed in *ace/ace.py* that ACE trains on one sample at a time. For each sample, it first runs the Generator and checks correctness. If the answer is incorrect, it enters a reflection-regeneration loop controlled by `max_num_rounds`. Setting `max_num_rounds=0` disables this retry loop for incorrect answers. However, for initially correct answers, the Reflector can still run to tag helpful playbook bullets. Therefore, `max_num_rounds` mainly controls the number of feedback-based regeneration attempts, not whether the **Reflector** is globally enabled or disabled.

## Current Pipeline

Rule-based AppWorld Generator  
→ Trajectory Log  
→ Rule-based Reflector/Curator  
→ Structured Playbook

## Next Steps

- Extend trajectory logging to more AppWorld tasks.
- Improve rule-based reflection and curation logic.
- Add LLM-based Reflector once the local pipeline is stable.
- Add LLM-based Generator/Agent in a later stage.

## Notes
This repository is in the early research phase and will be updated as the project progresses.
## MetaClaw Direction (parallel track)

In parallel with the ACE work documented below, we are exploring MetaClaw
(https://github.com/aiming-lab/MetaClaw) as a related skill-injection and
continual meta-learning framework, on the same problem of context evolution
in LLM agents.

**Status (2026-05-07):** Baseline established on 12-day MetaClaw-Bench-Small.
o4-mini achieves **36.3% accuracy** (22.1 / 61 questions correct), placing
between the paper's two reported baselines (Kimi-K2.5 21.4%, GPT-5.2 41.1%).
**file_check completion rate is 0.0% across all 12 days** — confirming the
paper's motivating finding that baseline agents cannot learn implicit user
preferences (timestamp formats, file naming, metadata schemas) without skill
injection.

See [`metaclaw_experiment_results/README.md`](./metaclaw_experiment_results/README.md)
for full setup, results, debug history, and next steps.

---
