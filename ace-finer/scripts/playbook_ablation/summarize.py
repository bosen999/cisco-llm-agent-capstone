#!/usr/bin/env python3
"""Combine collected r1/bs4 playbook-ablation evaluations (both contributors) into analysis/.

Usage (from the shared repo's ace-finer directory; stdlib only, no API calls):
  python3 scripts/playbook_ablation/summarize.py results/playbook_ablation/r1_bs4

Reads every <condition>/summary.json + predictions.jsonl with split test441 (calibration is excluded),
validates them, and writes:
  analysis/summary.csv        one row per evaluation (keyed by condition)
  analysis/comparisons.json   group statistics, paired comparisons, uncertainty, multiplicity

Methods (fixed before this script was run on the results):
- Primary metric: per-label accuracy = correct labels / (4 x 441); secondary: all-four-correct rate.
- Groups: a condition's runs (original s1-s3: repeated evaluations; random conditions s1-s3: three
  transformation seeds). For paired analysis each group is reduced to one value per sample_index:
  the mean over its runs of that sample's label accuracy (correct_labels / 4). Repeated runs are thus
  never treated as extra test samples; the 441 samples are the resampling unit.
- Paired bootstrap: resample the 441 sample indices with replacement (B = 10,000, seed 20261120);
  statistic = mean per-sample difference (condition - baseline) in per-label accuracy; 95% percentile
  interval; two-sided p = 2 x min(share of bootstrap means <= 0, share >= 0), capped at 1.
- McNemar (exact, two-sided binomial on discordant samples) only for a binary all-four-correct
  outcome. A 3-run group's outcome per sample is the majority (>= 2 of 3 runs all-four-correct). This
  majority rate differs from the mean all-four-correct rate over runs reported in the tables; both are
  written to comparisons.json. A McNemar result is about the majority outcome, not the mean rate or
  per-label accuracy.
- Multiplicity: Holm adjustment across the 6 planned comparisons, separately for the bootstrap and
  McNemar families. All results are exploratory; single-run conditions (tag_strip, targeted_drop)
  are preliminary.
- dedup_s1 is not a planned comparison: after the review revision no duplicates are confirmed (see
  dedup_review.json). It was evaluated under the earlier review (1 rule deleted) and is reported as a
  single-rule deletion sensitivity result outside the Holm family.
- Noise reference (not in the multiplicity family): pairwise comparisons among the three original runs.
- Sensitivity (not in the multiplicity family): targeted drop vs each random_drop_60 seed separately;
  dedup_s1 (single-rule deletion) vs Original.
"""
import csv
import io
import json
import math
from pathlib import Path
import random
import statistics as st
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare_variants import sha256, json_bytes, SCHEMA_VERSION  # noqa: E402

ORDER = ['original', 'tag_shuffle', 'tag_strip', 'random_drop_10', 'random_drop_60', 'targeted_drop', 'dedup']
BOSEN = {'targeted_drop', 'dedup'}
PLANNED = [('tag_shuffle', 'original'), ('tag_strip', 'original'), ('random_drop_10', 'original'),
           ('random_drop_60', 'original'), ('targeted_drop', 'original'),
           ('targeted_drop', 'random_drop_60')]
ROLE = {'dedup': 'sensitivity: single-rule deletion evaluated before the dedup review revision; outside Holm family'}
B, SEED, N = 10_000, 20261120, 441


def group_of(condition):
    base = condition.rsplit('_s', 1)[0]
    return 'random_drop_matched' if base.startswith('random_drop_matched_') else base


def load(root):
    runs = {}
    for d in sorted(p for p in root.iterdir() if (p / 'summary.json').exists()):
        s = json.loads((d / 'summary.json').read_text())
        if s.get('split') != 'test441':
            continue
        preds = [json.loads(line) for line in (d / 'predictions.jsonl').read_text().splitlines()]
        t = json.loads((d / 'transformation.json').read_text())
        problems = [k for k, ok in (('complete', s['complete']), ('441 indices', s['observed_unique_indices'] == N),
                                    ('rows', len(preds) == N), ('metric match', s['ace_metric_matches']),
                                    ('no missing', not s['missing_indices']), ('no duplicates', not s['duplicate_indices']),
                                    ('index order', [p['sample_index'] for p in preds] == list(range(N))),
                                    ('playbook hash', t['output_sha256'] == sha256((d / 'playbook.txt').read_bytes())))
                    if not ok]
        if problems:
            sys.exit(f'STOP: {d.name} fails checks: {problems}')
        recomputed = sum(p['correct_labels'] for p in preds) / (4 * N)
        if abs(recomputed - s['per_label_accuracy']) > 1e-12:
            sys.exit(f'STOP: {d.name} per-label accuracy does not match predictions')
        runs[d.name] = dict(summary=s, preds=preds, transformation=t, group=group_of(d.name),
                            summary_sha256=sha256((d / 'summary.json').read_bytes()),
                            predictions_sha256=sha256((d / 'predictions.jsonl').read_bytes()))
    # Same samples, same order, same targets in every evaluation.
    ref = next(iter(runs.values()))['preds']
    for name, r in runs.items():
        if any(a['sample_sha256'] != b['sample_sha256'] or a['target'] != b['target'] for a, b in zip(ref, r['preds'])):
            sys.exit(f'STOP: {name} is not aligned with the other evaluations by sample_index')
    return runs


