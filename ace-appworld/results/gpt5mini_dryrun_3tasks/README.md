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

## Reproduction

Follow the project-level [setup instructions](../../ENVIRONMENT_SETUP.md). The [configuration](../../configs/ACE_dryrun_gpt5mini_3tasks.jsonnet), [initial playbook](../../playbooks/appworld_initial_playbook.txt), [environment snapshot](../../environment.json), and [provenance](../../provenance.json) define this baseline. These archived files were reorganized without rerunning the experiment.
