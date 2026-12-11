"""Stop a running ACE FiNER job if its estimated LLM cost passes a limit.

Usage: python cost_watch_finer.py PID SAVE_PATH LIMIT_USD [--interval S]

ACE logs one JSON file per LLM call under SAVE_PATH/<run>/detailed_llm_logs/ with prompt and
completion token counts (completion includes reasoning tokens). Cost = tokens x GPT-5 mini list
price ($0.25 / 1M input, $2.00 / 1M output, litellm 1.78.7 table). Cached-input discounts are not
logged by ACE, so this slightly overestimates."""
import argparse, glob, json, os, signal, sys, time

IN_PRICE, OUT_PRICE = 0.25e-6, 2.0e-6

ap = argparse.ArgumentParser()
ap.add_argument("pid", type=int)
ap.add_argument("save_path")
ap.add_argument("limit", type=float)
ap.add_argument("--interval", type=int, default=15)
a = ap.parse_args()


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def snapshot():
    calls = prompt = completion = 0
    for path in glob.glob(os.path.join(a.save_path, "*", "detailed_llm_logs", "*.json")):
        try:
            rec = json.load(open(path))
        except (OSError, json.JSONDecodeError):
            continue  # file still being written
        calls += 1
        prompt += rec.get("prompt_num_tokens") or 0
        completion += rec.get("response_num_tokens") or 0
    return calls, prompt, completion, prompt * IN_PRICE + completion * OUT_PRICE


last = 0.0
while alive(a.pid):
    calls, p, c, cost = snapshot()
    if cost > a.limit:
        print(f"\n[cost_watch] STOPPING: estimated ${cost:.2f} > limit ${a.limit:.2f} ({calls} calls)", flush=True)
        # PID is started as its own process group by run_baseline.sh, so stop the whole group (uv + python).
        stop = (lambda s: os.killpg(a.pid, s)) if os.getpgid(a.pid) == a.pid else (lambda s: os.kill(a.pid, s))
        stop(signal.SIGTERM)
        for _ in range(20):
            if not alive(a.pid):
                break
            time.sleep(1)
        if alive(a.pid):
            stop(signal.SIGKILL)
        open(os.path.join(a.save_path, "STOPPED_BY_COST_WATCH.txt"), "w").write(f"${cost:.2f} > ${a.limit:.2f}\n")
        sys.exit(3)
    if time.time() - last > 60:
        print(f"[cost_watch] {calls} calls, {p} prompt + {c} completion tokens, est ${cost:.3f}", flush=True)
        last = time.time()
    time.sleep(a.interval)
calls, p, c, cost = snapshot()
print(f"[cost_watch] ended: {calls} calls, {p} prompt + {c} completion tokens, est ${cost:.3f}", flush=True)
