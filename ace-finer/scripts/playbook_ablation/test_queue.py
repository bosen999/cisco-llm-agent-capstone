"""Queue regression checks using fake launches and temporary files; no API calls."""
import contextlib
import io
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from prepare_variants import prepare, sha256
import run_a_queue as queue


class QueueTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.exp = self.root/'experiment'
        self.ace = self.root/'ace'
        self.shared = self.root/'shared'
        source = self.root/'source.txt'
        source.write_text('## RULES\n' + ''.join(
            f'[abc-{i:05d}] helpful=0 harmful=0 :: rule {i}\n' for i in range(20)))
        self.plan = prepare(source, self.exp, experiment='r0_bs4', expected_sha256=sha256(source.read_bytes()))
        data = self.ace/'eval/finance/data'
        data.mkdir(parents=True)
        for f in ('finer_train_500_seed42.jsonl', 'finer_val_250_seed42.jsonl',
                  'finer_test_subset_006_seed42.jsonl', 'sample_config.json'):
            (data/f).write_text('{}')
        (self.ace/'results/finer').mkdir(parents=True)
        (self.shared/'patches').mkdir(parents=True)
        (self.shared/'patches/01-gpt5-temperature.patch').write_bytes(b'')
        (self.shared/'scripts/playbook_ablation').mkdir(parents=True)
        for f in ('run_train.sh', 'run_finer.sh', 'cost_watch_finer.py'):
            (self.shared/'scripts'/f).write_text('# fixture')
        self.args = SimpleNamespace(ace_dir=str(self.ace), shared_dir=str(self.shared), exp=str(self.exp),
                                    approved_budget_usd=500, limit=30, reserve_usd=3, check=False, smoke=False)
        self.launched = []
        self.collected = []
        self.cost = 0.1
        self.complete = True

    def fake_run(self, args, **kw):
        if args[:2] == ['bash', 'scripts/run_train.sh']:
            name = args[2]
            self.launched.append(name)
            base = self.ace/'results/finer'/name
            logs = base/'timestamp/detailed_llm_logs'
            logs.mkdir(parents=True)
            (logs/'usage.json').write_text(json.dumps({'prompt_num_tokens': 100, 'response_num_tokens': 20}))
            (base.parent/(name+'.log')).write_text('=== FINISHED fixture, exit code 0\n')
            return SimpleNamespace(stdout='started in background (pid 999999)', returncode=0)
        if args == ['bash', 'scripts/use_split.sh']:
            return SimpleNamespace(returncode=0)
        raise AssertionError(f'Unexpected external command: {args}')

    def fake_collect(self, base, data, pb, out, *args, **kwargs):
        self.collected.append(Path(base).name)
        return dict(complete=self.complete, cost_usd_list_price=self.cost,
                    per_label_accuracy=0.75, all_labels_correct_rate=0.5)

    def run_queue(self):
        with contextlib.redirect_stdout(io.StringIO()), \
             patch.object(queue.subprocess, 'check_output', side_effect=lambda *a, **kw: '' if kw.get('text') else b''), \
             patch.object(queue.subprocess, 'run', side_effect=self.fake_run), \
             patch.object(queue.subprocess, 'Popen', side_effect=AssertionError('Unexpected paid smoke')), \
             patch.object(queue, 'collect', side_effect=self.fake_collect):
            queue.main(self.args)

    def test_sequential_and_resume_without_relaunch(self):
        self.run_queue()
        self.assertEqual(self.launched, [p['run_name'] for p in self.plan])
        self.assertEqual(self.collected, self.launched)
        self.assertFalse((self.exp/'api_smoke').exists())
        self.assertFalse((self.exp/'cost_estimate.json').exists())
        provenance = (self.exp/'original_s1/launch_provenance.json').read_bytes()
        self.launched.clear(); self.collected.clear()
        self.run_queue()
        self.assertEqual(self.launched, [])
        self.assertEqual(len(self.collected), 13)
        self.assertEqual(provenance, (self.exp/'original_s1/launch_provenance.json').read_bytes())

    def test_check_has_no_side_effects(self):
        self.args.check = True
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.run_queue()
        self.assertFalse(self.launched or self.collected)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_budget_stops_before_new_launch(self):
        self.args.approved_budget_usd = 32
        with self.assertRaisesRegex(RuntimeError, 'remaining budget'):
            self.run_queue()
        self.assertFalse(self.launched)

    def test_existing_partial_run_is_not_relaunched(self):
        (self.ace/'results/finer'/self.plan[0]['run_name']).mkdir()
        with self.assertRaisesRegex(RuntimeError, 'unfinished or failed'):
            self.run_queue()
        self.assertFalse(self.launched or self.collected)

    def test_collector_failure_stops_following_runs(self):
        self.complete = False
        with self.assertRaisesRegex(RuntimeError, 'incomplete'):
            self.run_queue()
        self.assertEqual(len(self.launched), 1)

    def test_orphaned_provenance_is_not_overwritten(self):
        p = self.exp/'original_s1/launch_provenance.json'
        p.write_text('{"previous": true}')
        with self.assertRaisesRegex(ValueError, 'overwrite'):
            self.run_queue()
        self.assertFalse(self.launched)
        self.assertEqual(p.read_text(), '{"previous": true}')

    def test_collected_outputs_without_raw_run_not_relaunched(self):
        (self.exp/'original_s1/predictions.jsonl').write_text('{}')
        with self.assertRaisesRegex(RuntimeError, 'without raw run'):
            self.run_queue()
        self.assertFalse(self.launched)

    def test_previous_usage_counts_toward_budget(self):
        name = self.plan[0]['run_name']
        logs = self.ace/'results/finer'/name/'timestamp/detailed_llm_logs'
        logs.mkdir(parents=True)
        (logs/'usage.json').write_text(json.dumps({'prompt_num_tokens': 40_000_000, 'response_num_tokens': 0}))
        (self.ace/'results/finer'/f'{name}.log').write_text('=== FINISHED fixture, exit code 0')
        self.args.approved_budget_usd = 40
        with self.assertRaisesRegex(RuntimeError, 'remaining budget'):
            self.run_queue()
        self.assertEqual(self.collected, [name])
        self.assertFalse(self.launched)

    def test_optional_smoke_uses_experiment_name(self):
        self.args.smoke = True
        def fake_smoke(args, **kwargs):
            self.assertIn('--exp', args)
            self.assertEqual(Path(args[args.index('--exp') + 1]), self.exp.resolve())
            base = self.ace/'results/finer/pbabl_r0_bs4_api_smoke'
            base.mkdir()
            (base/'smoke_data.jsonl').write_text('{}')
            return SimpleNamespace(pid=999999, returncode=0, poll=lambda: 0)
        with contextlib.redirect_stdout(io.StringIO()), \
             patch.object(queue.subprocess, 'check_output', side_effect=lambda *a, **kw: '' if kw.get('text') else b''), \
             patch.object(queue.subprocess, 'run', side_effect=self.fake_run), \
             patch.object(queue.subprocess, 'Popen', side_effect=fake_smoke) as popen, \
             patch.object(queue, 'collect', side_effect=self.fake_collect):
            queue.main(self.args)
            self.assertEqual(popen.call_count, 1)
            queue.main(self.args)
            self.assertEqual(popen.call_count, 1)
        self.assertEqual(self.collected[0], 'pbabl_r0_bs4_api_smoke')
        self.assertEqual(len(self.launched), 13)

    def test_selected_batch_excludes_previous_costs_and_preserves_status(self):
        names = ['targeted_drop_s1'] + [f'random_drop_matched_150_s{i}' for i in (1,2,3)]
        for name in names:
            d=self.exp/name; d.mkdir()
            pb=(self.exp/'original.txt').read_bytes()
            (d/'playbook.txt').write_bytes(pb)
            (d/'transformation.json').write_text(json.dumps(dict(
                condition=name,source_sha256=sha256(pb),output_sha256=sha256(pb))))
        # Old Part A costs must not consume this batch's separately approved budget.
        logs=self.ace/'results/finer'/self.plan[0]['run_name']/'timestamp/detailed_llm_logs'
        logs.mkdir(parents=True)
        (logs/'old.json').write_text(json.dumps(dict(prompt_num_tokens=400_000_000,response_num_tokens=0)))
        (self.exp/'queue_status.json').write_text('original status')
        (self.exp/'budget_approval.json').write_text('original budget')
        self.args.conditions=names;self.args.batch='targeted_controls'
        self.args.approved_budget_usd=30;self.args.limit=10
        self.run_queue()
        self.assertEqual(self.launched,['pbabl_r0_bs4_'+n for n in names])
        state=json.loads((self.exp/'queue_targeted_controls_status.json').read_text())
        self.assertEqual(state['status'],'complete')
        self.assertLess(state['total_cost_usd'],1)
        self.assertEqual((self.exp/'queue_status.json').read_text(),'original status')
        self.assertEqual((self.exp/'budget_approval.json').read_text(),'original budget')
        self.launched.clear()
        self.run_queue()
        self.assertEqual(self.launched,[])
        self.args.conditions=list(reversed(names))
        with self.assertRaisesRegex(ValueError,'different condition list'):
            self.run_queue()

    def test_selected_batch_rejects_duplicates_or_missing_name(self):
        self.args.conditions=['original_s1']
        with self.assertRaisesRegex(ValueError,'used together'):
            self.run_queue()
        self.args.batch='controls'
        self.args.conditions=['original_s1','original_s1']
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            self.run_queue()
        self.assertFalse(self.launched)

    def test_tampered_playbook_rejected(self):
        (self.exp/'tag_strip_s1/playbook.txt').write_text('changed')
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            self.run_queue()
        self.assertFalse(self.launched)


if __name__ == '__main__':
    unittest.main()
