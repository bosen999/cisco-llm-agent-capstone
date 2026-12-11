#!/bin/bash
# Re-run experiments that failed (e.g. network drop). Old outputs are kept with a _failed_<time> suffix.
# Usage: bash rerun.sh ACE_align_dryrun_bs3 ACE_align_dryrun_bs4
set -euo pipefail
CAP="$HOME/Desktop/Uchicago/26 SP/capstone I"
W="$CAP/ace-appworld-work/experiments"
P="$CAP/yuwei_batch_pilot"
TS=$(date +%H%M)
if pgrep -f "appworld.cli run" >/dev/null; then echo "Something is still running, wait for it to finish"; exit 1; fi
for NAME in "$@"; do
  [ -d "$W/outputs/$NAME" ] && mv "$W/outputs/$NAME" "$W/outputs/${NAME}_failed_$TS"
  for f in "$P/logs/$NAME.log" "$P/logs/$NAME.runtime_sec"; do
    [ -f "$f" ] && mv "$f" "${f%.*}_failed_$TS.${f##*.}"
  done
  BS=${NAME##*_bs}
  PB="$W/playbooks/align_dryrun_bs$BS.txt"
  [[ "$NAME" == ACE_pilot_* ]] && PB="$W/playbooks/pilot_trained_bs$BS.txt"
  [ -f "$PB" ] && mv "$PB" "${PB%.txt}_failed_$TS.txt"
done
bash "$P/run_pilot.sh" "$@"
