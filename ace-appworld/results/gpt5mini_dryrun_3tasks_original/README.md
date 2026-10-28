# Original three-task run: scoring evidence

Experiment: `ACE_dryrun_gpt5mini_3tasks` (without `_venv1`). This is the original run named in the user's `evaluate_tasks()` snippet. It is distinct from the [current validated baseline](../gpt5mini_dryrun_3tasks/README.md).

The existing saved task outputs were rescored on 2026-10-28 without rerunning any agent or model calls. All three tasks succeeded, with two passed checks and zero failed checks each. TGC and SGC are both 100.0%, over these three training tasks in one scenario only.

- `evaluation_summary.json`: independently regenerated numeric scoring summary, including the exact experiment name, selected task IDs, rescoring timestamp, and evaluator source hash.
- `tasks/<task_id>/evaluation_report.md`: copied existing local per-task report, containing the passed/failed checks.
- `tasks/<task_id>/appworld_version.txt`: copied version marker from the original report directory; this is an AppWorld version, not a Git commit identifier.

This is a narrow archive of original-run scoring evidence, not a replacement for the current validated baseline or a complete reproduction bundle for the original adaptation run. No raw database, model transcript, or credential is included.

See [scoring procedure and metric definitions](../../EVALUATION.md) for the runnable script and the distinction from held-out fixed-playbook evaluation.
