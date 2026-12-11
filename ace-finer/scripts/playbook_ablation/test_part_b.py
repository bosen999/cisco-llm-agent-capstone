#!/usr/bin/env python3
"""Offline tests for the Part B scripts on synthetic playbooks of any size (stdlib only, no API calls).

Covers every targeted branch (U >= K, 0 < U < K, U = 0), dedup with confirmed / no / unreviewed
duplicates, both skips in one experiment, the experiment-directory checks, launch_eval validation and
summarize's planned-comparison family for each case.
  python3 scripts/playbook_ablation/test_part_b.py
"""
import contextlib
import io
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare_variants import prepare, sha256, parse_playbook  # noqa: E402
import ablation_config  # noqa: E402
import prepare_targeted_dedup as ptd  # noqa: E402
import summarize  # noqa: E402

N = 441


def make_experiment(root, rules, experiment='test_bs4'):
    source = ('## RULES\n' + ''.join(f'[abc-{i:05d}] helpful={i % 3} harmful=0 :: rule {i}\ncontinuation\n'
                                     for i in range(rules))).encode()
    (root / 'src.txt').write_bytes(source)
    exp = root / experiment
    prepare(root / 'src.txt', exp, experiment=experiment, expected_sha256=sha256(source))
    return exp


def write_references(exp, referenced):
    """Synthetic complete calibration: rules in `referenced` were cited on val250."""
    source = (exp / 'original.txt').read_bytes()
    ids = [b.id for b in parse_playbook(source) if b.id]
    counts = {i: (3 if i in referenced else 0) for i in ids}
    never = [i for i in ids if counts[i] == 0]
    cal = exp / 'calibration'
    cal.mkdir(exist_ok=True)
    (cal / 'summary.json').write_text('{"split": "val250"}')
    (cal / 'reference_counts.json').write_text(json.dumps(dict(
        status='complete', still_broken_indices=[], valid_reference_samples=250, source_sha256=sha256(source),
        per_rule_sample_counts=counts, never_referenced_ids=never, U=len(never), data_sha256='x' * 64,
        targeted_drop_count=ablation_config.load(exp).drop60)))
    return ids


def fake_screen(candidates, exact=()):
    def screen(source):
        return ptd.bullets_of(source), [list(g) for g in exact], [dict(c) for c in candidates], dict(method='fake', model_revision='fake')
    return screen


def fake_eval(exp, rng):
    """Collected test441 results for every condition folder (as collect_eval.py would write them)."""
    targets = [f't{i}a,t{i}b,t{i}c,t{i}d' for i in range(N)]
    for d in sorted(p for p in exp.iterdir() if p.name != 'calibration' and (p / 'transformation.json').exists()
                    and (p / 'playbook.txt').exists()):
        preds = []
        for i in range(N):
            c = sum(rng.random() < 0.78 for _ in range(4))
            preds.append(dict(sample_index=i, correct_labels=c, all_correct=c == 4, sample_sha256=sha256(targets[i].encode()),
                              target=targets[i]))
        t = json.loads((d / 'transformation.json').read_text())
        (d / 'predictions.jsonl').write_text(''.join(json.dumps(p) + '\n' for p in preds))
        (d / 'summary.json').write_text(json.dumps(dict(
            split='test441', complete=True, observed_unique_indices=N, ace_metric_matches=True, missing_indices=[],
            duplicate_indices=[], per_label_accuracy=sum(p['correct_labels'] for p in preds) / (4 * N),
            all_labels_correct_rate=sum(p['all_correct'] for p in preds) / N, bullets=t['output_bullets'],
            output_issue_indices=[], calls=N, prompt_tokens=N * 1000, completion_tokens=N * 100,
            cost_usd_list_price=1.0, wall_seconds_logged_span=60)))


def run_summarize(exp):
    old = summarize.B
    summarize.B = 200          # speed only; the formal B is 10,000
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            summarize.main(exp, 'A-person', 'B-person')
    finally:
        summarize.B = old
    return json.loads((exp / 'analysis' / 'comparisons.json').read_text())


