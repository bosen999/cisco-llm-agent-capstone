"""Copy the reviewable outputs of one ACE FiNER training run into the repo.

Keeps metrics, configs, playbooks, curator operations and the bullet usage log
(gzipped; needed for counter-based ablations). Skips detailed_llm_logs (full
prompts/responses, ~1 GB). Writes:
  llm_usage.sanitized.json  per call: file name, role, model, tokens, seconds (no prompts or responses)
  summary.json              test/val metrics, playbook growth, tokens, estimated cost, runtime

Usage:
  python3 collect_run.py ACE_DIR/results/finer/NAME REPO/ace-finer/results/<group>/NAME
"""
import glob
import gzip
import json
import os
import re
import shutil
import sys
from datetime import datetime

IN_PRICE, OUT_PRICE = 0.25e-6, 2.0e-6  # GPT-5 mini list price per token, no caching discount

src_name, out = sys.argv[1].rstrip("/"), sys.argv[2].rstrip("/")
run = sorted(glob.glob(src_name + "/ace_run_*"))[-1]
os.makedirs(out, exist_ok=True)

KEEP = ["final_results.json", "run_config.json", "train_results.json", "val_results.json",
        "initial_test_results.json", "final_test_results.json", "pre_train_post_train_results.json",
        "best_playbook.txt", "final_playbook.txt", "curator_operations_diff.jsonl"]
for f in KEEP:
    if os.path.exists(os.path.join(run, f)):
        shutil.copy2(os.path.join(run, f), out)
if os.path.isdir(os.path.join(run, "intermediate_playbooks")):
    shutil.copytree(os.path.join(run, "intermediate_playbooks"), os.path.join(out, "intermediate_playbooks"), dirs_exist_ok=True)
bul = os.path.join(run, "bullet_usage_log.jsonl")
if os.path.exists(bul):
    with open(bul, "rb") as fi, gzip.open(os.path.join(out, "bullet_usage_log.jsonl.gz"), "wb") as fo:
        shutil.copyfileobj(fi, fo)
for extra in (src_name + ".info.txt",):
    if os.path.exists(extra):
        shutil.copy2(extra, os.path.join(out, "run_info.txt"))

usage, prompt, completion = [], 0, 0
for f in sorted(glob.glob(os.path.join(run, "detailed_llm_logs", "*.json"))):
    try:
        d = json.load(open(f))
    except Exception:
        continue
    p, c = d.get("prompt_num_tokens") or 0, d.get("response_num_tokens") or 0
    prompt += p; completion += c
    usage.append({"file": os.path.basename(f), "role": d.get("role"), "model": d.get("model"),
                  "prompt_tokens": p, "completion_tokens": c,
                  "seconds": round(d.get("total_time") or 0, 2)})
json.dump(usage, open(os.path.join(out, "llm_usage.sanitized.json"), "w"), indent=1)

final = json.load(open(os.path.join(run, "final_results.json")))
train = json.load(open(os.path.join(run, "train_results.json")))
cfg = json.load(open(os.path.join(run, "run_config.json")))

runtime_h = None
log = src_name + ".log"
info = src_name + ".info.txt"
if os.path.exists(log) and os.path.exists(info):
    s = re.search(r"started: (.*)", open(info).read())
    e = re.search(r"=== FINISHED (.*?), exit code", open(log).read())
    if s and e:
        fmt = "%a %b %d %H:%M:%S %Y"
        drop_tz = lambda t: re.sub(r" [A-Z]{2,5} ", " ", t.strip())  # e.g. "CST"; both times are in the same zone
        try:
            runtime_h = round((datetime.strptime(drop_tz(e.group(1)), fmt) - datetime.strptime(drop_tz(s.group(1)), fmt)).total_seconds() / 3600, 2)
        except ValueError:
            pass

summary = {
    "run": os.path.basename(src_name),
    "ace_run_folder": os.path.basename(run),
    "config": {k: cfg["config"].get(k) for k in
               ["batch_size", "max_num_rounds", "augmented_shuffling", "json_mode", "eval_steps",
                "save_steps", "curator_frequency", "playbook_token_budget", "api_provider"]},
    "models": {k: cfg.get(k) for k in ["generator_model", "reflector_model", "curator_model"]},
    "initial_test": final["initial_test_results"],
    "final_test": final["final_test_results"],
    "gain_pp": round(100 * (final["final_test_results"]["accuracy"] - final["initial_test_results"]["accuracy"]), 2),
    "best_val": final["training_results"]["best_validation_accuracy"],
    "per_eval": [{"step": r["step"], "val_accuracy": r["val_result"]["accuracy"],
                  "train_pre": r["train_result"]["pre_train_accuracy"],
                  "train_post": r["train_result"]["post_train_accuracy"],
                  "playbook_tokens": r.get("playbook_num_tokens"),
                  "playbook_bullets": r.get("playbook_stats", {}).get("total_bullets")} for r in train["results"]],
    "llm_calls": len(usage),
    "prompt_tokens": prompt,
    "completion_tokens": completion,
    "est_cost_usd_list_price": round(prompt * IN_PRICE + completion * OUT_PRICE, 2),
    "runtime_hours": runtime_h,
    "note": "Cost is estimated from logged tokens at GPT-5 mini list price; prompt-caching discounts are not logged, so the real charge is lower.",
}
json.dump(summary, open(os.path.join(out, "summary.json"), "w"), indent=1)
print(json.dumps({k: summary[k] for k in ["run", "gain_pp", "best_val", "llm_calls", "est_cost_usd_list_price", "runtime_hours"]}))
