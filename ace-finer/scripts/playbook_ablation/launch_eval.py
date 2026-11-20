#!/usr/bin/env python3
"""Record launch provenance, then start one formal test441 eval-only run with run_train.sh (README section 5).

Usage (from the shared repo's ace-finer directory):
  ACE_DIR=/path/to/ACE python3 scripts/playbook_ablation/launch_eval.py targeted_drop_s1 [--check]

Runs: SPLIT=sub500 LIMIT=30 bash scripts/run_train.sh pbabl_r1_bs4_<condition> --mode eval_only
      --initial_playbook_path <condition>/playbook.txt
The condition folder must already hold playbook.txt and a matching transformation.json.
launch_provenance.json (same fields as the other r1/bs4 evaluations) is written before launch.
run_train.sh starts in the background; run one evaluation at a time, then collect with collect_eval.py.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare_variants import sha256, json_bytes, write_once  # noqa: E402

FINER = HERE.parents[1]
RESULTS = FINER / 'results/playbook_ablation/r1_bs4'
DATA = ('finer_test_subset_006_seed42.jsonl', 'finer_train_500_seed42.jsonl', 'finer_val_250_seed42.jsonl',
        'sample_config.json')
SCRIPTS = ('scripts/cost_watch_finer.py', 'scripts/run_finer.sh', 'scripts/run_train.sh',
           'scripts/playbook_ablation/collect_eval.py', 'scripts/playbook_ablation/prepare_variants.py',
           'scripts/playbook_ablation/prepare_targeted_dedup.py', 'scripts/playbook_ablation/launch_eval.py',
           'scripts/playbook_ablation/test_ablation.py')

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('condition')
ap.add_argument('--check', action='store_true', help='validate and print the command; launch nothing')
ap.add_argument('--limit', type=float, default=30)
ap.add_argument('--approved-budget', type=float, default=26.0, help='total approved for Bosen\'s r1/bs4 runs (USD)')
a = ap.parse_args()
ace = Path(os.environ.get('ACE_DIR') or sys.exit('set ACE_DIR')).expanduser().resolve()
cond = RESULTS / a.condition
pb = cond / 'playbook.txt'
name = f'pbabl_r1_bs4_{a.condition}'
if not pb.exists() or not (cond / 'transformation.json').exists():
    sys.exit(f'STOP: {cond} needs playbook.txt and transformation.json')
if json.loads((cond / 'transformation.json').read_text())['output_sha256'] != sha256(pb.read_bytes()):
    sys.exit('STOP: playbook.txt does not match transformation.json')
if (cond / 'predictions.jsonl').exists():
    sys.exit(f'STOP: {a.condition} already has collected results')
if (ace / f'results/finer/{name}').exists():
    sys.exit(f'STOP: results/finer/{name} already exists; collect it instead of relaunching')
git = lambda *c: subprocess.run(['git', '-C', str(ace), *c], capture_output=True, text=True).stdout.strip()
command = ['bash', 'scripts/run_train.sh', name, '--mode', 'eval_only', '--initial_playbook_path', str(pb)]
prov = dict(ACE_DIR=str(ace), LIMIT=a.limit, SPLIT='sub500', ace_head=git('rev-parse', 'HEAD'),
            ace_tree=git('rev-parse', 'HEAD^{tree}'), api_provider='openai', approved_total_budget_usd=a.approved_budget,
            command=command, condition=a.condition, run_name=name, cwd=str(FINER),
            data_sha256={f: sha256((ace / 'eval/finance/data' / f).read_bytes()) for f in DATA},
            playbook_sha256=sha256(pb.read_bytes()), json_mode=True, max_tokens=16384, mode='eval_only',
            model='gpt-5-mini', test_workers=20, launched_at_utc=datetime.now(timezone.utc).isoformat(),
            scripts_sha256={s: sha256((FINER / s).read_bytes()) for s in SCRIPTS})
print(' '.join(f'{k}={v}' for k, v in (('SPLIT', 'sub500'), ('LIMIT', f'{a.limit:g}'))), ' '.join(command))
if a.check:
    print('check only: nothing launched')
    sys.exit(0)
write_once(cond / 'launch_provenance.json', json_bytes(prov))
env = dict(os.environ, ACE_DIR=str(ace), SPLIT='sub500', LIMIT=f'{a.limit:g}')
sys.exit(subprocess.run(command, cwd=FINER, env=env).returncode)
