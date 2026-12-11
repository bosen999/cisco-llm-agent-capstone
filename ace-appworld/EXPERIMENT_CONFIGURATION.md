# Configure and Run a New Experiment

Complete [Environment setup](ENVIRONMENT_SETUP.md) first. The following choices belong to each experiment, not to environment installation.

## Choose the experiment protocol

| Goal | Configuration |
| --- | --- |
| Build or update a playbook from training tasks | `run_type: "ace-adaptation"`; choose the intended training task set and initial playbook. |
| Measure performance with a fixed playbook | `run_type: "ace-evaluation"`; select the evaluation set and a fixed playbook input. |
| Study learning during test-time interaction | Use an explicitly documented adaptation protocol; do not label it fixed-playbook evaluation. |

The validated dry-run config is adaptation. Replacing its task IDs with test IDs would still update the playbook. For fixed-playbook evaluation, start with the pinned upstream `experiments/configs/ACE_offline_no_GT_evaluation.jsonnet` instead. Its model, playbook path, and spending defaults must be reviewed and changed for the new experiment.

## Example: select the first 24 test-normal tasks

In the execution checkout with the environment active, save the exact selection:

```bash
python - <<'PYCODE'
import json
from pathlib import Path
from appworld.task import load_task_ids

task_ids = load_task_ids("test_normal")[:24]
assert len(task_ids) == 24
path = Path("experiments/configs/test_normal_first24.task_ids.json")
path.write_text(json.dumps(task_ids, indent=2) + "\n")
print(f"Saved {len(task_ids)} task IDs to {path}")
PYCODE
```

“First” means the order returned by `load_task_ids` for the installed data version. Save the IDs and data version with the results so the subset is explicit. This selection does not execute tasks or call a model.

Copy the appropriate upstream config to a new descriptive name, such as `experiments/configs/ACE_eval_test_normal_first24.jsonnet`. In that config, add a top-level Jsonnet local declaration:

```jsonnet
local selected_task_ids = import "test_normal_first24.task_ids.json";
```

Inside its `config` object, set:

```jsonnet
dataset: "test_normal",
task_ids: selected_task_ids,
```

The pinned runner gives explicit `task_ids` priority over dataset-based selection. Remove any old three-task list; changing only `dataset` would not override that list. Do not pass a single-task CLI override when intending to run all 24 tasks. The guide describes a new experiment; no 24-task result has been produced by this documentation update.

## Review before execution

- **Mode:** choose the correct `run_type` and matching agent type, using the corresponding upstream configuration as a starting point.
- **Models:** choose provider and model deliberately. Evaluation uses the generator; adaptation also involves reflection and curation. Model-specific arguments must be compatible with the selected model.
- **Playbook:** evaluation requires an existing `trained_playbook_file_path`. Record whether it is an initial baseline or a playbook trained on other tasks. Do not assume the three-task dry-run output is the intended evaluation input. Adaptation needs a selected initial input and a distinct output path.
- **Limits:** review `max_steps`, `max_cost_per_task`, `max_cost_overall`, retry settings, and concurrency. Do not assume a three-task budget is appropriate for 24 tasks. The current sequential adaptation counter checks only cumulative generator costs; it does not enforce the per-task setting or include reflector/curator costs. These are not hard provider-side spending caps.
- **Output identity:** use a new experiment/config name and avoid overwriting earlier runs.

After editing and validating the configuration, the corresponding command is:

```bash
appworld run ACE_eval_test_normal_first24
```

This command requires the config you created and reviewed above; it calls the model and can incur fees. The experiment name matches the config filename without `.jsonnet`.

## Record evidence

Save the final config, explicit task IDs, data version, source revision and applied patches, selected input playbook, environment snapshot, and reviewed results under `results/<experiment-name>/`. Sanitize logs before sharing. For a 24-task subset, calculate and label metrics over those exact tasks; do not present a full-split evaluation as though all test-normal tasks were run.
