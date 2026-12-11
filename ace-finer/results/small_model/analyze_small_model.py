"""Metrics for the Qwen3.5-9B FiNER eval-only runs.

Usage: python3 analyze_small_model.py ACE_DIR/results/finer [RUN_A RUN_B ...]
Default runs: qwen35_9b_empty qwen35_9b_pb_bs4. The paired column uses the samples answered in all listed runs.
Prints, per run: official accuracy, no_answer, calls that hit the 16384-token output limit
(needs the local detailed_llm_logs), accuracy on answered samples, and accuracy on the
samples answered in both runs (paired comparison).
"""
import glob, json, os, sys

B = sys.argv[1].rstrip("/") + "/"
RUNS = sys.argv[2:] or ["qwen35_9b_empty", "qwen35_9b_pb_bs4"]
NA = "No final answer found"

def run_dir(n):
    return glob.glob(B + n + "/ace_run_*")[0]

def errors(n):
    d = json.load(open(run_dir(n) + "/test_test_results.json"))
    return {e["index"]: e for e in d["error_log"]["errors"]}

def label_acc(e):
    if e is None:
        return 1.0
    p, g = e["prediction"].split(","), e["ground_truth"].split(",")
    return sum(a == b for a, b in zip(p, g)) / len(g)

E = {n: errors(n) for n in RUNS}
noans = {n: {i for i, e in E[n].items() if e["prediction"] == NA} for n in RUNS}
both = [i for i in range(441) if all(i not in noans[n] for n in RUNS)]
out = {}
for n in RUNS:
    r = json.load(open(run_dir(n) + "/final_results.json"))["test_results"]
    logs = glob.glob(run_dir(n) + "/detailed_llm_logs/*.json")
    hit = sum(json.load(open(f))["response_num_tokens"] >= 16000 for f in logs) if logs else None
    out[n] = {
        "accuracy": round(r["accuracy"], 3),
        "no_answer": r["no_answer"],
        "hit_output_limit": hit,
        "accuracy_answered_only": round(r["accuracy"] * r["total"] / (r["total"] - r["no_answer"]), 3),
        "accuracy_on_both_answered": round(sum(label_acc(E[n].get(i)) for i in both) / len(both), 3),
    }
print(json.dumps({"answered_in_all_runs": len(both), "runs": out}, indent=1))
