"""Summarize the bs=1 vs bs=4 pilot: success, cost, tokens, runtime, playbook size.
Usage: python summarize.py <WORK dir> <PILOT dir> NAME [NAME ...]"""
import json, re, sys
from pathlib import Path

work, pilot, names = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
pilot_ids = json.loads((pilot / "configs/pilot_train12.task_ids.json").read_text())
task_ids = {f"ACE_align_dryrun_bs{b}": ["82e2fac_1", "82e2fac_2", "82e2fac_3"] for b in (1, 2, 3, 4)}
dev_ids = json.loads((pilot / "configs/pilot_dev30.task_ids.json").read_text())
full_dev = [l for l in (work / "data/datasets/dev.txt").read_text().split() if l]
task_ids.update({n: full_dev for n in ("ACE_eval_dev_initial", "ACE_eval_dev_bs1playbook", "ACE_eval_dev_fulltrain_bs1")})
task_ids["ACE_train_full_bs1"] = [l for l in (work / "data/datasets/train.txt").read_text().split() if l]
playbooks = {"ACE_pilot_bs1": "pilot_trained_bs1.txt", "ACE_pilot_bs4": "pilot_trained_bs4.txt",
             "ACE_align_dryrun_bs1": "align_dryrun_bs1.txt",
             "ACE_train_full_bs1": "fulltrain_bs1.txt",
             **{f"ACE_align_dryrun_bs{b}": f"align_dryrun_bs{b}.txt" for b in (2, 3, 4)}}

def num(pattern, text):
    m = re.search(pattern, text)
    return int(m.group(1)) if m else None

rows, per_task = [], []
for name in names:
    out = work / "experiments/outputs" / name
    if not out.exists():
        print(f"{name}: no outputs yet"); continue
    ids = task_ids.get(name, pilot_ids)
    n_pass = n_eval = 0
    passed = {}
    for t in ids:
        rep = out / "tasks" / t / "evaluation/report.md"
        if not rep.exists():
            per_task.append((name, t, "no report")); continue
        txt = rep.read_text()
        p, f = num(r"Num Passed Tests\s*:\s*(\d+)", txt), num(r"Num Failed Tests\s*:\s*(\d+)", txt)
        ok = f == 0 and (p or 0) > 0
        n_eval += 1; n_pass += ok; passed[t] = ok
        per_task.append((name, t, "PASS" if ok else f"FAIL ({p}/{(p or 0)+(f or 0)})"))

    cost = tin = tout = calls = 0
    for log in out.rglob("lm_calls.jsonl"):
        for line in log.open():
            try:
                o = json.loads(line).get("output", {}) or {}
            except json.JSONDecodeError:
                continue
            calls += 1
            cost += o.get("cost") or 0
            u = o.get("usage") or {}
            tin += u.get("prompt_tokens") or 0
            tout += u.get("completion_tokens") or 0

    rt = pilot / "logs" / f"{name}.runtime_sec"
    runtime_min = round(int(rt.read_text()) / 60, 1) if rt.exists() else None
    pb = work / "experiments/playbooks" / playbooks.get(name, "")
    bullets = sum(1 for l in pb.read_text().splitlines() if re.match(r"\s*\[[a-z]+-\d+\]", l)) if pb.is_file() else None

    scen = {}
    for t in ids:
        scen.setdefault(t.rsplit("_", 1)[0], []).append(passed.get(t, False))
    sgc = round(sum(all(v) for v in scen.values()) / len(scen), 3) if scen else None

    rows.append(dict(run=name, tasks_evaluated=n_eval, tasks_passed=n_pass,
                     success_rate=round(n_pass / n_eval, 3) if n_eval else None,
                     scenario_success=sgc,
                     lm_calls=calls, cost_usd=round(cost, 3),
                     cost_per_task=round(cost / len(ids), 3),
                     input_tokens=tin, output_tokens=tout,
                     runtime_min=runtime_min, playbook_bullets=bullets))

if rows:
    keys = list(rows[0])
    print("\n" + " | ".join(keys))
    for r in rows: print(" | ".join(str(r[k]) for k in keys))
    out_csv = pilot / ("pilot_summary.csv" if any(n.startswith("ACE_pilot") for n in names) else "train_full_summary.csv" if names == ["ACE_train_full_bs1"] else "eval_dev_summary.csv" if any(n.startswith("ACE_eval") for n in names) else "align_dryrun_summary.csv")
    with open(out_csv, "w") as f:
        f.write(",".join(keys) + "\n")
        for r in rows: f.write(",".join(str(r[k]) for k in keys) + "\n")
    print(f"\nSaved {out_csv}")
print("\nPer task:")
for n, t, s in per_task: print(f"  {n:15} {t:10} {s}")
