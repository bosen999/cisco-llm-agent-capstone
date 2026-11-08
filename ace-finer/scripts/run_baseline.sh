#!/bin/bash
# No-learning baseline (Part 1 row 0): ACE's empty playbook, eval_only, full 441-sample FiNER test set.
# Uses run_finer.sh unchanged (same shared settings as every training run) with --mode eval_only.
# Usage: ACE_DIR=~/ace-finer-work bash run_baseline.sh REPEAT [check|run]
#   REPEAT 1, 2 or 3. check = pre-flight only, no API calls (default). run = paid.
# Env: LIMIT (USD, default 4) stops the run via cost_watch_finer.py; SW = folder for raw logs (default ~/finer_runs_out).
set -euo pipefail
REP=${1:?REPEAT}; MODE=${2:-check}
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_FINER="$(cd "$HERE/.." && pwd)"
ACE_DIR="${ACE_DIR:?set ACE_DIR to your patched ace checkout, e.g. ~/ace-finer-work}"
LIMIT="${LIMIT:-4}"; SW="${SW:-$HOME/finer_runs_out}"
NAME="baseline_noplaybook_r${REP}"
OUT="$REPO_FINER/results/baseline_noplaybook/r${REP}"
cd "$ACE_DIR"
fail() { echo "PRE-FLIGHT FAILED: $*"; exit 1; }

git merge-base --is-ancestor 82709de050e1db6e6ef2f07bcb0393560b94992a HEAD || fail "ACE checkout is not based on 82709de"
git diff --quiet HEAD -- '*.py' || fail "uncommitted code changes in $ACE_DIR"
grep -q 'api_params.pop("temperature")' llm.py || fail "patch 01 missing"
grep -q 'capstone fix: IDs come as' ace/core/generator.py || fail "patch 02 missing"
python3 - <<'PY' || fail "data config check"
import hashlib, json
c = json.load(open("eval/finance/data/sample_config.json"))["finer"]
assert c["test_data"] == "./eval/finance/data/finer_test_subset_006_seed42.jsonl", c["test_data"]
h = hashlib.sha256(open(c["test_data"][2:], "rb").read()).hexdigest()
assert h == "f6a13de6f55edf2c0cd850dea0d65f1834fa0c49ffcd97de48b2a709bf0bab85", h
n = sum(1 for l in open(c["test_data"][2:]) if l.strip())
assert n == 441, n
print("test set OK: 441 samples, sha256 f6a13de6...")
PY
[ -e "results/finer/$NAME" ] && fail "results/finer/$NAME exists (never overwrite; use a new REPEAT number)"
[ -e "$OUT" ] && fail "$OUT exists"
ENV_OK=0; [ -f .env ] && grep -qE '^OPENAI_API_KEY=.+' .env && ENV_OK=1
[ "$ENV_OK" = 1 ] || [ "$MODE" = check ] || fail "put OPENAI_API_KEY=... in $ACE_DIR/.env"
[ "$ENV_OK" = 1 ] || echo "WARNING: $ACE_DIR/.env has no OPENAI_API_KEY yet (needed before run)"
echo "pre-flight OK: $NAME, ACE $(git rev-parse --short HEAD), cost limit \$$LIMIT"
[ "$MODE" = check ] && { echo "check only: no API calls made"; exit 0; }
[ "$MODE" = run ] || fail "MODE must be check or run"

mkdir -p "$SW/logs" "$OUT"
python3 - "$NAME" "$REPO_FINER" > "$OUT/provenance.json" <<'PY'
import datetime, hashlib, json, platform, subprocess, sys
name, repo = sys.argv[1], sys.argv[2]
run = lambda *c, cwd=None: subprocess.run(c, capture_output=True, text=True, cwd=cwd).stdout.strip()
sh = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
print(json.dumps({
    "experiment": name, "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "ace_commit": run("git", "rev-parse", "HEAD"), "ace_base": "82709de050e1db6e6ef2f07bcb0393560b94992a",
    "capstone_commit": run("git", "rev-parse", "HEAD", cwd=repo),
    "patches_sha256": {p: sh(f"{repo}/patches/{p}") for p in ("01-gpt5-temperature.patch", "02-bullet-id-regex.patch")},
    "python": run(".venv/bin/python", "--version"), "platform": f"{platform.system()} {platform.release()} {platform.machine()}",
    "openai": run(".venv/bin/python", "-c", "import openai;print(openai.__version__)"),
    "uv_lock_sha256": sh("uv.lock"),
    "test_data": "eval/finance/data/finer_test_subset_006_seed42.jsonl", "test_data_sha256": sh("eval/finance/data/finer_test_subset_006_seed42.jsonl"),
    "command": f"run_finer.sh {name} --mode eval_only",
    "note": "no seed is sent to the API; GPT-5 default temperature (patch 01); repeats measure run-to-run variation",
}, indent=1))
PY
echo "=== RUN $NAME $(date)   log: $SW/logs/$NAME.log"
T0=$(date +%s)
set -m  # own process group, so the cost watch can stop uv and python together
ACE_DIR="$ACE_DIR" bash "$HERE/run_finer.sh" "$NAME" --mode eval_only > "$SW/logs/$NAME.log" 2>&1 &
PID=$!
set +m
python3 "$HERE/cost_watch_finer.py" "$PID" "results/finer/$NAME" "$LIMIT" | tee "$SW/logs/$NAME.cost_watch.log" &
WPID=$!
RC=0; wait "$PID" || RC=$?
wait "$WPID" || true
echo $(( $(date +%s)-T0 )) > "$SW/logs/$NAME.runtime_sec"
[ -e "results/finer/$NAME/STOPPED_BY_COST_WATCH.txt" ] && { echo "STOP: cost watch stopped $NAME"; exit 3; }
[ "$RC" = 0 ] || { echo "STOP: exit code $RC, see $SW/logs/$NAME.log"; exit 1; }
cp "$SW/logs/$NAME.runtime_sec" "results/finer/$NAME/runtime_sec.txt"
cp "$SW/logs/$NAME.runtime_sec" "$OUT/runtime_sec.txt"
python3 "$HERE/summarize_baseline.py" "results/finer/$NAME" "$OUT"
echo "=== DONE $NAME in $(( $(cat "$OUT/runtime_sec.txt")/60 )) min; reviewed outputs in $OUT (raw logs stay in $ACE_DIR/results and $SW)"
