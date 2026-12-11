#!/bin/bash
# Run several training runs one after another, unattended.
# Each job is "NAME extra args...". Starts each with run_train.sh and waits for it to finish
# before starting the next. Stops the queue if a run fails its pre-flight or is stopped by the cost watch.
#
# Usage (detached, keeps the Mac awake for the whole queue):
#   ACE_DIR=... SPLIT=sub500 LIMIT=200 nohup caffeinate -dims bash run_queue.sh \
#     "bs4_sub500_noshuf --batch_size 4 --no-augmented_shuffling" \
#     "bs10_sub500_noshuf --batch_size 10 --no-augmented_shuffling" > queue.log 2>&1 &
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for job in "$@"; do
  read -r -a parts <<< "$job"
  NAME="${parts[0]}"
  echo "=== $(date) starting $NAME"
  bash "$HERE/run_train.sh" "${parts[@]}" || { echo "=== $(date) $NAME failed pre-flight, queue stopped"; exit 1; }
  LOG="$ACE_DIR/results/finer/$NAME.log"
  until grep -q "=== FINISHED" "$LOG" 2>/dev/null; do sleep 60; done
  grep "=== FINISHED" "$LOG"
  if [ -e "$ACE_DIR/results/finer/$NAME/STOPPED_BY_COST_WATCH.txt" ] || ! grep -q "exit code 0" "$LOG"; then
    echo "=== $(date) $NAME did not finish cleanly, queue stopped"; exit 1
  fi
done
echo "=== $(date) queue done"
