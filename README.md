# Evolving Contexts for Scalable Skill Learning in LLM Agents

Capstone project for the MS in Applied Data Science at the University of Chicago, sponsored by Cisco AI Research (2026).

Team: Bosen Yang, Ginger Zhou, Zimo Jiang, Yuwei Tang

## Project

[ACE](https://github.com/ace-agent/ace) (Agentic Context Engineering) improves an LLM agent at inference time instead of through fine-tuning. A Generator answers each task, a Reflector reviews the answer, and a Curator adds what was learned to a playbook that is included in every later prompt. We studied which of ACE's design choices affect accuracy, changing one setting at a time and holding all others fixed.

The main experiments use FiNER, a financial entity tagging task, with GPT-5 mini as Generator, Reflector and Curator: 500 training, 250 validation and 441 test samples, on the official ACE code at commit `82709de`.

## Findings

**Training improves accuracy, but the settings we varied do not change how much.** Every run improved test accuracy over its own zero-shot evaluation by 2.7 to 5.0 points. Differences between batch sizes (4, 10, 20) and reflection rounds (0, 1, 3, 5) were within run-to-run noise. Zero-shot accuracy alone varied by 1.9 points across otherwise identical runs.

**Playbook growth is the main constraint.** The full playbook is included in every prompt, and its size is not capped (`playbook_token_budget` is only a hint to the Curator). At batch size 1, ACE's default, prompts exceeded GPT-5 mini's 272k-token input limit around step 250. At batch size 4, validation accuracy peaked at step 300 and then declined as the playbook kept growing.

**Larger batches cost less for the same gain.** Batch sizes 4 and 10 both gained 2.7 points. Batch size 10 took 3.7 hours instead of 9.5 and cost about 40% less.

**One reflection round is usually enough.** About 80% of wrong answers were corrected after one round, so higher caps were rarely used. Without reflection, the playbook grew the largest (581 bullets) and the final test score was the lowest.

**Bullet-usage tracking is off in ACE's default setting.** The Generator cites the playbook bullets it used, but without `json_mode` these citations never match ACE's parser, so the helpful and harmful counts are never updated. With `json_mode` on, citations were captured for 738 of 743 training samples. Even when the counts are tracked, shuffling or removing them made no measurable difference to accuracy.

**Not every bullet contributes.** Removing 60% of the playbook's bullets at random lowered accuracy. Removing the bullets never cited on the validation set did not.

**Playbooks transfer to a smaller model.** The GPT-5 mini playbook raised Qwen3.5-9B from 0.601 to 0.654 (+5.2 points) without fine-tuning. A pruned playbook with only the 131 cited bullets kept about 70% of the gain at a third of the prompt length. A playbook rewritten into 20 short bullets lost all of it.

Most settings were run once. Each results folder reports run-to-run variation and paired tests on the test set.

## Repository

| Folder | Contents |
|---|---|
| `ace-finer/` | Main experiments: setup, scripts, shared data split, patches and results. Start with its README. |
| `ace-finer/results/` | `batch_size/`, `reflection_rounds/`, `playbook_ablation/`, `small_model/`, `baseline_noplaybook/` |
| `ace-appworld/` | ACE on AppWorld (October 2026), before the experiments moved to FiNER |
| `appworld_small_model_results/` | Small-model baseline on AppWorld |
| `metaclaw_experiment_results/` | MetaClaw-Bench experiments, a parallel track |
| `ace_experiment_results/`, `round_ablation_results/`, `mini_ACE_baseline_model/` | Early ACE runs with gpt-4o-mini (April to May 2026) |

## Reproducing

Setup and run instructions are in `ace-finer/README.md`. Every run uses the official ACE code at commit `82709de` with patches that change API parameters only (`ace-finer/patches/`). Per-call LLM logs are not committed because of their size.

Notes from April to May 2026 are in the [previous README](https://github.com/bosen999/cisco-llm-agent-capstone/blob/adbbabd/README.md).
