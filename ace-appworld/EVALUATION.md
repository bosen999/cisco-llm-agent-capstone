# Score the three-task adaptation dry run

This step checks the saved answers and application database states from an already completed adaptation run. It does not call an LLM, execute the generator again, update a playbook, or measure a fixed playbook on held-out tasks.

## Validated run

| Experiment name | Archived evidence |
| --- | --- |
| `ACE_dryrun_gpt5mini_3tasks_venv1` | [Current validated baseline](results/gpt5mini_dryrun_3tasks/README.md) |

The validated run uses `82e2fac_1`, `82e2fac_2`, and `82e2fac_3`. All scoring instructions and archived evidence on this page refer to this `_venv1` experiment.

On 2026-10-28, the saved outputs were rescored locally using the existing `.venv1` environment. Each task passed its two checks, with zero failures; TGC and SGC were both 100.0. The JSON summary records the rescoring timestamp and evaluator source hash. This is a fresh scoring summary of existing outputs, not a new adaptation run.

## What the scoring function saves

`evaluate_tasks(..., save_reports=True)` writes a per-task report under the execution checkout:

```text
experiments/outputs/<experiment_name>/tasks/<task_id>/evaluation/report.md
experiments/outputs/<experiment_name>/tasks/<task_id>/evaluation/version.txt
```

The returned `results` object contains individual and aggregate metrics. Printing those metrics does not save the returned dictionary or terminal output. Unlike `evaluate_dataset()`, `evaluate_tasks()` does not automatically write a separate aggregate JSON file. The script below makes the scoring process reusable and explicitly saves a summary.

## Reproduce scoring and save a summary

Use the execution checkout with AppWorld installed and the `_venv1` task output databases present. The Capstone evidence folder alone is not sufficient to rerun scoring. From that checkout, activate `.venv1` and set the path to this repository's `ace-appworld/` directory:

```bash
export PROJECT="/absolute/path/to/cisco-llm-agent-capstone/ace-appworld"
export APPWORLD_ROOT="$PWD"
export APPWORLD_PROJECT_PATH="$PWD"

python "$PROJECT/scripts/evaluate_dryrun_results.py" \
  --experiment ACE_dryrun_gpt5mini_3tasks_venv1 \
  --output /tmp/ace-venv1-evaluation-summary.json
```

The script accepts only the validated `_venv1` experiment and refuses to overwrite an existing summary. It uses `save_reports=False` to preserve the existing per-task reports, then explicitly saves only experiment identity, evaluation scope, provenance, numeric aggregate metrics, and per-task success/counts. It does not export raw task databases, prompts, responses, or credentials.

## Interpret the metrics

- **TGC (task goal completion): 100.0%** — all 3 selected tasks succeeded; each task passed all of its checks.
- **SGC (scenario goal completion): 100.0%** — the selected tasks belong to one scenario, `82e2fac`, and all three succeeded. This is not evidence of success across multiple scenarios or the full test set.
- These reports check answer correctness and the absence of unintended application-data changes. Here, “no model changes” in the report means no changes to application data models, not LLM weights or the playbook.

The three training tasks were performed with an evolving playbook during adaptation. Scoring those saved outcomes does not replay all three tasks with the final playbook. For a separate held-out, fixed-playbook experiment, follow [Experiment configuration](EXPERIMENT_CONFIGURATION.md).
