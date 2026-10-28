#!/bin/bash
# One-time setup, following Bosen's ENVIRONMENT_SETUP.md (branch ace-appworld-capstone).
# Creates "capstone I/ace-appworld-work" as the execution checkout. No model calls, no cost.
set -euo pipefail
CAP="$HOME/Desktop/Uchicago/26 SP/capstone I"
PROJECT="$CAP/cisco-llm-agent-capstone/ace-appworld"
WORK="$CAP/ace-appworld-work"

for c in git git-lfs uv; do
  command -v "$c" >/dev/null || { echo "Missing $c -> run: brew install $c"; exit 1; }
done
[ -d "$PROJECT/patches" ] || { echo "Bosen's branch not found. In cisco-llm-agent-capstone run: git checkout ace-appworld-capstone"; exit 1; }
# Safe to re-run: each step is skipped if already done.
git lfs install
if [ ! -d "$WORK/.git" ]; then
  git clone https://github.com/ace-agent/ace-appworld.git "$WORK"
  cd "$WORK"
  git checkout -b capstone/experiments 928e86877d34cd10eaba159606386f93a1765090
  git lfs pull
fi
cd "$WORK"
for p in 01-evaluation-return 02-sequential-batch-size; do
  if git apply --reverse --check "$PROJECT/patches/$p.patch" 2>/dev/null; then
    echo "patch $p already applied"
  else
    git apply --check "$PROJECT/patches/$p.patch"
    git apply "$PROJECT/patches/$p.patch"
  fi
done

uv python install 3.11
[ -x .venv1/bin/python ] || uv venv --python 3.11 .venv1
# uv breaks on spaces in the constraints path ("26 SP/capstone I"), so use a local copy
cp "$PROJECT/constraints.txt" ./capstone_constraints.txt
uv pip install --python .venv1/bin/python -c capstone_constraints.txt -e . -e 'experiments[simplified]'
uv pip check --python .venv1/bin/python

source .venv1/bin/activate
export APPWORLD_PROJECT_PATH="$PWD"
python -m appworld.cli install --repo
[ -d data/tasks ] || python -m appworld.cli download data
python - <<'PY'
from appworld.task import Task, load_task_ids
ids = load_task_ids("test_normal"); print("test_normal tasks:", len(ids))
Task.load(task_id="07b42fd_1"); print("Loaded 07b42fd_1 OK")
PY
echo "SETUP DONE. Next: bash run_pilot.sh"
