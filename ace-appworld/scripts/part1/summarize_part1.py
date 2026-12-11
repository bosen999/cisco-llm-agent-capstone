"""Summarize Part 1 runs: official and lenient TGC/SGC, answer-on-no-answer count, time, playbook size, calls, cost.
Usage: python summarize_part1.py WORK RESULTS_DIR OUT_DIR [BASELINE_DIR]
  WORK         execution checkout (experiments/outputs, experiments/playbooks, data/tasks)
  RESULTS_DIR  folder with logs/*.runtime_sec (the SW folder used by run_sweep.sh)
  OUT_DIR      where summary.csv / summary.md and per-run files are written
Lenient TGC ignores only the 'assert answers match' test on tasks whose ground-truth answer is null."""
import json, re, sys, shutil, collections, pathlib
work, sw, out = (pathlib.Path(p) for p in sys.argv[1:4]); out.mkdir(parents=True, exist_ok=True)
base_dir = pathlib.Path(sys.argv[4]) if len(sys.argv) > 4 else None
O = work / "experiments/outputs"; PB = work / "experiments/playbooks"; T = work / "data/tasks"
def gt(t): return json.load(open(T / t / "ground_truth/answer.json"))
def scores(ind):
    off = len_ = ans = 0; scen_o = {}; scen_l = {}
    for t, v in ind.items():
        ok = v["success"]; fails = v.get("failures", [])
        answer_fail = any(f["requirement"].startswith("assert answers match") for f in fails)
        okl = (all(f["requirement"].startswith("assert answers match") for f in fails) if (not ok and gt(t) is None) else ok)
        if gt(t) is None and answer_fail: ans += 1
        off += ok; len_ += okl
        s = t.rsplit("_", 1)[0]; scen_o.setdefault(s, []).append(ok); scen_l.setdefault(s, []).append(okl)
    n = len(ind); ns = len(scen_o); nnull = sum(gt(t) is None for t in ind)
    return dict(tasks=n, tgc=round(off/n*100,1), sgc=round(sum(all(x) for x in scen_o.values())/ns*100,1),
                lenient_tgc=round(len_/n*100,1), lenient_sgc=round(sum(all(x) for x in scen_l.values())/ns*100,1),
                answered_no_answer_tasks=f"{ans}/{nnull}")
def calls(run):
    roles = collections.Counter(); cost = 0.0
    for f in (O / run).rglob("lm_calls.jsonl"):
        for l in f.open():
            j = json.loads(l); o = j.get("output") or {}
            try: content = o["choices"][0]["message"]["content"] or ""
            except Exception: content = ""
            inp = j["input"]["messages"][-1]["content"]
            r = (j["input"].get("extra_log_fields") or {}).get("ace_role") or ("reflector" if "educator" in inp else ("curator" if '"operations"' in content else "generator"))
            roles[r] += 1; cost += o.get("cost") or 0
    return roles, round(cost, 2)
def minutes(name):
    f = sw / "logs" / f"{name}.runtime_sec"
    return round(int(f.read_text()) / 60) if f.exists() else ""
rows = []
if base_dir:
    for f in sorted(base_dir.glob("s*_test_24.json")):
        r = dict(run=f"baseline {f.stem.split('_')[0]}", **scores(json.load(open(f))["individual"])); rows.append(r)
for ev in sorted(O.glob("ACE_eval24_bs*_s*"), key=lambda p: tuple(int(x) for x in re.findall(r"\d+", p.name))):
    m = re.match(r"ACE_eval24_bs(\d+)_s(\d+)", ev.name); b, s = m.groups()
    rep = ev / "evaluations/test_24.json"
    if not rep.exists(): continue
    tr = f"ACE_train30_bs{b}_s{s}"; pb = PB / f"train30_s{s}_bs{b}.txt"
    troles, tcost = calls(tr); _, ecost = calls(ev.name)
    bullets = sum(1 for l in pb.read_text().splitlines() if re.match(r"\s*\[[a-z]+-\d+\]", l)) if pb.exists() else ""
    rows.append(dict(run=f"bs{b} s{s}", **scores(json.load(open(rep))["individual"]),
                     train_min=minutes(tr), eval_min=minutes(ev.name), curator_calls=troles.get("curator",""),
                     reflector_calls=troles.get("reflector",""), playbook_bullets=bullets,
                     playbook_kb=round(pb.stat().st_size/1024) if pb.exists() else "", train_cost=tcost, eval_cost=ecost))
    d = out / f"bs{b}_s{s}"; d.mkdir(exist_ok=True)
    shutil.copy(rep, d / "eval_test_24.json")
    txt = ev / "evaluations/test_24.txt"
    if txt.exists(): shutil.copy(txt, d / "eval_test_24.txt")
    if pb.exists(): shutil.copy(pb, d / "trained_playbook.txt")
keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open(out / "summary.csv", "w") as f:
    f.write(",".join(keys) + "\n")
    for r in rows: f.write(",".join(str(r.get(k, "")) for k in keys) + "\n")
with open(out / "summary.md", "w") as f:
    f.write("| " + " | ".join(keys) + " |\n|" + "---|" * len(keys) + "\n")
    for r in rows: f.write("| " + " | ".join(str(r.get(k, "")) for k in keys) + " |\n")
print(open(out / "summary.md").read())
