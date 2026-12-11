#!/bin/bash
# Part 1 batch sweep, seed 2 (Zimo). Adapted from Yuwei's scripts/part1/run_sweep.sh.
# Train on train_30 -> check the playbook grew -> evaluate frozen playbook on test_24 -> score.
# Usage (from ~/Desktop/ace-appworld):  bash run_part1.sh 2 1        (anchor)
#                                       bash run_part1.sh 2 4 8 16  (batch sizes)
set -euo pipefail
cd "$(dirname "$0")"
source .venv/bin/activate
export APPWORLD_PROJECT_PATH="$PWD"
[ -f .env ] || { echo "Missing .env (needs OPENAI_BASE_URL and OPENAI_API_KEY)"; exit 1; }
set -a; source .env; set +a
grep -q 'kwargs.pop("extra_log_fields"' experiments/code/ace/lite_llm_generator.py || { echo "patch 03 missing"; exit 1; }
grep -q 'test_tracker, _ = appworld.evaluator.evaluate_task' src/appworld/environment.py || { echo "patch 01 missing"; exit 1; }
for f in data/datasets/train_30.txt data/datasets/test_24.txt; do [ -f "$f" ] || { echo "missing $f"; exit 1; }; done
SEED=$1; shift; [ $# -ge 1 ] || { echo "Usage: bash run_part1.sh SEED BS [BS ...]"; exit 1; }
OUT="$PWD/part1_out"; mkdir -p "$OUT/logs" "$OUT/results"
for BS in "$@"; do
  TR="ACE_train30_bs${BS}_s${SEED}"; EV="ACE_eval24_bs${BS}_s${SEED}"
  for n in "$TR" "$EV"; do [ -e "experiments/outputs/$n" ] && { echo "STOP: experiments/outputs/$n already exists (rename or delete it first)"; exit 1; }; done
  echo "=== TRAIN $TR $(date)"; T0=$(date +%s)
  python -u -m appworld.cli run "$TR" 2>&1 | tee "$OUT/logs/$TR.log"
  echo $(( $(date +%s)-T0 )) > "$OUT/logs/$TR.runtime_sec"
  PB="experiments/playbooks/train30_s${SEED}_bs${BS}.txt"
  [ -f "$PB" ] || { echo "STOP: trained playbook $PB not found"; exit 1; }
  N=$(grep -cE '^\s*\[[a-z]+-[0-9]+\]' "$PB" || true)
  FAILS=$(grep -ac "Curator chunk .* failed\|Curator JSON parsing failed\|Curator operation failed" "$OUT/logs/$TR.log" || true)
  echo "playbook bullets: $N (starter has 8); curator failures in log: $FAILS"
  [ "$N" -gt 8 ] || { echo "STOP: playbook did not grow, check the log before evaluating"; exit 1; }
  echo "=== EVAL $EV $(date)"; T0=$(date +%s)
  python -u -m appworld.cli run "$EV" 2>&1 | tee "$OUT/logs/$EV.log"
  echo $(( $(date +%s)-T0 )) > "$OUT/logs/$EV.runtime_sec"
  python -m appworld.cli evaluate "$EV" test_24 2>&1 | tee "$OUT/results/$EV.scores.txt"
  cp "experiments/outputs/$EV/evaluations/test_24.json" "$OUT/results/$EV.json" 2>/dev/null || true
  cp "$PB" "$OUT/results/train30_s${SEED}_bs${BS}_playbook.txt"
  echo "=== DONE bs=$BS seed=$SEED: train $(( $(cat "$OUT/logs/$TR.runtime_sec")/60 )) min, eval $(( $(cat "$OUT/logs/$EV.runtime_sec")/60 )) min"
done
