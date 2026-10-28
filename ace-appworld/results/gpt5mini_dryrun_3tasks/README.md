# GPT-5-mini Three-Task Adaptation Dry-Run

This run exercises ACE adaptation on three AppWorld training tasks. Each report contains two passed checks and zero failed checks. It is not a held-out evaluation or an estimate of general task success.

| Task | Passed checks | Failed checks | LLM call records | Task cost file | Sum of logged LLM costs |
| --- | ---: | ---: | ---: | ---: | ---: |
| `82e2fac_1` | 2 | 0 | 3 | 0.01 | 0.02915225 |
| `82e2fac_2` | 2 | 0 | 7 | 0.02 | 0.04202685 |
| `82e2fac_3` | 2 | 0 | 6 | 0.04 | 0.04262475 |

The cost sources differ and are preserved separately in [summary.json](summary.json). The 16 LLM records sum to approximately 0.113804. Neither source is presented as a final provider bill; the discrepancy has not been fully reconciled.

## Evidence

- `tasks/`: evaluation reports and code/data version records for each task.
- `logs/`: sanitized LLM metadata and a terminal source summary. Full prompts, responses, credentials, and identifiers are omitted. The terminal event list is empty because no lines matched the strict export rule.
- `final_playbook.txt`: the playbook produced by adaptation; this is an output, not the initial input.
- `summary.json`: machine-readable counts and both cost sources.

## Optional reproduction of this historical smoke test

Reproduction is optional. For a new experiment, use the project-level [configuration guide](../../EXPERIMENT_CONFIGURATION.md).

After completing the general [environment setup](../../ENVIRONMENT_SETUP.md), run these commands from the execution checkout. Set `PROJECT` to the absolute path of the Capstone `ace-appworld/` directory first:

```bash
cp "$PROJECT/configs/ACE_offline_no_GT_adaptation.jsonnet" experiments/configs/
cp "$PROJECT/configs/ACE_dryrun_gpt5mini_3tasks.jsonnet" experiments/configs/
cp "$PROJECT/playbooks/appworld_initial_playbook.txt" experiments/playbooks/
mkdir -p experiments/dryrun_logs
set -o pipefail
appworld run ACE_dryrun_gpt5mini_3tasks 2>&1 | tee experiments/dryrun_logs/ace_gpt5mini_3tasks_terminal.log
```

The last command incurs model API costs. This config uses three training task IDs, one epoch, batch size one, a 12-step limit, and nominal limits of 0.25 per task and 1.0 overall. The generated playbook is written to `experiments/playbooks/ace_gpt5mini_dryrun_3tasks.txt`; task outputs go to `experiments/outputs/ACE_dryrun_gpt5mini_3tasks/`. Use the initial playbook, not the archived final output, as the starting input.

The [environment snapshot](environment.snapshot.json) records observed installed versions, not a conflict-free lockfile. See [dependency notes](../../ENVIRONMENT_SETUP.md) for the identified mismatch. The [provenance record](../../provenance.json) identifies the source baseline and fixes. These results were archived without rerunning the experiment.
