# ACE-AppWorld Capstone Project

This directory is the independent ACE-AppWorld workstream within the Cisco Capstone repository. It contains project documentation, reproducible configuration, local compatibility patches, and experiment evidence. It is separate from the earlier experiments in `ace_experiment_results/`.

The project explores how an agent can improve its reusable playbook while solving tasks in AppWorld's simulated applications. The current milestone is a three-task GPT-5-mini adaptation dry-run. All three task reports contain two passed checks and zero failed checks. This validates a small training workflow; it is not a held-out benchmark or evidence of general performance.

## Start here

- [Environment setup and reproduction](ENVIRONMENT_SETUP.md)
- [Architecture and infrastructure](ARCHITECTURE.md)
- [Dry-run results and limitations](results/gpt5mini_dryrun_3tasks/README.md)
- [Security review and sharing policy](SECURITY_REVIEW.md)

## Repository layout

```text
ace-appworld/
  README.md
  ENVIRONMENT_SETUP.md
  ARCHITECTURE.md
  SECURITY_REVIEW.md
  UPSTREAM_LICENSE
  environment.json
  provenance.json
  manifest.sha256
  configs/                     # Experiment configuration and its base config
  patches/                     # Two local fixes against the pinned upstream
  playbooks/                   # Initial playbook used as an input
  results/
    gpt5mini_dryrun_3tasks/
      README.md
      summary.json
      final_playbook.txt       # Learned output, not the initial input
      logs/                    # Sanitized metadata only
      tasks/                   # Evaluation reports and version records
```

This is a reproducibility and evidence package, not a full vendored copy of the upstream application. Execution code, prompts, and benchmark data are obtained in a separate checkout using the setup instructions. No virtual environment, API key, raw task database, or full execution transcript is included here.

## Supporting records

| File | Purpose |
| --- | --- |
| `UPSTREAM_LICENSE` | Preserves the upstream license accompanying reused upstream material. |
| `environment.json` | Records the observed Python and installed package versions; it is an environment snapshot, not an installer or portable lockfile. |
| `provenance.json` | Identifies the upstream repository, base revision, and two local fix commits used for this milestone. |
| `manifest.sha256` | Records hashes of all project files except itself, using paths relative to this directory, to detect changed or incomplete files. It is not a signature or a malware scan. |

New experiments should receive their own directory under `results/`. Keep reusable documentation and inputs at project level, and retain run-specific outputs with the corresponding experiment. The current environment and provenance records describe the delivered dry-run baseline; preserve a per-run snapshot when future experiments use a different baseline.
