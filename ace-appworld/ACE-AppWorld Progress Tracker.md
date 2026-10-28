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

- Saved the task evaluation results, model-call records, and final playbook. The shared model-call logs include token usage and estimated costs, but omit full prompts and responses.
- **Helpful/harmful counts:** We have not yet confirmed whether the original logs record how often each playbook entry was judged helpful or harmful. These counts would help us understand which advice was useful and which advice caused problems. If they are not recorded, we should add them.
- **Intermediate playbook snapshots:** The shared results include the final playbook. Saving a copy after each update would let us see how it changed during the run, rather than only seeing the end result. We still need to check whether the original outputs already contain these snapshots.

### Next steps

According to the project timetable, next week we will begin depth runs and carry forward any logging improvements identified in this week’s checks.
