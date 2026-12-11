# ACE-AppWorld Progress Tracker
This document keeps track of the project's weekly progresses following the proposed timeline.

## Project Timeline

**Target: Complete the workshop draft by December 7, 2026.**

| Task | Owners | Oct 26–Nov 1 | Nov 2–8 | Nov 9–15 | Nov 16–22 | Nov 23–29 | Nov 30–Dec 7 | Status |
| --- | --- | :---: | :---: | :---: | :---: | :---: | :---: | --- |
| Dry run + logging check | All | ● | | | | | | In progress |
| Depth runs | Ginger, Bosen | | ● | ● | | | | Planned |
| Batch runs | Yuwei, Zimo | | ● | ● | | | | Completed |
| Playbook ablations | Ginger, Bosen | | | ● | ● | | | Planned |
| Transfer runs | Yuwei, Zimo | | | | ● | ● | | Planned |
| Writing | All | | | | | ● | ● | Planned |

● = Scheduled work period.

Status options: Planned / In progress / Completed / Blocked.

### Current progress

- ACE-AppWorld setup (Ginger): The three-task adaptation dry run passed. Logging checks are recorded.
- Batch pipeline check (Yuwei): batch_size > 1 runs end to end after a third patch; results in `results/batch_runs/`.
- Part 1 batch sweep (Yuwei, Zimo): all planned runs done (bs 1 × 3 seeds, bs 4/8/16 × 2 seeds); results in `results/batch_runs/part1/`.
- The status above does not yet confirm completion across all team members.

### Milestones

- [ ] Dry run and logging checks completed — November 1, 2026.
- [ ] Depth and batch runs completed — November 15, 2026.
- [ ] Playbook ablations completed — November 22, 2026.
- [ ] Transfer runs completed — November 29, 2026.
- [ ] Workshop draft completed — December 7, 2026.

## Week of October 26–November 1, 2026

This week’s focus is the dry run and logging check. The three-task dry run passed in the updated environment. We are checking whether the logs contain enough detail to support the upcoming experiments.

### From Ginger:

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

- Reproduced the three-task dry run on my machine with the same config: 3/3 passed, environments match.
- Found a bug when batch_size > 1: the reflector and curator calls fail silently, so the playbook never updates. Fixed in `patches/03-extra-log-fields.patch` (apply after 01 and 02).
- 12-task pilot: bs=1 6/12 in 34 min, bs=4 7/12 in 17 min, about $0.06 per task for both. Details in `results/batch_runs/README.md`.

### Next steps

According to the project timetable, next week we will begin depth runs and carry forward any logging improvements identified in this week’s checks.

## Week of November 2–8, 2026

### Part 1 batch sweep (Yuwei, Zimo)

- Completed all planned batch runs: anchor (bs 1) with 3 seeds and bs 4, 8, 16 with 2 seeds each, on train_30 → test_24 with the baseline's settings. Details and per-run results: `results/batch_runs/part1/README.md`.
- Official TGC is far below the no-learning baseline (56.9) for 8 of 9 runs: anchor 18.0, bs 4 10.4, bs 8 8.3, bs 16 39.6 (means). In those runs the playbook taught the agent to submit a summary on tasks that expect no answer, which fails the answer check. The one exception (bs 16 seed 2) learned the correct rule and scored 70.8.
- Ignoring only that answer check, the batch runs are close to the baseline, while the anchor's much longer playbook also hurts the actions themselves.
- Larger batches train faster (about 99–132 min at bs 1 vs 33–45 min at bs 4–16) and produce smaller playbooks (96–140 bullets vs 24–62).
- Seed 2 added patch 04 (retry empty OpenRouter responses); anchor seed 2 was resumed after an interrupted run.

### Next steps

- Discuss the answer-format finding with Nesreen and whether to add a variant where the Reflector sees unit-test results.
- Start Part 2 ablations from the existing playbooks; define and implement depth for the depth sweep.

