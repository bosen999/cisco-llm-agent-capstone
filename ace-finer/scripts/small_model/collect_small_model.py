#!/usr/bin/env python3
"""Copy one finished Qwen eval-only run into results/small_model/NAME, in the same format as Zimo's runs.

Usage (from the shared repo's ace-finer directory, stdlib only):
  ACE_DIR=/path/to/ace-finer-work python3 scripts/small_model/collect_small_model.py NAME --playbook PATH

Copies final_results.json, run_config.json, test_test_results.json and run_info.txt, and writes summary.json
(accuracy, no_answer, calls that hit the 16384 output limit, tokens, cost at Together list price, runtime).
detailed_llm_logs (full prompts and responses) stay local.
"""
import argparse, glob, hashlib, json, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

PRICE_IN, PRICE_OUT = 0.17, 0.25  # Together list price for Qwen/Qwen3.5-9B, USD per 1M tokens

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('name')
ap.add_argument('--playbook', help='playbook passed as --initial_playbook_path (repo-relative); omit for empty')
ap.add_argument('--note', default='')
a = ap.parse_args()

ace = Path(os.environ.get('ACE_DIR') or sys.exit('set ACE_DIR')).expanduser()
log = ace / f'results/finer/{a.name}.log'
if not re.search(r'=== FINISHED .*exit code 0', log.read_text(errors='replace')):
    sys.exit(f'STOP: {log} has no "=== FINISHED ... exit code 0"; the run is not finished or failed')
runs = glob.glob(str(ace / f'results/finer/{a.name}/ace_run_*'))
if len(runs) != 1:
    sys.exit(f'STOP: expected one ace_run_* folder, found {len(runs)}')
run = Path(runs[0])
dest = Path('results/small_model') / a.name
if dest.exists():
    sys.exit(f'STOP: {dest} already exists')

cfg = json.load(open(run / 'run_config.json'))
res = json.load(open(run / 'final_results.json'))['test_results']
logs = [json.load(open(f)) for f in glob.glob(str(run / 'detailed_llm_logs/*.json'))]
if len(logs) != res['total']:
    print(f'WARNING: {len(logs)} call logs for {res["total"]} samples (retries or missing logs)')
pt = sum(l.get('prompt_num_tokens', 0) for l in logs)
ct = sum(l.get('response_num_tokens', 0) for l in logs)
times = sorted(datetime.fromisoformat(l['datetime']) for l in logs if l.get('datetime'))
info = (ace / f'results/finer/{a.name}.info.txt').read_text()
commit = re.search(r'^ace: (\w+)', info, re.M).group(1)
extra = re.search(r'^extra args: (.*)$', info, re.M).group(1)
REQUIRED = '--mode eval_only --api_provider together --generator_model Qwen/Qwen3.5-9B --json_mode --max_tokens 16384 --test_workers 20'
if not extra.startswith(REQUIRED):
    sys.exit(f'STOP: launch args differ from the shared small-model settings:\n  got:      {extra}\n  expected: {REQUIRED} [--initial_playbook_path ...]')
if (a.playbook is None) != ('--initial_playbook_path' not in extra):
    sys.exit('STOP: --playbook given here does not match whether the run used --initial_playbook_path')
if a.playbook and not extra.rstrip().endswith(a.playbook):
    sys.exit(f'STOP: the run used a different playbook than --playbook {a.playbook}')
llm = os.popen(f'git -C "{ace}" show {commit}:llm.py').read()
thinking = 'off (patch 03)' if 'enable_thinking' in llm and cfg['config']['api_provider'] == 'together' else 'on (Qwen default)'
pb = None
if a.playbook:
    data = Path(a.playbook).read_bytes()
    pb = dict(path=a.playbook, sha256=hashlib.sha256(data).hexdigest(),
              rules=len(re.findall(rb'^\[[a-z]+-\d{5}\]', data, re.M)))

summary = dict(
    run=a.name, mode=cfg['mode'], api_provider=cfg['config']['api_provider'],
    generator_model=cfg['generator_model'], thinking=thinking,
    args=extra, initial_playbook=pb,
    test=res, calls_hit_16384_output_limit=sum(l.get('response_num_tokens', 0) >= 16000 for l in logs),
    accuracy_answered_only=round(res['accuracy'] * res['total'] / (res['total'] - res['no_answer']), 3),
    llm_calls=len(logs), prompt_tokens=pt, completion_tokens=ct,
    est_cost_usd_together_price=round(pt / 1e6 * PRICE_IN + ct / 1e6 * PRICE_OUT, 2),
    runtime_minutes=round((times[-1] - times[0]).total_seconds() / 60, 1) if times else None,
    note='Cost at Together list price ($0.17 in / $0.25 out per 1M). The cost_watch line in the log uses '
         'GPT-5 mini prices and overstates it.' + (' ' + a.note if a.note else ''))

dest.mkdir(parents=True)
for f in ('final_results.json', 'run_config.json', 'test_test_results.json'):
    shutil.copy(run / f, dest / f)
(dest / 'run_info.txt').write_text(info)
(dest / 'summary.json').write_text(json.dumps(summary, indent=1) + '\n')
print(json.dumps(summary, indent=1))
