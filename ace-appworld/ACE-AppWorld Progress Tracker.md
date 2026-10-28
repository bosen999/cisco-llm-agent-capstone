# ACE-AppWorld Progress Tracker
This document keeps track of the project's weekly progresses following the proposed timeline.

## Project Timeline

**Target: Complete the workshop draft by December 7, 2026.**

| Task | Owners | Oct 26–Nov 1 | Nov 2–8 | Nov 9–15 | Nov 16–22 | Nov 23–29 | Nov 30–Dec 7 | Status |
| --- | --- | :---: | :---: | :---: | :---: | :---: | :---: | --- |
| Dry run + logging check | All | ● | | | | | | In progress |
| Depth runs | Ginger, Bosen | | ● | ● | | | | Planned |
| Batch runs | Yuwei, Zimo | | ● | ● | | | | Planned |
| Playbook ablations | Ginger, Bosen | | | ● | ● | | | Planned |
| Transfer runs | Yuwei, Zimo | | | | ● | ● | | Planned |
| Writing | All | | | | | ● | ● | Planned |

● = Scheduled work period.

Status options: Planned / In progress / Completed / Blocked.

### Current progress

- ACE-AppWorld: The three-task dry run passed. Logging checks are ongoing.
- Batch pipeline check (Yuwei): batch_size > 1 runs end to end after a third patch; results in `results/batch_runs/`.
- The status above does not yet confirm completion across all team members.

### Milestones

- [ ] Dry run and logging checks completed — November 1, 2026.
- [ ] Depth and batch runs completed — November 15, 2026.
- [ ] Playbook ablations completed — November 22, 2026.
- [ ] Transfer runs completed — November 29, 2026.
- [ ] Workshop draft completed — December 7, 2026.

## Week of October 26–November 1, 2026

This week’s focus is the dry run and logging check. The three-task dry run passed in the updated environment. We are checking whether the logs contain enough detail to support the upcoming experiments.

### Environment setup

- Set up the project using the upstream ACE-AppWorld repository at pinned revision `928e86877d34cd10eaba159606386f93a1765090` (**https://github.com/ace-agent/ace-appworld**), providing a consistent, clean source.
- Resolved dependency conflicts in a separate Python 3.11.15 environment. All 120 installed packages passed the dependency check, and both the AppWorld command-line interface and task loading worked.
- Saved the working package versions in `constraints.txt` and updated the setup instructions for teammates.

### Compatibility fix patches

- Fixed two problems in the upstream code. One part of the evaluation code expected a single return value but received multiple values. The runner also passed `batch_size` to a function that did not accept it, causing an unexpected-argument error.
- Saved both fixes as patch files and included them in the setup instructions, so teammates can apply the fixes without repeating the debugging. The patched code completed the dry run successfully.

### Dry run

- Ran GPT-5-mini on three training tasks in adaptation mode; completed and produced an updated playbook.
- All three tasks passed both evaluation checks: answer correctness and no unintended application-data changes. This confirms that the small-scale workflow runs successfully; this is a dry run and does not establish performance on the held-out test set.
- Updated the repository with this run’s configuration, dependency versions, evaluation reports, final playbook, and experiment logs. 

### Logging check

- Checked the original experiment logs and code. The run saved evaluation results, model-call records, reflection outputs, and the final playbook.
- **Helpful/harmful counts:** The logs contain helpful labels for individual playbook entries, but the code does not accumulate and save these counts. The label field names also vary between responses. We identified consistent tag recording and automatic counts as possible improvements to discuss with the client/advisor.
- **Intermediate playbook snapshots:** The code keeps a separate snapshot every 30 tasks. For smaller experiments, saving the initial playbook and a copy after each task would make changes easier to track. We will discuss this option with the client/advisor.
- The logging check is complete for this week. These findings are discussion items; no logging changes have been implemented yet.

### Batch pipeline check (Yuwei)

- Followed the setup instructions on a second machine; the environment installed without changes except one workaround: `uv` fails when the constraints path contains a space, so copy `constraints.txt` into the execution checkout first.
- Reproduced the three-task dry run with the identical config (bs=1): 3/3 tasks passed, each 2/2 tests, about $0.13. The two environments match.
- Found a second bug that only affects batch_size > 1. The parallel adaptation code passes a logging-only argument (`extra_log_fields`) to the OpenAI client, which rejects it. The reflector and curator calls fail, the code prints a warning and continues, and the playbook is never updated, so the run looks normal. Patch 02 does not cover this; it only fixes how `batch_size` is passed in `run.py`. Fixed in `patches/03-extra-log-fields.patch` (apply after 01 and 02).
- With patch 03, reran the three dry-run tasks with batch_size 2, 3 and 4 (otherwise identical config): all 3/3, curator updates applied every batch.
- 12-task pilot (4 training scenarios, max_steps 40): bs=1 passed 6/12 in 34 min ($0.71); bs=4 passed 7/12 in 17 min ($0.75). Batch is about 2x faster at the same cost and adds fewer playbook bullets (38 vs. 50). The accuracy difference is within noise at this size.
- Measured cost: about $0.06 per task for adaptation (all three roles) and about $0.03 per task for generator only. Network drops with `max_retries: 1` end the task with an error; longer runs should use `max_retries: 3`.
- Details, configs and per-task reports: `results/batch_runs/README.md`.

### Next steps

According to the project timetable, next week we will begin depth runs and carry forward any logging improvements identified in this week’s checks.
