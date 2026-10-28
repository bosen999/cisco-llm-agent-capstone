# ACE-AppWorld Capstone Project

This workstream provides the setup guidance, local compatibility fixes, experiment configuration guidance, and results for the team's ACE-AppWorld experiments. It is independent of the earlier work in `ace_experiment_results/`.

## Start a new experiment

1. Follow [Environment setup](ENVIRONMENT_SETUP.md) to prepare the pinned source baseline, apply the two verified fixes, and install and check dependencies.
2. Follow [Experiment configuration](EXPERIMENT_CONFIGURATION.md) to choose adaptation or fixed-playbook evaluation, a model, task IDs, a playbook, and spending limits.
3. Run in a separate execution checkout. Save the selected task IDs, configuration, code revision, environment record, and reviewed outputs under a new `results/<experiment-name>/` directory.

The current baseline passed dependency checks in an isolated Python 3.11.15 environment and a GPT-5-mini three-task adaptation run (six checks passed, zero failed). This smoke test checks the pipeline; it is not a held-out benchmark. Reproducing it is optional and is not a prerequisite for new experiments. See its [results and optional reproduction instructions](results/gpt5mini_dryrun_3tasks/README.md).

## Layout

```text
ace-appworld/
  README.md
  ENVIRONMENT_SETUP.md
  EXPERIMENT_CONFIGURATION.md
  ARCHITECTURE.md
  SECURITY_REVIEW.md
  constraints.txt           # Exact third-party versions used by setup
  configs/                  # Archived examples; choose/configure each new run
  patches/                  # Verified fixes against the pinned source baseline
  playbooks/                # Initial guidance; select inputs for each experiment
  results/
    gpt5mini_dryrun_3tasks/  # Validated pipeline check, including environment snapshot
  provenance.json
  UPSTREAM_LICENSE
  manifest.sha256
```

This directory does not vendor the full upstream application. A separate execution checkout holds the executable code, downloaded data, virtual environment, and raw outputs. The setup steps do not force a three-task dataset or a particular experiment mode.

## Supporting records

- [Dry-run scoring](EVALUATION.md) explains the per-task reports, TGC/SGC, and how to score saved outputs without rerunning the agent. It distinguishes the original experiment from the current `_venv1` baseline and includes a reusable scoring script.

- `provenance.json` identifies the source baseline and two local fix commits. Record a new revision with each experiment if you change that baseline.
- `UPSTREAM_LICENSE` preserves the license supplied with reused upstream materials.
- `manifest.sha256` supports file-integrity checks; it does not configure the environment.
- `constraints.txt` pins the exact third-party versions through the setup command.
- `results/gpt5mini_dryrun_3tasks/environment.snapshot.json` records the corresponding validated run environment. It is not read by the installer.

See [Architecture](ARCHITECTURE.md) for component responsibilities and [Security review](SECURITY_REVIEW.md) for sharing rules.
