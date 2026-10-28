# Architecture and Infrastructure

## Scope

This document describes the pinned upstream baseline and the two verified local fixes. The sequential adaptation flow below illustrates the historical smoke test; new experiments select their own mode and task set through [Experiment configuration](EXPERIMENT_CONFIGURATION.md). The Capstone directory packages documentation and evidence; it is not a deployment service or a complete application checkout.

## Main components

| Component | Responsibility | Source in the execution checkout |
| --- | --- | --- |
| Experiment runner | Loads configuration and task IDs, chooses adaptation or evaluation, and selects sequential or parallel adaptation. | `experiments/code/ace/run.py` |
| Generator | Produces executable actions using task context, observations, and the current playbook. | `experiments/code/ace/adaptation_react.py` |
| AppWorld environment | Executes actions against simulated applications and returns observations. | `src/appworld/environment.py` |
| Reflector | Produces feedback used by the adaptation workflow. | `experiments/code/ace/adaptation_react.py` |
| Curator | Updates reusable playbook guidance from task experience and feedback. | `experiments/code/ace/adaptation_react.py` |
| Evaluator | Checks task outcomes and produces evaluation reports. | `src/appworld/evaluator.py` |

## Historical sequential adaptation flow

1. The runner resolves the dry-run Jsonnet configuration and its base configuration.
2. It loads the three explicit training task IDs and selects sequential adaptation because batch size is one.
3. The generator interacts with AppWorld through repeated action/observation steps, using the initial or updated playbook.
4. The adaptation workflow uses reflection, task evaluation, and curation to update the playbook. Disabling ground-truth solution code does not disable evaluation feedback.
5. The execution checkout retains task reports, raw logs, and the generated playbook. A reviewed export places only selected evidence in this project's `results/` directory.

## Local compatibility fixes

- `01-evaluation-return.patch` unpacks the tuple returned by `evaluate_task` and returns the expected test tracker in the local environment and server evaluation route.
- `02-sequential-batch-size.patch` passes `batch_size` to `solve_tasks` only for parallel adaptation, avoiding an unsupported argument in the sequential path.

Apply the patches in order to the base revision in [provenance.json](provenance.json). Their code matches the two local fix commits apart from whitespace cleanup.

## Infrastructure and data boundaries

Execution uses a local Python environment, a separate upstream checkout, downloaded AppWorld data, and external model API access. All three model roles used GPT-5-mini in the historical smoke test; future runs configure their models independently. No dedicated GPU, hosted server, or CI deployment is part of this delivery. Although a server-side evaluation route is patched, the archived dry-run does not demonstrate a deployed server.

Raw transcripts may contain simulated account credentials and other full payloads. Shared logs retain only approved metadata. Secrets, raw databases, downloaded upstream data, and virtual environments stay outside the Capstone delivery directory.
