#!/bin/bash
# Part 1 batch sweep: train on train_30, freeze, evaluate on test_24, official AppWorld scoring.
# Usage: bash run_sweep.sh SEED BS [BS ...]     e.g.  bash run_sweep.sh 1 1      (anchor seed 1)
#                                                     bash run_sweep.sh 1 4 8 16
set -euo pipefail
# WORK = your ACE-AppWorld execution checkout (with .venv1, data, patches 01-03 applied)
# SW   = a folder for configs/logs/results (default: this repo's configs/part1_batch + ./part1_out)
WORK="${WORK:?set WORK to your ace-appworld execution checkout, e.g. export WORK=~/ace-appworld-work}"
REPO_AW="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CFG="${CFG:-$REPO_AW/configs/part1_batch}"
SW="${SW:-$PWD/part1_out}"; mkdir -p "$SW"
SEED=$1; shift; [ $# -ge 1 ] || { echo "Usage: bash run_sweep.sh SEED BS [BS ...]"; exit 1; }
cd "$WORK"; source .venv1/bin/activate; export APPWORLD_PROJECT_PATH="$PWD"
python -c "import appworld" || { echo "env not ready"; exit 1; }
grep -q 'kwargs.pop("extra_log_fields"' experiments/code/ace/lite_llm_generator.py || { echo "patch 03 missing"; exit 1; }
cp -n "$CFG/train_30.txt" "$CFG/test_24.txt" data/datasets/ 2>/dev/null || true
for f in data/datasets/train_30.txt data/datasets/test_24.txt; do [ -f "$f" ] || { echo "missing $f"; exit 1; }; done
cp "$CFG"/*.jsonnet experiments/configs/
ENVF="$WORK/.env"; [ -f "$ENVF" ] || { echo "Create $WORK/.env with OPENAI_API_KEY (and OPENAI_BASE_URL for OpenRouter)"; exit 1; }
set -a; source "$ENVF"; set +a
if grep -q '"name": "openai/' "$CFG/ACE_train30_bs1_s1.jsonnet" && [ -z "${OPENAI_BASE_URL:-}" ]; then
  echo "Configs use OpenRouter model name but OPENAI_BASE_URL is not set in .env"; exit 1; fi
mkdir -p "$SW/logs" "$SW/results"
for BS in "$@"; do
  TR="ACE_train30_bs${BS}_s${SEED}"; EV="ACE_eval24_bs${BS}_s${SEED}"
  for n in "$TR" "$EV"; do [ -e "experiments/outputs/$n" ] && { echo "STOP: outputs/$n exists"; exit 1; }; done
  echo "=== TRAIN $TR  $(date)"; T0=$(date +%s)
  python -u -m appworld.cli run "$TR" 2>&1 | tee "$SW/logs/$TR.log"
  echo $(( $(date +%s)-T0 )) > "$SW/logs/$TR.runtime_sec"
  PB="experiments/playbooks/train30_s${SEED}_bs${BS}.txt"
  N=$(grep -cE '^\s*\[[a-z]+-[0-9]+\]' "$PB" || true)
  FAILS=$(grep -ac "Curator chunk .* failed\|Curator JSON parsing failed\|Curator operation failed" "$SW/logs/$TR.log" || true)
  echo "playbook bullets: $N (starter has 8); curator failures in log: $FAILS"
  [ "$N" -gt 8 ] || { echo "STOP: playbook did not grow, check the log before evaluating"; exit 1; }
  echo "=== EVAL $EV  $(date)"; T0=$(date +%s)
  python -u -m appworld.cli run "$EV" 2>&1 | tee "$SW/logs/$EV.log"
  echo $(( $(date +%s)-T0 )) > "$SW/logs/$EV.runtime_sec"
  python -m appworld.cli evaluate "$EV" test_24 2>&1 | tee "$SW/results/$EV.scores.txt"
  cp "experiments/outputs/$EV/evaluations/test_24.json" "$SW/results/$EV.json" 2>/dev/null || true
  cp "$PB" "$SW/results/train30_s${SEED}_bs${BS}_playbook.txt"
  echo "=== DONE bs=$BS seed=$SEED: train $(( $(cat "$SW/logs/$TR.runtime_sec")/60 )) min, eval $(( $(cat "$SW/logs/$EV.runtime_sec")/60 )) min"
done
