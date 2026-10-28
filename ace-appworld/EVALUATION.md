# Score the three-task adaptation dry run

This step checks the saved answers and application database states from an already completed adaptation run. It does not call an LLM, execute the generator again, update a playbook, or measure a fixed playbook on held-out tasks.

## Two distinct runs

| Experiment name | Archived evidence |
| --- | --- |
| `ACE_dryrun_gpt5mini_3tasks` | [Original-run scoring evidence](results/gpt5mini_dryrun_3tasks_original/README.md) |
| `ACE_dryrun_gpt5mini_3tasks_venv1` | [Current validated baseline](results/gpt5mini_dryrun_3tasks/README.md) |

The user's original scoring snippet names the first experiment. The current baseline names the second. Both use `82e2fac_1`, `82e2fac_2`, and `82e2fac_3`, but their experiment identities must remain separate.

On 2026-10-28, the saved outputs for both runs were rescored locally using the existing `.venv1` environment. Each task passed its two checks, with zero failures; both runs yielded TGC 100.0 and SGC 100.0. The JSON summaries record the rescoring timestamp and evaluator source hash. These are fresh scoring summaries of existing outputs, not new adaptation runs or claims about the original run date/environment.

## What the original snippet saves

`evaluate_tasks(..., save_reports=True)` writes a per-task report under the execution checkout:

```text
experiments/outputs/<experiment_name>/tasks/<task_id>/evaluation/report.md
experiments/outputs/<experiment_name>/tasks/<task_id>/evaluation/version.txt
```

The returned `results` object contains individual and aggregate metrics. The snippet only prints those metrics; it does not explicitly save the returned dictionary or terminal output. Unlike `evaluate_dataset()`, `evaluate_tasks()` does not automatically write a separate aggregate JSON file. The original standalone pasted snippet was not identified as a saved script; the script below now makes the scoring process reusable.

## Reproduce scoring and save a summary

Use the execution checkout with AppWorld installed and the original task output databases present. The Capstone evidence folder alone is not sufficient to rerun scoring. From that checkout, activate its working environment and set the path to this repository's `ace-appworld/` directory:

```bash
export PROJECT="/absolute/path/to/cisco-llm-agent-capstone/ace-appworld"
export APPWORLD_ROOT="$PWD"
export APPWORLD_PROJECT_PATH="$PWD"

python "$PROJECT/scripts/evaluate_dryrun_results.py" \
  --experiment ACE_dryrun_gpt5mini_3tasks \
  --output /tmp/ace-original-evaluation-summary.json
```

For the current baseline, use `--experiment ACE_dryrun_gpt5mini_3tasks_venv1` and a different output filename. The script refuses to overwrite an existing summary. It uses `save_reports=False` to preserve the original per-task reports, then explicitly saves only experiment identity, evaluation scope, provenance, numeric aggregate metrics, and per-task success/counts. It does not export raw task databases, prompts, responses, or credentials.

## Interpret the metrics

- **TGC (task goal completion): 100.0%** — all 3 selected tasks succeeded; each task passed all of its checks.
- **SGC (scenario goal completion): 100.0%** — the selected tasks belong to one scenario, `82e2fac`, and all three succeeded. This is not evidence of success across multiple scenarios or the full test set.
- These reports check answer correctness and the absence of unintended application-data changes. Here, “no model changes” in the report means no changes to application data models, not LLM weights or the playbook.

The three training tasks were performed with an evolving playbook during adaptation. Scoring those saved outcomes does not replay all three tasks with the final playbook. For a separate held-out, fixed-playbook experiment, follow [Experiment configuration](EXPERIMENT_CONFIGURATION.md).
