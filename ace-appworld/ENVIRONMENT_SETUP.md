# Environment Setup for New Experiments

This guide prepares a local machine to run the team's ACE-AppWorld experiments. Dataset selection, task count, model settings, and experiment mode are configured separately in [Experiment configuration](EXPERIMENT_CONFIGURATION.md). The archived dry-run is not the default experiment.

## Prerequisites and directory roles

Install Git, Git LFS, and Python 3.11 first. `git lfs install` configures an already installed Git LFS tool; `python3.11 -m venv` requires Python 3.11 to exist. These commands target a macOS/Linux-style shell. Obtain the Capstone branch containing this directory before starting.

Use two separate directories:

- Capstone `ace-appworld/`: shared instructions, patches, configurations, and reviewed results.
- A fresh `ace-appworld-work/` checkout: executable upstream source, local virtual environment, data, and raw outputs.

Replace the placeholder below with the absolute path to the Capstone project directory. Run commands in order and stop on failure. Choose a new checkout location to avoid overwriting existing work.

## Pin the source and apply verified fixes

```bash
PROJECT="/absolute/path/to/cisco-llm-agent-capstone/ace-appworld"
git lfs install
git clone https://github.com/ace-agent/ace-appworld.git ace-appworld-work
cd ace-appworld-work
git checkout -b capstone/experiments 928e86877d34cd10eaba159606386f93a1765090

git apply --check "$PROJECT/patches/01-evaluation-return.patch"
git apply "$PROJECT/patches/01-evaluation-return.patch"
git apply --check "$PROJECT/patches/02-sequential-batch-size.patch"
git apply "$PROJECT/patches/02-sequential-batch-size.patch"
```

The pinned revision is the source baseline on which the local fixes were verified. Pinning source code does not pin Python dependencies. When upgrading upstream, check whether the fixes are already present before applying them again.

| Observed compatibility issue | Verified correction |
| --- | --- |
| Evaluation callers treated the evaluator's tuple return as a single tracker. | Patch 01 unpacks the return and uses the tracker in local and server evaluation routes. |
| The sequential `solve_tasks` method does not accept `batch_size`, but the runner passed it anyway. | Patch 02 passes that argument only for parallel adaptation. |

These patches preserve concrete fixes from the local setup experience; they are not specific to the three task IDs in the historical run.

## Install Python packages

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m pip install -e 'experiments[simplified]'
python -m pip check
```

These are the same two source installations as `pip install -e .` and `pip install -e 'experiments[simplified]'`. Using `python -m pip` explicitly ties the installer to the active Python interpreter. The first installs the main project and its declared dependencies. The second installs the experiment package and its `simplified` extra dependencies. Editable mode uses the local source, including the patches.

If `python -m pip` reports that pip is missing, verify the active interpreter and provision pip in that environment before continuing. Do not silently use a global pip targeting another Python. Some externally managed environments do not include pip; the existing local execution environment was one such case when checked.

### What the version snapshot does and does not do

The historical [environment snapshot](results/gpt5mini_dryrun_3tasks/environment.snapshot.json) is a record for comparison and diagnosis. Neither installation command reads it. Actual dependency requirements come from the source package metadata, including `pyproject.toml` and `experiments/setup.py`. Since many requirements allow a range of versions, a fresh install can select different versions.

The snapshot is not a lockfile or an installation recipe. Do not blindly install every recorded version or describe it as a fully compatible environment. A read-only check of the local installed package metadata on October 27, 2026 found this declared mismatch:

- `huggingface_hub` 1.33.0 requires `click>=8.4.2,<9.0.0`, while the installed `click` is 8.1.8.

This establishes a dependency mismatch, not the cause of a particular runtime failure. The historical task reports passed despite this environment; that does not validate every dependency or command. The exact earlier conflict-resolution commands have not been recovered, so this guide does not invent a recommended downgrade or upgrade.

For a new environment, run `python -m pip check` after installation and after dependency adjustments. Resolve reported conflicts against the requirements of all affected packages, then verify the CLI and the intended experiment path. Record any validated version constraints and the reason for them. If a shared constraints file is introduced later, explicitly pass it to both installation commands with `-c`; merely storing a JSON snapshot cannot enforce versions.

## Prepare AppWorld code and data

After dependency issues are resolved:

```bash
appworld install --repo
appworld download data
export APPWORLD_PROJECT_PATH="$PWD"
```

`appworld install --repo` unpacks bundled application, test, and generation source into this checkout. Run it from the repository root. `appworld download data` downloads the task data; selecting a subset later does not require downloading a different package. In this version, the download command removes an existing target `data/` directory before replacing it, so use a fresh checkout or preserve any existing changes first.

Provide the model provider's API key through a local mechanism the program actually reads. Keep secrets, raw databases, downloaded data, and virtual environments out of the shared Capstone directory. Setting up this environment does not run a paid model experiment.

## Check readiness and configure a run

```bash
python -m pip check
appworld --help
```

These checks verify dependency metadata and CLI startup, not end-to-end experiment correctness. Continue to [Experiment configuration](EXPERIMENT_CONFIGURATION.md) to select the task set and run mode. An optional small smoke test can be useful after environment changes; repeating the archived three-task run is not required.

For later terminal sessions, enter the execution checkout, activate `.venv`, and set `APPWORLD_PROJECT_PATH` again. Set `PROJECT` again when you need to copy shared files.
