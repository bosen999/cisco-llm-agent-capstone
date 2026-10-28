# Environment Setup and Reproduction

## Execution environment

Use a separate checkout of the pinned ACE-AppWorld upstream repository. This Capstone directory contains the inputs and evidence, while that checkout contains the executable application, downloaded data, and local outputs. The upstream README specifies Python 3.11, Git LFS, and a source installation. The recorded local environment uses Python 3.11.15; see [environment.json](environment.json) for installed package versions. No GPU is required for this API-based workflow.

These commands follow the pinned upstream installation instructions. The packaging work verified patch application and configuration parsing, but did not perform a fresh installation or rerun paid API calls. Package installation is not locked by these commands: compare the resulting environment against the snapshot when reproducing the run.

## Prepare a fresh checkout

Run the following steps in order and stop if a command fails. Set `PROJECT` to the absolute path of this directory in your Capstone checkout.

```bash
PROJECT=/absolute/path/to/cisco-llm-agent-capstone/ace-appworld
git lfs install
git clone https://github.com/ace-agent/ace-appworld.git ace-appworld-repro
cd ace-appworld-repro
git checkout -b reproduce/ace-dryrun 928e86877d34cd10eaba159606386f93a1765090

git apply --check "$PROJECT/patches/01-evaluation-return.patch"
git apply "$PROJECT/patches/01-evaluation-return.patch"
git apply --check "$PROJECT/patches/02-sequential-batch-size.patch"
git apply "$PROJECT/patches/02-sequential-batch-size.patch"

cp "$PROJECT/configs/ACE_offline_no_GT_adaptation.jsonnet" experiments/configs/
cp "$PROJECT/configs/ACE_dryrun_gpt5mini_3tasks.jsonnet" experiments/configs/
cp "$PROJECT/playbooks/appworld_initial_playbook.txt" experiments/playbooks/

python3.11 -m venv .venv
source .venv/bin/activate
pip install -e .
pip install -e 'experiments[simplified]'
appworld install --repo
appworld download data
export APPWORLD_PROJECT_PATH="$PWD"
```

Provide `OPENAI_API_KEY` through your local secret-management method. Do not put the actual key in this repository or shell history. Keep downloaded data, `.env` files, and the virtual environment in the execution checkout and outside the shared package.

## Run the three-task adaptation

Review API spending before running. The configuration uses GPT-5-mini for generator, reflector, and curator; one epoch; batch size one; a 12-step limit; and nominal cost parameters of 0.25 per task and 1.0 overall. These are program parameters, not provider-side spending guarantees. The run uses no ground-truth solution code, but still performs task evaluation.

```bash
mkdir -p experiments/dryrun_logs
set -o pipefail
appworld run ACE_dryrun_gpt5mini_3tasks 2>&1 | tee experiments/dryrun_logs/ace_gpt5mini_3tasks_terminal.log
```

The generated playbook is written to `experiments/playbooks/ace_gpt5mini_dryrun_3tasks.txt` in the execution checkout. Task outputs are under `experiments/outputs/ACE_dryrun_gpt5mini_3tasks/`. Do not substitute the archived final playbook for the initial playbook when reproducing this adaptation run.

New raw logs need a new sanitization and security review before sharing. Model outputs may differ across reruns. Do not present these three training tasks as a `test_normal` or `test_challenge` benchmark.

## Verify the archived package

From this Capstone project's `ace-appworld/` directory, run:

```bash
shasum -a 256 -c manifest.sha256
```

Checksums detect differences relative to the manifest; they do not independently establish authenticity.