def per_sample(runs, names):
    """Group value per sample: mean label accuracy over runs; majority all-four-correct."""
    acc = [st.mean(runs[n]['preds'][i]['correct_labels'] / 4 for n in names) for i in range(N)]
    allc = [sum(runs[n]['preds'][i]['all_correct'] for n in names) * 2 > len(names) for i in range(N)]
    return acc, allc


def bootstrap(diff, rng):
    means = []
    for _ in range(B):
        means.append(sum(diff[rng.randrange(N)] for _ in range(N)) / N)
    means.sort()
    lo, hi = means[int(0.025 * B)], means[int(0.975 * B) - 1]
    p = min(1.0, 2 * min(sum(m <= 0 for m in means), sum(m >= 0 for m in means)) / B)
    return lo, hi, p


def mcnemar(a, b):
    only_a = sum(x and not y for x, y in zip(a, b))
    only_b = sum(y and not x for x, y in zip(a, b))
    n = only_a + only_b
    k = min(only_a, only_b)
    p = 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)
    return only_a, only_b, p


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


def compare(runs, groups, a, b, rng):
    acc_a, all_a = per_sample(runs, groups[a])
    acc_b, all_b = per_sample(runs, groups[b])
    diff = [x - y for x, y in zip(acc_a, acc_b)]
    lo, hi, p = bootstrap(diff, rng)
    only_a, only_b, pm = mcnemar(all_a, all_b)
    return dict(condition=a, baseline=b, condition_runs=groups[a], baseline_runs=groups[b],
                single_run_condition=len(groups[a]) == 1,
                per_label_accuracy_condition=st.mean(acc_a), per_label_accuracy_baseline=st.mean(acc_b),
                delta_per_label=st.mean(diff), bootstrap_ci95=[lo, hi], bootstrap_p=p,
                samples_better=sum(d > 0 for d in diff), samples_worse=sum(d < 0 for d in diff),
                all4_rate_condition_mean_of_runs=st.mean(runs[n]['summary']['all_labels_correct_rate'] for n in groups[a]),
                all4_rate_baseline_mean_of_runs=st.mean(runs[n]['summary']['all_labels_correct_rate'] for n in groups[b]),
                all4_rate_condition_majority=sum(all_a) / N, all4_rate_baseline_majority=sum(all_b) / N,
                mcnemar=dict(outcome='sample all-four-correct; 3-run groups by majority (>= 2 of 3 runs)',
                             only_condition_all4=only_a, only_baseline_all4=only_b, p_exact=pm))


