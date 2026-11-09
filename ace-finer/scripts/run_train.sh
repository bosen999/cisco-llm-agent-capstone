#!/bin/bash
# Unattended ACE FiNER training run with pre-flight checks, cost limit and sleep prevention.
# Uses run_finer.sh unchanged (shared settings) plus the extra args you pass.
#
# Usage:
#   ACE_DIR=/path/to/ace-finer-work SPLIT=full  LIMIT=300 bash run_train.sh NAME [extra args]
#   ACE_DIR=/path/to/ace-finer-work SPLIT=sub500 LIMIT=200 bash run_train.sh NAME [extra args]
# Example:
#   ACE_DIR=... SPLIT=full LIMIT=300 bash run_train.sh bs8_full_noshuf_s1 --batch_size 8 --no-augmented_shuffling
#
# SPLIT=full   -> official 1000 / 500 / 441
# SPLIT=sub500 -> shared 500 / 250 (seed 42) / 441, set up by use_split.sh
# The run keeps going if you close the terminal (nohup) and the Mac will not idle-sleep (caffeinate).
# Log: $ACE_DIR/results/finer/NAME.log
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="${1:?give a run name}"; shift
cd "${ACE_DIR:?set ACE_DIR to your patched ace checkout}"
SPLIT="${SPLIT:?set SPLIT=full or SPLIT=sub500}"
LIMIT="${LIMIT:?set LIMIT in USD}"
fail() { echo "PRE-FLIGHT FAILED: $*"; exit 1; }

git merge-base --is-ancestor 82709de050e1db6e6ef2f07bcb0393560b94992a HEAD || fail "ACE checkout is not based on 82709de"
git diff --quiet HEAD -- '*.py' || fail "uncommitted code changes in $ACE_DIR"
grep -q 'api_params.pop("temperature")' llm.py || fail "patch 01 missing"
grep -q 'capstone fix: IDs come as' ace/core/generator.py && fail "patch 02 is applied; the team uses patch 01 only"
grep -qE '^OPENAI_API_KEY=.+' .env 2>/dev/null || fail "no OPENAI_API_KEY in $ACE_DIR/.env"
[ -e "results/finer/$NAME" ] && fail "results/finer/$NAME already exists (never overwrite)"

SPLIT="$SPLIT" python3 - <<'PY' || fail "data check"
import hashlib, json, os
D = "./eval/finance/data/"
want = {
    "full": {"train_data": ("finer_train_batched_1000_samples.jsonl", 1000, "2b8d194eb3108f0395811522dc5d3f46248135c4e33c07fc2a5d8e0d012ca664"),
             "val_data": ("finer_val_batched_500_samples.jsonl", 500, "80ef2f057221f0ea963561957dd9ad36fb1a16419d88fc459495198d5e0c795e")},
    "sub500": {"train_data": ("finer_train_500_seed42.jsonl", 500, "d7fcd940eb623acd4eda833080b2917279132e5a699890dfdf9e76cd24a609ae"),
               "val_data": ("finer_val_250_seed42.jsonl", 250, "be8225cee6b8275e4dc8e48d0a69cd03d04dc1769a0663a5d8a0b577d438624b")},
}[os.environ["SPLIT"]]
want["test_data"] = ("finer_test_subset_006_seed42.jsonl", 441, "f6a13de6f55edf2c0cd850dea0d65f1834fa0c49ffcd97de48b2a709bf0bab85")
c = json.load(open(D + "sample_config.json"))["finer"]
for key, (fname, n, h) in want.items():
    assert c[key] == D + fname, f"{key} points to {c[key]}, expected {D + fname}"
    data = open(D + fname, "rb").read()
    assert hashlib.sha256(data).hexdigest() == h, f"{fname}: sha256 mismatch"
    assert sum(1 for l in data.splitlines() if l.strip()) == n, f"{fname}: not {n} lines"
    print(f"  {key}: {fname} ({n}) OK")
PY

mkdir -p results/finer
LOG="results/finer/$NAME.log"
{
  echo "run: $NAME"; echo "started: $(date)"; echo "ace: $(git rev-parse HEAD)"
  echo "split: $SPLIT"; echo "limit: \$$LIMIT"; echo "extra args: $*"
} > "results/finer/$NAME.info.txt"
echo "pre-flight OK: $NAME, split=$SPLIT, extra args: $*"

# Detach: caffeinate keeps the Mac awake while the job runs; nohup survives closing the terminal.
nohup caffeinate -dims bash -c '
  set -m
  bash "'"$HERE"'/run_finer.sh" "$@" &
  PID=$!
  set +m
  python3 "'"$HERE"'/cost_watch_finer.py" "$PID" "results/finer/'"$NAME"'" "'"$LIMIT"'" &
  WPID=$!
  RC=0; wait "$PID" || RC=$?
  wait "$WPID" || true
  echo "=== FINISHED $(date), exit code $RC"
' _ "$NAME" "$@" > "$LOG" 2>&1 &
echo "started in background (pid $!). Log: $ACE_DIR/$LOG"
echo "check progress: tail -f \"$ACE_DIR/$LOG\""
