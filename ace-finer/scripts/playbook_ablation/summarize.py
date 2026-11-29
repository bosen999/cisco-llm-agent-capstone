#!/usr/bin/env python3
"""Combine the collected evaluations of one playbook-ablation experiment (Parts A and B) into analysis/.

Usage (from the shared repo's ace-finer directory; stdlib only, no API calls):
  python3 scripts/playbook_ablation/summarize.py EXP --part-a NAME --part-b NAME
  e.g. python3 scripts/playbook_ablation/summarize.py results/playbook_ablation/r1_bs4 --part-a Ginger --part-b Bosen

EXP is the experiment directory prepared by prepare_variants.py; its run_manifest.json and original.txt
are checked, and every evaluation must derive from that original.txt. --part-a / --part-b fill the
contributor column (Part A: Ginger's conditions; Part B: targeted, matched controls, dedup).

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
- Planned comparisons, in this order (the team plan's family; conditions that were legitimately skipped
  drop out):
    tag_shuffle, tag_strip, random_drop_10, random_drop_60 vs original;
    targeted_drop vs original                (unless skipped: U = 0);
    dedup vs original                        (only if dedup_review.json confirmed duplicates and
                                              dedup_s1 was generated from that review);
    targeted_drop vs its controls            (random_drop_60, or random_drop_matched_<U> when U < K).
- Multiplicity: Holm adjustment across all planned comparisons of the experiment (6 for r1/bs4),
  separately for the bootstrap and McNemar families. All results are exploratory; single-run
  conditions (tag_strip, targeted_drop, dedup) are preliminary.
- A skipped condition must be listed in skipped_conditions.json; anything else missing stops the script.
- dedup_s1 evaluated under an earlier review that a later revision replaced with "no confirmed
  duplicates" (r1/bs4) is not planned; it is reported as a deletion sensitivity result outside Holm.
- Noise reference (not in the multiplicity family): pairwise comparisons among the three original runs.
- Sensitivity (not in the multiplicity family): targeted drop vs each control seed separately; a
  superseded dedup_s1 vs Original.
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
import ablation_config  # noqa: E402

PART_A = ['original', 'tag_shuffle', 'tag_strip', 'random_drop_10', 'random_drop_60']
ORDER = PART_A[:-1] + ['random_drop_60', 'random_drop_matched', 'targeted_drop', 'dedup']
PART_B = {'targeted_drop', 'random_drop_matched', 'dedup'}
B, SEED, N = 10_000, 20261120, 441


def group_of(condition):
    base = condition.rsplit('_s', 1)[0]
    return 'random_drop_matched' if base.startswith('random_drop_matched_') else base


def load(root, source_sha256):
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
                                    ('playbook hash', t['output_sha256'] == sha256((d / 'playbook.txt').read_bytes())),
                                    ('derived from original.txt', t['source_sha256'] == source_sha256))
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


def design(root, runs, groups):
    """Planned comparisons, sensitivity runs and roles for the conditions this experiment actually has."""
    skip_path = root / 'skipped_conditions.json'
    skipped = json.loads(skip_path.read_text())['skipped'] if skip_path.exists() else []
    skipped_names = {x['condition'] for x in skipped}
    missing = [g for g in PART_A if g not in groups]
    role, control, dedup_planned = {}, None, False
    if 'targeted_drop' in groups:
        controls = runs['targeted_drop_s1']['transformation']['controls']
        control = group_of(controls[0])
        if sorted(groups.get(control, [])) != sorted(controls):
            missing.append(f'targeted_drop controls {controls}')
        if control != 'random_drop_60':
            role[control] = 'control for targeted_drop (deletion count matched to U)'
    elif 'targeted_drop_s1' not in skipped_names:
        missing.append('targeted_drop (no evaluation and no skip record)')
    if not (root / 'dedup_review.json').exists():
        missing.append('dedup_review.json (dedup screen not recorded)')
    else:
        review_bytes = (root / 'dedup_review.json').read_bytes()
        review = json.loads(review_bytes)
        if review['outcome'] == 'variant generated':
            if 'dedup' not in groups:
                missing.append('dedup_s1 (duplicates confirmed but not evaluated)')
            elif runs['dedup_s1']['transformation']['dedup_review_sha256'] != sha256(review_bytes):
                sys.exit('STOP: dedup_s1 was not generated from the current dedup_review.json')
            else:
                dedup_planned = True
        elif 'dedup' in groups:
            k = runs['dedup_s1']['transformation']['deleted_count']
            role['dedup'] = (f'sensitivity: {"single-rule" if k == 1 else f"{k}-rule"} deletion evaluated before the '
                             'dedup review revision; outside Holm family')
        elif not skipped_names & {'dedup_s1', 'dedup (planned condition)'}:
            missing.append('dedup skip record in skipped_conditions.json')
    unexpected = sorted(set(groups) - set(ORDER))
    if unexpected:
        sys.exit(f'STOP: unexpected condition groups {unexpected}')
    if control is None and 'random_drop_matched' in groups:
        sys.exit('STOP: random_drop_matched runs present without a targeted_drop evaluation')
    if missing:
        sys.exit(f'STOP: missing conditions {missing}')
    planned = [(g, 'original') for g in PART_A[1:]]
    if control:
        planned.append(('targeted_drop', 'original'))
    if dedup_planned:
        planned.append(('dedup', 'original'))
    if control:
        planned.append(('targeted_drop', control))
    sensitivity = [('targeted_drop_s1', c) for c in sorted(groups[control])] if control else []
    if 'dedup' in role:
        sensitivity.append(('dedup', 'original'))
    return planned, sensitivity, role, skipped


def main(root, part_a, part_b):
    exp = ablation_config.load(root)
    root = exp.root
    runs = load(root, exp.source_sha256)
    groups = {}
    for name in runs:
        groups.setdefault(runs[name]['group'], []).append(name)
    planned_pairs, sensitivity_pairs, role, skipped = design(root, runs, groups)
    orig_acc = st.mean(runs[n]['summary']['per_label_accuracy'] for n in groups['original'])
    orig_all = st.mean(runs[n]['summary']['all_labels_correct_rate'] for n in groups['original'])
    rows = []
    for g in [g for g in ORDER if g in groups]:
        for name in sorted(groups[g]):
            s, t = runs[name]['summary'], runs[name]['transformation']
            rows.append(dict(
                condition=name, group=g, contributor=part_b if g in PART_B else part_a,
                analysis_role=role.get(g, 'baseline' if g == 'original' else 'planned'),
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
    planned = [compare(runs, groups, a, b, rng) for a, b in planned_pairs]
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
    sensitivity = [compare(runs, groups if a in groups else {a: [a], b: [b]}, a, b, rng)
                   for a, b in sensitivity_pairs]
    out = root / 'analysis'
    out.mkdir(exist_ok=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    (out / 'summary.csv').write_text(buf.getvalue())
    result = dict(
        schema_version=SCHEMA_VERSION, experiment=exp.experiment, source_sha256=exp.source_sha256,
        split='test441', samples=N,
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
                     multiplicity=f'Holm across the {len(planned)} planned comparisons, separately per test family',
                     status='exploratory; single-run conditions are preliminary'),
        original_mean=dict(per_label=orig_acc, all4=orig_all), groups=group_stats,
        planned_comparisons=planned, noise_reference_original_pairs=noise,
        sensitivity_comparisons=sensitivity, skipped_conditions=skipped,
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
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('exp', help='experiment directory, e.g. results/playbook_ablation/r3_bs20')
    ap.add_argument('--part-a', required=True, help='contributor name for Part A conditions')
    ap.add_argument('--part-b', required=True, help='contributor name for Part B conditions')
    a = ap.parse_args()
    main(a.exp, a.part_a, a.part_b)