def pairs(result, key='planned_comparisons'):
    return [(c['condition'], c['baseline']) for c in result[key]]


BASE = [('tag_shuffle', 'original'), ('tag_strip', 'original'), ('random_drop_10', 'original'),
        ('random_drop_60', 'original')]


class PartBTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        self.real_screen = ptd.screen

    def tearDown(self):
        ptd.screen = self.real_screen
        self.td.cleanup()

    def quiet(self, fn, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*args)

    def test_config_from_manifest(self):
        exp = make_experiment(self.root, 85, 'r3_bs20')
        cfg = ablation_config.load(exp)
        self.assertEqual((cfg.experiment, cfg.original_rules, cfg.drop10, cfg.drop60), ('r3_bs20', 85, 9, 51))
        self.assertEqual(cfg.run_name('targeted_drop_s1'), 'pbabl_r3_bs20_targeted_drop_s1')
        self.assertEqual(cfg.label, 'r3/bs20')

    def test_config_rejects_tampering(self):
        exp = make_experiment(self.root, 30)
        (exp / 'original.txt').write_bytes((exp / 'original.txt').read_bytes() + b'\n')
        with self.assertRaises(SystemExit):
            ablation_config.load(exp)
        with self.assertRaises(SystemExit):
            ablation_config.load(self.root / 'missing')

    def test_config_reads_old_manifest_schema(self):
        exp = make_experiment(self.root, 30, 'old_bs4')
        m = json.loads((exp / 'run_manifest.json').read_text())
        for k in ('experiment', 'original_bullets', 'random_drop_counts', 'deletion_rounding'):
            m.pop(k)
        (exp / 'run_manifest.json').write_text(json.dumps(m))
        cfg = ablation_config.load(exp)
        self.assertEqual((cfg.experiment, cfg.drop10, cfg.drop60), ('old_bs4', 3, 18))

    def test_r1_directory(self):
        cfg = ablation_config.load(HERE.parents[1] / 'results/playbook_ablation/r1_bs4')
        self.assertEqual((cfg.experiment, cfg.original_rules, cfg.drop10, cfg.drop60), ('r1_bs4', 443, 44, 266))

    def test_targeted_sampled_branch(self):
        exp = make_experiment(self.root, 85)          # K = 51
        ids = write_references(exp, set())
        write_references(exp, set(ids[:20]))          # U = 65 >= 51
        out = self.quiet(ptd.targeted, None, None, exp)
        self.assertEqual((out['U'], out['deleted_count'], out['output_bullets']), (65, 51, 34))
        self.assertEqual(out['controls'], ['random_drop_60_s1', 'random_drop_60_s2', 'random_drop_60_s3'])
        t = json.loads((exp / 'targeted_drop_s1' / 'transformation.json').read_text())
        self.assertTrue(set(t['deleted_ids']) <= set(ids[20:]))
        self.assertEqual(t['seed'], 101)
        self.assertEqual(json.loads((exp / 'pruned_used_only.transformation.json').read_text())['output_bullets'], 20)
        self.assertFalse(list(exp.glob('random_drop_matched_*')))
        # Re-running is a no-op; a different source is refused.
        self.quiet(ptd.targeted, None, None, exp)
        with self.assertRaises(SystemExit):
            ptd.targeted(exp / 'tag_strip_s1' / 'playbook.txt', None, exp)

    def test_targeted_matched_branch(self):
        exp = make_experiment(self.root, 85)
        ids = write_references(exp, set())
        write_references(exp, set(ids[:60]))          # U = 25 < 51
        out = self.quiet(ptd.targeted, None, None, exp)
        self.assertEqual((out['U'], out['deleted_count']), (25, 25))
        self.assertEqual(out['controls'], [f'random_drop_matched_25_s{n}' for n in (1, 2, 3)])
        for n, seed in zip((1, 2, 3), (101, 102, 103)):
            t = json.loads((exp / f'random_drop_matched_25_s{n}' / 'transformation.json').read_text())
            self.assertEqual((t['deleted_count'], t['seed']), (25, seed))

    def test_targeted_zero_and_dedup_skip_share_skip_file(self):
        exp = make_experiment(self.root, 12)
        ids = write_references(exp, set())
        write_references(exp, set(ids))               # U = 0
        out = self.quiet(ptd.targeted, None, None, exp)
        self.assertEqual(out['U'], 0)
        self.assertFalse((exp / 'targeted_drop_s1').exists())
        ptd.screen = fake_screen([])
        self.quiet(ptd.dedup, None, None, exp, True)  # nothing to review: --write
        skipped = json.loads((exp / 'skipped_conditions.json').read_text())['skipped']
        self.assertEqual([s['condition'] for s in skipped], ['targeted_drop_s1', 'dedup_s1'])
        self.quiet(ptd.dedup, None, None, exp, True)  # idempotent
        self.assertEqual(len(json.loads((exp / 'skipped_conditions.json').read_text())['skipped']), 2)

    def test_targeted_blocked_or_wrong_references(self):
        exp = make_experiment(self.root, 20)
        write_references(exp, set())
        ref = json.loads((exp / 'calibration/reference_counts.json').read_text())
        for change in (dict(status='blocked'), dict(valid_reference_samples=249), dict(source_sha256='0' * 64),
                       dict(targeted_drop_count=1)):
            (exp / 'calibration/reference_counts.json').write_text(json.dumps({**ref, **change}))
            with self.assertRaises(ValueError):
                ptd.targeted(None, None, exp)

    def test_dedup_requires_review_when_candidates_exist(self):
        exp = make_experiment(self.root, 12)
        cand = [dict(pair='abc-00001|abc-00005', ids=['abc-00001', 'abc-00005'], cosine=0.95)]
        ptd.screen = fake_screen(cand)
        with self.assertRaises(ValueError):
            ptd.dedup(None, None, exp, True)
        decisions = self.root / 'd.json'
        decisions.write_text(json.dumps(dict(manual_review=dict(decisions=[]))))
        with self.assertRaises(ValueError):           # must cover every candidate
            ptd.dedup(None, decisions, exp)
        decisions.write_text(json.dumps(dict(manual_review=dict(decisions=[
            dict(pair='abc-00001|abc-00005', decision='confirm', reason='same rule')]))))
        rec = self.quiet(ptd.dedup, None, decisions, exp)
        self.assertEqual(rec['deleted_ids'], ['abc-00005'])
        t = json.loads((exp / 'dedup_s1' / 'transformation.json').read_text())
        self.assertEqual((t['output_bullets'], t['dedup_review_sha256']),
                         (11, sha256((exp / 'dedup_review.json').read_bytes())))

    def test_summarize_sampled_branch_dedup_skipped(self):
        exp = make_experiment(self.root, 85)
        ids = write_references(exp, set())
        write_references(exp, set(ids[:20]))
        self.quiet(ptd.targeted, None, None, exp)
        ptd.screen = fake_screen([])
        self.quiet(ptd.dedup, None, None, exp, True)
        fake_eval(exp, random.Random(1))
        r = run_summarize(exp)
        self.assertEqual(pairs(r), BASE + [('targeted_drop', 'original'), ('targeted_drop', 'random_drop_60')])
        self.assertEqual(pairs(r, 'sensitivity_comparisons'), [('targeted_drop_s1', f'random_drop_60_s{n}') for n in (1, 2, 3)])
        self.assertEqual(r['experiment'], 'test_bs4')
        self.assertIn('Holm across the 6 planned', r['methods']['multiplicity'])

    def test_summarize_matched_branch_dedup_planned(self):
        exp = make_experiment(self.root, 85)
        ids = write_references(exp, set())
        write_references(exp, set(ids[:60]))
        self.quiet(ptd.targeted, None, None, exp)
        ptd.screen = fake_screen([dict(pair='abc-00001|abc-00005', ids=['abc-00001', 'abc-00005'], cosine=0.95)])
        decisions = self.root / 'd.json'
        decisions.write_text(json.dumps(dict(manual_review=dict(decisions=[
            dict(pair='abc-00001|abc-00005', decision='confirm', reason='same rule')]))))
        self.quiet(ptd.dedup, None, decisions, exp)
        fake_eval(exp, random.Random(2))
        r = run_summarize(exp)
        self.assertEqual(pairs(r), BASE + [('targeted_drop', 'original'), ('dedup', 'original'),
                                           ('targeted_drop', 'random_drop_matched')])
        self.assertIn('Holm across the 7 planned', r['methods']['multiplicity'])
        rows = (exp / 'analysis' / 'summary.csv').read_text().splitlines()
        matched = [x for x in rows if x.startswith('random_drop_matched_25_s')]
        self.assertEqual(len(matched), 3)
        self.assertIn('B-person', matched[0])
        self.assertIn('control for targeted_drop', matched[0])

    def test_summarize_both_skipped(self):
        exp = make_experiment(self.root, 12)
        ids = write_references(exp, set())
        write_references(exp, set(ids))
        self.quiet(ptd.targeted, None, None, exp)
        ptd.screen = fake_screen([])
        self.quiet(ptd.dedup, None, None, exp, True)
        fake_eval(exp, random.Random(3))
        r = run_summarize(exp)
        self.assertEqual(pairs(r), BASE)
        self.assertEqual(r['sensitivity_comparisons'], [])
        self.assertEqual(len(r['skipped_conditions']), 2)

    def test_summarize_stops_on_unrecorded_gap(self):
        exp = make_experiment(self.root, 30)
        fake_eval(exp, random.Random(4))              # no targeted evaluation, no skip records, no dedup review
        with self.assertRaises(SystemExit) as e:
            run_summarize(exp)
        self.assertIn('targeted_drop', str(e.exception))

    def test_summarize_rejects_foreign_condition(self):
        exp = make_experiment(self.root, 30)
        (self.root / 'o').mkdir()
        other = make_experiment(self.root / 'o', 31, 'other_bs4')
        fake_eval(exp, random.Random(5))
        fake_eval(other, random.Random(5))
        import shutil
        shutil.rmtree(exp / 'tag_strip_s1')
        shutil.copytree(other / 'tag_strip_s1', exp / 'tag_strip_s1')
        with self.assertRaises(SystemExit) as e:
            run_summarize(exp)
        self.assertIn('derived from original.txt', str(e.exception))

    def test_launch_eval_check(self):
        exp = make_experiment(self.root, 40, 'r0_bs4')
        ace = self.root / 'ace'
        (ace / 'eval/finance/data').mkdir(parents=True)
        for f in ('finer_test_subset_006_seed42.jsonl', 'finer_train_500_seed42.jsonl', 'finer_val_250_seed42.jsonl',
                  'sample_config.json'):
            (ace / 'eval/finance/data' / f).write_text('{}')
        env = dict(os.environ, ACE_DIR=str(ace))
        cmd = [sys.executable, str(HERE / 'launch_eval.py'), '--exp', str(exp), '--approved-budget', '5', '--check']
        ok = subprocess.run(cmd + ['random_drop_60_s2'], env=env, capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertIn('pbabl_r0_bs4_random_drop_60_s2', ok.stdout)
        self.assertFalse((exp / 'random_drop_60_s2' / 'launch_provenance.json').exists())
        missing = subprocess.run(cmd + ['targeted_drop_s1'], env=env, capture_output=True, text=True)
        self.assertNotEqual(missing.returncode, 0)
        no_budget = subprocess.run(cmd[:-3] + ['--check', 'original_s1'], env=env, capture_output=True, text=True)
        self.assertNotEqual(no_budget.returncode, 0)


if __name__ == '__main__':
    unittest.main()
