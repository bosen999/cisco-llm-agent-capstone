# Environment Setup for New Experiments

This is the current validated setup baseline for the team's ACE-AppWorld work. An isolated `.venv1` environment on macOS with Python 3.11.15 passed dependency checks (120 packages), CLI startup, task loading, and a GPT-5-mini three-task adaptation run: all six task checks passed. This verifies the local workflow, not every platform, model, or task set.

## Prerequisites

Install Git, Git LFS, uv, and Python 3.11. Obtain the Capstone branch containing this directory. Use a separate execution checkout for source, data, environment, and raw logs. Replace the `PROJECT` placeholder below with the absolute path to this Capstone `ace-appworld/` directory. Run each step in order and stop on error.

## Pin source and apply the two verified fixes

```bash
PROJECT="/absolute/path/to/cisco-llm-agent-capstone/ace-appworld"
git lfs install
git clone https://github.com/ace-agent/ace-appworld.git ace-appworld-work
cd ace-appworld-work
git checkout -b capstone/experiments 928e86877d34cd10eaba159606386f93a1765090
git lfs pull

git apply --check "$PROJECT/patches/01-evaluation-return.patch"
git apply "$PROJECT/patches/01-evaluation-return.patch"
git apply --check "$PROJECT/patches/02-sequential-batch-size.patch"
git apply "$PROJECT/patches/02-sequential-batch-size.patch"
```

Patch 01 corrects evaluation return-value unpacking. Patch 02 passes `batch_size` only to parallel adaptation, avoiding the unexpected-argument error in sequential adaptation and evaluation. Pinning the source makes these patches applicable; it does not pin Python dependencies.

## Create an isolated environment and install dependencies

```bash
uv venv --python python3.11 .venv1
uv pip install --python .venv1/bin/python -c "$PROJECT/constraints.txt" -e . -e 'experiments[simplified]'
uv pip check --python .venv1/bin/python
source .venv1/bin/activate
```

The local validation used Python 3.11.15. The `--python` argument explicitly selects the new environment even if an older one is active. `constraints.txt` pins the 118 third-party package versions exported from that validated environment; the two AppWorld packages are installed from the pinned, patched source. Unlike a JSON snapshot, this file is actually read by the installation command. Constraints restrict versions of packages selected by the installation; they do not independently request installation of every listed package. Platform-specific requirements can differ.

The successful fresh installation originally supplied the following teammate-derived ranges together with both editable packages in one uv command. The exported exact versions now remove ambiguity for the shared baseline:

| Package | Range used for the successful installation | Installed version |
| --- | --- | --- |
| openai | `>=1.74,<2` | `1.109.1` |
| httpx | `>=0.27,<0.28` | `0.27.2` |
| litellm | `>=1.74,<1.79` | `1.78.7` |
| pydantic | `>=2.10.1,<2.12` | `2.11.10` |
| click | `<8.2` | `8.1.8` |
| typer | Selected by project dependencies | `0.12.5` |
| together | `>=1.5.5,<1.6` | `1.5.35` |
| huggingface-hub | `<1.0` | `0.36.2` |

This combination preserves the older Click/Typer CLI path, avoids newer Hub requirements for a newer Click, and uses the Pydantic range identified in the team's compatibility notes. The full installed environment passed `uv pip check`. The exact constraints were exported afterward; a second installation from that exported file has not been performed. The [environment snapshot](results/gpt5mini_dryrun_3tasks/environment.snapshot.json) is the corresponding run record, not a separate installation mechanism.

## Prepare AppWorld and verify readiness

From the execution checkout with `.venv1` active:

```bash
export APPWORLD_PROJECT_PATH="$PWD"
python -m appworld.cli install --repo
python -m appworld.cli download data
python -m appworld.cli --help
uv pip check --python .venv1/bin/python
```

The install command unpacks bundled source. The download command prepares AppWorld data and replaces an existing target `data/` directory, so run it only for a fresh checkout or after preserving existing data changes. The `.venv1` validation reused already-prepared source/data in the existing checkout; it did not test a second download. Do not rerun these preparation commands merely to switch Python environments.

To check task loading without model calls:

```bash
python - <<'PYCODE'
from appworld.task import Task, load_task_ids
ids = load_task_ids("test_normal")
print("test_normal task count:", len(ids))
Task.load(task_id=ids[0])
print("Successfully loaded task:", ids[0])
PYCODE
```

Local validation found 168 task IDs and loaded `3d9a636_1`. This reads a task; it does not execute the test set.

## Configure and run your experiment

Continue to [Experiment configuration](EXPERIMENT_CONFIGURATION.md) to choose a model, protocol, task subset, playbook, and limits. The [three-task smoke test](results/gpt5mini_dryrun_3tasks/README.md) is optional, not the default research experiment.

Provide provider credentials through environment variables or a local `.env` explicitly loaded by your launcher. Do not assume a `.env` file is automatically read. Never commit keys, environments, raw task databases, or unsanitized logs. In a new terminal, enter the execution checkout, activate `.venv1`, and export `APPWORLD_PROJECT_PATH` again.
