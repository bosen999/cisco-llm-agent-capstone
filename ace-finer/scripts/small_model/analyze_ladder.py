#!/usr/bin/env python3
"""Small-model ladder on the r1/bs4 playbook (Qwen3.5-9B, thinking off): per-step results and paired comparisons.

Usage (from the shared repo's ace-finer directory, stdlib only, no API calls):
  python3 scripts/small_model/analyze_ladder.py

Reads results/small_model/<run>/test_test_results.json and writes results/small_model/ladder_summary.json.
- Official accuracy: ACE's own number from each run.
- Paired comparisons align the 441 test samples by index. Repeated runs of a step are first averaged per sample,
  so repeats never count as extra samples. Per-sample scores: share of the 4 labels matched in order (as in
  analyze_small_model.py; a few tenths to ~2 pp below ACE's number, same method for all runs) and all-4-correct.
- Paired bootstrap: 10,000 resamples of the 441 indices, seed 20261126, 95% percentile interval,
  two-sided p = 2 x min(share <= 0, share >= 0). Exploratory, no multiplicity adjustment.
"""
import json, random
from pathlib import Path

BASE = Path(__file__).resolve().parents[2] / 'results/small_model'
P = 'qwen35_9b_nothink_'
STEPS = [
    ('1 empty', 0, [P + 'empty', P + 'empty_rep2']),
    ('2 full r1/bs4', 443, [P + 'r1bs4', P + 'r1bs4_rep2']),
    ('3 pruned (used-only, Part 2)', 131, [P + 'r1bs4_pruned', P + 'r1bs4_pruned_rep2']),
    ('4 compressed (GPT-5 mini, 20 rules)', 20, [P + 'r1bs4_compressed']),
]
COMPARE = [(1, 0), (2, 0), (3, 0), (2, 1), (3, 1), (3, 2)]
N = 441

def load(run):
    d = json.load(open(BASE / run / 'test_test_results.json'))
    err = {e['index']: e for e in d['error_log']['errors']}
    lab, all4 = [], []
    for i in range(N):
        e = err.get(i)
        if e is None:
            v = 1.0
        else:
            p, g = e['prediction'].split(','), e['ground_truth'].split(',')
            v = sum(a.strip() == b.strip() for a, b in zip(p, g)) / len(g)
        lab.append(v)
        all4.append(float(v == 1.0))
    t = d['test_results']
    return dict(run=run, accuracy=t['accuracy'], correct=t['correct'], no_answer=t['no_answer'], lab=lab, all4=all4)

def boot(diff, seed=20261126, reps=10000):
    rnd = random.Random(seed)
    bs = sorted(sum(diff[rnd.randrange(N)] for _ in range(N)) / N for _ in range(reps))
    p = 2 * min(sum(x <= 0 for x in bs), sum(x >= 0 for x in bs)) / reps
    return dict(delta_pp=round(sum(diff) / N * 100, 2), ci95_pp=[round(bs[int(.025 * reps) - 1] * 100, 2),
                round(bs[int(.975 * reps) - 1] * 100, 2)], p=round(max(p, 1 / reps), 4))

steps = []
for name, rules, runs in STEPS:
    R = [load(r) for r in runs]
    steps.append(dict(step=name, rules=rules, runs=[{k: r[k] for k in ('run', 'accuracy', 'correct', 'no_answer')} for r in R],
                      mean_accuracy=round(sum(r['accuracy'] for r in R) / len(R), 4),
                      lab=[sum(r['lab'][i] for r in R) / len(R) for i in range(N)],
                      all4=[sum(r['all4'][i] for r in R) / len(R) for i in range(N)]))
comps = []
for a, b in COMPARE:
    A, B = steps[a], steps[b]
    comps.append(dict(comparison=f"{A['step']} vs {B['step']}",
                      per_label=boot([x - y for x, y in zip(A['lab'], B['lab'])]),
                      all4_correct=boot([x - y for x, y in zip(A['all4'], B['all4'])])))
noise = []
for s in steps:
    if len(s['runs']) == 2:
        r1, r2 = (load(r['run']) for r in s['runs'])
        noise.append(dict(step=s['step'], rep1_minus_rep2_per_label=boot([x - y for x, y in zip(r1['lab'], r2['lab'])])))

print('| Step | Rules | Runs | ACE accuracy | Mean | All 4 correct (mean of runs) | no_answer |\n|---|---|---|---|---|---|---|')
for s in steps:
    print(f"| {s['step']} | {s['rules']} | {len(s['runs'])} | {', '.join('%.4f' % r['accuracy'] for r in s['runs'])} | "
          f"{s['mean_accuracy']:.4f} | {sum(s['all4']) / N * 100:.1f}% | {', '.join(str(r['no_answer']) for r in s['runs'])} |")
print('\n| Comparison | Per-label Δ [95% CI], p | All-4-correct Δ [95% CI], p |\n|---|---|---|')
for c in comps:
    f = lambda d: f"{d['delta_pp']:+.2f} pp [{d['ci95_pp'][0]:+.2f}, {d['ci95_pp'][1]:+.2f}], p = {d['p']:.3f}"
    print(f"| {c['comparison']} | {f(c['per_label'])} | {f(c['all4_correct'])} |")
print('\nRun-to-run noise (same setting twice):')
for n in noise:
    d = n['rep1_minus_rep2_per_label']
    print(f"  {n['step']}: {d['delta_pp']:+.2f} pp [{d['ci95_pp'][0]:+.2f}, {d['ci95_pp'][1]:+.2f}]")
out = dict(steps=[{k: v for k, v in s.items() if k not in ('lab', 'all4')} | {'all4_correct_mean_pct': round(sum(s['all4']) / N * 100, 1)}
                  for s in steps], comparisons=comps, run_to_run_noise=noise)
(BASE / 'ladder_summary.json').write_text(json.dumps(out, indent=1) + '\n')
print(f'\nwrote {BASE / "ladder_summary.json"}')
