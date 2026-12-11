"""Check whether the Generator's bullet IDs were captured in finished ACE runs.

For each run folder, compares the original regex (requires [xxx-00001]) with the
fixed regex (matches xxx-00001) on the logged Generator training responses, and
counts how many entries in bullet_usage_log.jsonl have a non-empty bullet list.

Usage (from the ACE repo root):
    python3 check_old_runs.py results/online_rounds1/ace_run_* results/online_rounds0/ace_run_*
"""
import glob
import json
import os
import re
import sys

OLD = re.compile(r"\[([a-z]{3,}-\d{5})\]")
NEW = re.compile(r"([a-z]{3,}-\d{5})")

for run in sys.argv[1:]:
    calls = old_hits = new_hits = 0
    for f in glob.glob(os.path.join(run, "detailed_llm_logs", "generator*train*.json")):
        try:
            resp = json.load(open(f)).get("response", "")
        except Exception:
            continue
        if not resp:
            continue
        calls += 1
        old_hits += bool(OLD.findall(resp))
        new_hits += bool(NEW.findall(resp))

    usage = [json.loads(l) for l in open(os.path.join(run, "bullet_usage_log.jsonl"))]
    captured = sum(1 for u in usage if u["bullet_ids_used"])

    print(f"{run}\n  generator train calls: {calls}, old regex hits: {old_hits}, "
          f"fixed regex hits: {new_hits}, usage entries with bullet IDs: {captured}/{len(usage)}")
