#!/bin/bash
# Runs the bs=1 vs bs=4 pilot (12 train tasks each). PAID: expected roughly $2-6 total.
# Usage: bash run_pilot.sh            (runs bs1 then bs4)
#        bash run_pilot.sh ACE_pilot_bs4   (just one)
set -euo pipefail
CAP="$HOME/Desktop/Uchicago/26 SP/capstone I"
PILOT="$CAP/yuwei_batch_pilot"
PROJECT="$CAP/cisco-llm-agent-capstone/ace-appworld"
WORK="$CAP/ace-appworld-work"

cd "$WORK"
source .venv1/bin/activate
export APPWORLD_PROJECT_PATH="$PWD"
python -c "import appworld" 2>/dev/null || { echo "Environment not ready: run bash setup_env.sh first and make sure it prints SETUP DONE"; exit 1; }

cp "$PROJECT/configs/ACE_offline_no_GT_adaptation.jsonnet" experiments/configs/
cp "$PROJECT/playbooks/appworld_initial_playbook.txt" experiments/playbooks/
cp "$PILOT"/configs/*.jsonnet "$PILOT"/configs/*.json experiments/configs/
cp "$PILOT"/configs/frozen_*.txt experiments/playbooks/ 2>/dev/null || true

# API key: use ace-appworld-work/.env if present, otherwise reuse ace/.env
ENVF="$WORK/.env"; [ -f "$ENVF" ] || ENVF="$CAP/ace/.env"
set -a; source "$ENVF"; set +a
[ -n "${OPENAI_API_KEY:-}" ] || { echo "OPENAI_API_KEY not set in $ENVF"; exit 1; }

mkdir -p "$PILOT/logs"
NAMES=("$@"); [ ${#NAMES[@]} -eq 0 ] && NAMES=(ACE_pilot_bs1 ACE_pilot_bs4)
for NAME in "${NAMES[@]}"; do
  [ -f "experiments/configs/$NAME.jsonnet" ] || { echo "No config named $NAME"; exit 1; }
  if [ -e "experiments/outputs/$NAME" ]; then
    echo "STOP: experiments/outputs/$NAME already exists (rename/move it to rerun)"; exit 1
  fi
  echo "=== $NAME started $(date) ==="
  START=$(date +%s)
  python -u -m appworld.cli run "$NAME" 2>&1 | tee "$PILOT/logs/$NAME.log"
  END=$(date +%s)
  echo $((END-START)) > "$PILOT/logs/$NAME.runtime_sec"
  echo "=== $NAME finished in $(( (END-START)/60 )) min ==="
  if [[ "$NAME" == ACE_eval_dev_* ]]; then
    # full dev split -> official AppWorld TGC/SGC report
    appworld evaluate "$NAME" dev 2>&1 | tee "$PILOT/logs/$NAME.official_eval.txt" || true
  fi
done

python "$PILOT/summarize.py" "$WORK" "$PILOT" "${NAMES[@]}"
