"""Summarize a smoke-test run: bullet IDs captured, counter updates, empty responses.

Usage: python3 check_smoke.py results/smoke_gpt5mini_json
"""
import json, re, glob, sys
run = sorted(glob.glob(sys.argv[1] + "/ace_run_*"))[-1]
print("run:", run)
u = [json.loads(l) for l in open(run + "/bullet_usage_log.jsonl")]
ne = sum(1 for x in u if x["bullet_ids_used"])
print(f"1) samples where generator's bullet IDs were captured: {ne}/{len(u)}  (old code: always 0)")
pb = open(run + "/final_playbook.txt").read()
h = re.findall(r"helpful=(\d+) harmful=(\d+)", pb)
nz = sum(1 for a, b in h if int(a) + int(b) > 0)
print(f"2) playbook bullets: {len(h)}, with helpful/harmful > 0: {nz}")
toks = []
for f in glob.glob(run + "/detailed_llm_logs/*.json"):
    try:
        d = json.load(open(f))
        toks.append((d.get("response_num_tokens") or 0, len(d.get("response") or "")))
    except Exception:
        pass
empty = sum(1 for t, l in toks if l == 0)
print(f"3) LLM calls: {len(toks)}, empty responses: {empty}, max output tokens: {max(t for t,_ in toks) if toks else 0}")
print(open(run + "/final_results.json").read()[:600])