def main(root):
    root = Path(root)
    runs = load(root)
    groups = {}
    for name in runs:
        groups.setdefault(runs[name]['group'], []).append(name)
    missing = [g for g in ORDER if g not in groups]
    if missing:
        sys.exit(f'STOP: missing conditions {missing}')
    orig_acc = st.mean(runs[n]['summary']['per_label_accuracy'] for n in groups['original'])
    orig_all = st.mean(runs[n]['summary']['all_labels_correct_rate'] for n in groups['original'])
    rows = []
    for g in ORDER + sorted(set(groups) - set(ORDER)):
        for name in sorted(groups[g]):
            s, t = runs[name]['summary'], runs[name]['transformation']
            rows.append(dict(
                condition=name, group=g, contributor='Bosen' if g in BOSEN else 'Ginger',
                analysis_role=ROLE.get(g, 'baseline' if g == 'original' else 'planned'),
                transformation=t.get('transformation'), seed=t.get('seed'), rules=s['bullets'],
                deleted_rules=t['deleted_count'], actual_deletion_fraction=round(t['actual_deletion_fraction'], 6),
                changed_count_rules=t.get('changed_count_bullets', 0),
                per_label_accuracy=round(s['per_label_accuracy'], 6),
                delta_per_label_vs_original_mean=round(s['per_label_accuracy'] - orig_acc, 6),
                all_labels_correct_rate=round(s['all_labels_correct_rate'], 6),
                delta_all4_vs_original_mean=round(s['all_labels_correct_rate'] - orig_all, 6),
                output_issue_samples=len(s['output_issue_indices']), calls=s['calls'],
                prompt_tokens=s['prompt_tokens'], completion_tokens=s['completion_tokens'],
                mean_prompt_tokens_per_call=round(s['prompt_tokens'] / s['calls']),
                est_cost_usd_list_price=round(s['cost_usd_list_price'], 4),
                wall_minutes_logged_span=round(s['wall_seconds_logged_span'] / 60, 2),
                playbook_sha256=t['output_sha256']))
    group_stats = {}
    for g in groups:
        acc = [runs[n]['summary']['per_label_accuracy'] for n in groups[g]]
        a4 = [runs[n]['summary']['all_labels_correct_rate'] for n in groups[g]]
        cost = [runs[n]['summary']['cost_usd_list_price'] for n in groups[g]]
        group_stats[g] = dict(runs=sorted(groups[g]), n=len(acc), rules=runs[groups[g][0]]['summary']['bullets'],
                              per_label_mean=st.mean(acc), per_label_sd=st.stdev(acc) if len(acc) > 1 else None,
                              per_label_min=min(acc), per_label_max=max(acc),
                              all4_mean=st.mean(a4), all4_sd=st.stdev(a4) if len(a4) > 1 else None,
                              delta_per_label_mean_vs_original=st.mean(acc) - orig_acc,
                              est_cost_usd_mean=st.mean(cost),
                              variation_source=('repeated evaluation of one playbook' if g in ('original',) else
                                                'three transformation seeds' if len(acc) > 1 else 'single run'))
    rng = random.Random(SEED)
    planned = [compare(runs, groups, a, b, rng) for a, b in PLANNED]
    for c, pb, pm in zip(planned, holm([c['bootstrap_p'] for c in planned]),
                         holm([c['mcnemar']['p_exact'] for c in planned])):
        c['bootstrap_p_holm'], c['mcnemar']['p_holm'] = pb, pm
    noise = []
    o = sorted(groups['original'])
    for i in range(len(o)):
        for j in range(i + 1, len(o)):
            sub = {o[i]: [o[i]], o[j]: [o[j]]}
            noise.append(compare(runs, sub, o[j], o[i], rng))
    # Sensitivity (not in the multiplicity family): targeted vs each of its control runs separately.
    sensitivity = [compare(runs, {'targeted_drop_s1': ['targeted_drop_s1'], c: [c]}, 'targeted_drop_s1', c, rng)
                   for c in sorted(groups['random_drop_60'])]
    sensitivity.append(compare(runs, groups, 'dedup', 'original', rng))
    out = root / 'analysis'
    out.mkdir(exist_ok=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    (out / 'summary.csv').write_text(buf.getvalue())
    result = dict(
        schema_version=SCHEMA_VERSION, split='test441', samples=N,
        inputs={n: dict(summary_sha256=r['summary_sha256'], predictions_sha256=r['predictions_sha256'])
                for n, r in sorted(runs.items())},
        methods=dict(primary_metric='per-label accuracy = correct labels / (4 x 441)',
                     secondary_metric='all-four-correct rate',
                     group_reduction='per sample_index: mean over runs of correct_labels/4; all-four-correct by majority '
                                     '(>= 2 of 3) for 3-run groups',
                     bootstrap=dict(resampling_unit='sample_index', replicates=B, seed=SEED, interval='95% percentile',
                                    p_value='2 x min(P(mean <= 0), P(mean >= 0)), capped at 1'),
                     mcnemar='exact two-sided binomial test on discordant samples, all-four-correct outcome only',
                     all4_rates='tables report the mean all-four-correct rate over runs; McNemar uses the per-sample '
                                'majority outcome (>= 2 of 3 runs); both rates are given per comparison',
                     multiplicity='Holm across the 6 planned comparisons, separately per test family',
                     status='exploratory; single-run conditions are preliminary'),
        original_mean=dict(per_label=orig_acc, all4=orig_all), groups=group_stats,
        planned_comparisons=planned, noise_reference_original_pairs=noise,
        sensitivity_comparisons=sensitivity,
        script_sha256=sha256(Path(__file__).read_bytes()))
    (out / 'comparisons.json').write_bytes(json_bytes(result))
    for c in planned:
        print(f"{c['condition']:>15} vs {c['baseline']:<15} delta {c['delta_per_label']*100:+.2f} pp "
              f"CI [{c['bootstrap_ci95'][0]*100:+.2f}, {c['bootstrap_ci95'][1]*100:+.2f}] p={c['bootstrap_p']:.4f} "
              f"holm={c['bootstrap_p_holm']:.4f} | McNemar {c['mcnemar']['only_condition_all4']}/"
              f"{c['mcnemar']['only_baseline_all4']} p={c['mcnemar']['p_exact']:.4f} holm={c['mcnemar']['p_holm']:.4f}")
    for c in noise + sensitivity:
        print(f"reference {c['condition']} vs {c['baseline']}: delta {c['delta_per_label']*100:+.2f} pp "
              f"CI [{c['bootstrap_ci95'][0]*100:+.2f}, {c['bootstrap_ci95'][1]*100:+.2f}] p={c['bootstrap_p']:.4f}")


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
