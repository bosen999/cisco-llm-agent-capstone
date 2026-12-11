"""Summarize one no-learning baseline run (eval_only, empty playbook) without exporting prompts.

Usage: python summarize_baseline.py SAVE_PATH OUT_DIR [--expected-total 441]
Writes OUT_DIR/summary.json (ACE's default test metrics + usage + runtime) and
OUT_DIR/llm_usage.sanitized.json (per call: call id, role, model, tokens, seconds; no text)."""
import argparse, glob, json, os

IN_PRICE, OUT_PRICE = 0.25e-6, 2.0e-6
ap = argparse.ArgumentParser()
ap.add_argument("save_path")
ap.add_argument("out_dir")
ap.add_argument("--expected-total", type=int, default=441)
a = ap.parse_args()

runs = sorted(glob.glob(os.path.join(a.save_path, "ace_run_*_finer_eval_only")))
assert len(runs) == 1, f"expected exactly one eval_only run folder in {a.save_path}, found {runs}"
run = runs[0]
final = json.load(open(os.path.join(run, "final_results.json")))["test_results"]
config = json.load(open(os.path.join(run, "run_config.json")))

usage = []
for path in sorted(glob.glob(os.path.join(run, "detailed_llm_logs", "*.json"))):
    rec = json.load(open(path))
    usage.append({k: rec.get(k) for k in ("role", "call_id", "model", "prompt_num_tokens",
                                          "response_num_tokens", "call_time", "datetime")})
prompt = sum(u["prompt_num_tokens"] or 0 for u in usage)
completion = sum(u["response_num_tokens"] or 0 for u in usage)

summary = {
    "run_folder": os.path.basename(run),
    "mode": config.get("mode"),
    "playbook": "ACE empty playbook (no initial_playbook_path)",
    "test_results": final,  # ACE default: accuracy = per-label; correct/total = fully correct samples
    "checks": {
        "total_equals_expected": final.get("total") == a.expected_total,
        "llm_calls": len(usage),
        "calls_equal_expected": len(usage) == a.expected_total,
        "models": sorted({u["model"] for u in usage}),
    },
    "tokens": {"prompt": prompt, "completion_incl_reasoning": completion},
    "estimated_cost_usd": round(prompt * IN_PRICE + completion * OUT_PRICE, 4),
    "run_config": config,
}
rt = os.path.join(a.save_path, "runtime_sec.txt")
if os.path.exists(rt):
    summary["runtime_sec"] = int(open(rt).read().strip())
os.makedirs(a.out_dir, exist_ok=True)
json.dump(summary, open(os.path.join(a.out_dir, "summary.json"), "w"), indent=1)
json.dump(usage, open(os.path.join(a.out_dir, "llm_usage.sanitized.json"), "w"), indent=1)
r = final
print(f"accuracy (per label) {r.get('accuracy'):.4f} | fully correct samples {r.get('correct')}/{r.get('total')} | "
      f"no_answer {r.get('no_answer')} | calls {len(usage)} | est ${summary['estimated_cost_usd']}")
if not summary["checks"]["total_equals_expected"]:
    print(f"WARNING: total {r.get('total')} != {a.expected_total}: ACE drops samples whose evaluation raised an error")
