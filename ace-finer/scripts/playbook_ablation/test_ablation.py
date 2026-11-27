"""Offline regression tests: multiline preservation and adversarial eval log collection."""
import json
from pathlib import Path
import tempfile
import unittest
from prepare_variants import parse_playbook, transform, prepare, sha256
from collect_eval import collect

FIXTURE = b'## ONE\r\n\r\n[abc-00001] helpful=0 harmful=0 :: first\r\ncontinuation\r\n\r\n[abc-00002] helpful=7 harmful=1 :: second\r\n## TWO\r\n[xyz-00003] helpful=2 harmful=0 :: third\r\n'

class AblationTest(unittest.TestCase):
    def test_roundtrip_and_transformations(self):
        self.assertEqual(transform(FIXTURE)[0],FIXTURE)
        self.assertIn('continuation',[b for b in parse_playbook(FIXTURE) if b.id][0].body)
        for kind in ('tag_strip','tag_shuffle','random_drop'):
            a,meta=transform(FIXTURE,kind,101,1)
            self.assertEqual(a,transform(FIXTURE,kind,101,1)[0])
            before={b.id:b for b in parse_playbook(FIXTURE) if b.id}
            for b in parse_playbook(a):
                if b.id:
                    self.assertEqual((b.body,b.section),(before[b.id].body,before[b.id].section))
        dropped,_=transform(FIXTURE,'drop_ids',deleted_ids=['abc-00001'])
        self.assertNotIn(b'continuation',dropped)
        self.assertIn(b'## ONE',dropped)

    def test_bad_original(self):
        with self.assertRaises(ValueError):
            parse_playbook(FIXTURE.replace(b'abc-00002',b'abc-00001'))
        with self.assertRaises(ValueError):
            transform(FIXTURE,'drop_ids',deleted_ids=['abc-99999'])

    def test_prepare_multiple_playbooks(self):
        # Includes a half-integer deletion count and a count rounding to zero.
        for count, expected in [(3, (0, 2)), (85, (9, 51)), (292, (29, 175)), (443, (44, 266))]:
            with self.subTest(count=count), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                source = ('## RULES\n' + ''.join(
                    f'[abc-{i:05d}] helpful={i % 3} harmful=0 :: rule {i}\ncontinuation\n'
                    for i in range(count))).encode()
                path = root/'source.txt'
                path.write_bytes(source)
                output = root/'variants'
                plan = prepare(path, output, experiment='test_bs4', expected_sha256=sha256(source))
                self.assertEqual(len(plan), 13)
                manifest = json.loads((output/'run_manifest.json').read_text())
                self.assertEqual(manifest['original_bullets'], count)
                self.assertEqual(manifest['random_drop_counts'], dict(zip(
                    ['random_drop_10', 'random_drop_60'], expected)))
                for item in plan:
                    self.assertEqual(item['run_name'], 'pbabl_test_bs4_' + item['condition'])
                    metadata = json.loads((output/item['condition']/'transformation.json').read_text())
                    self.assertEqual(metadata['source'], str(path))
                    self.assertEqual(metadata['source_sha256'], sha256(source))
                    for prefix, deleted in zip(['random_drop_10', 'random_drop_60'], expected):
                        if item['condition'].startswith(prefix):
                            self.assertEqual(metadata['deleted_count'], deleted)
                            self.assertEqual(item['bullets'], count - deleted)
                before = {p.relative_to(output): p.read_bytes() for p in output.rglob('*') if p.is_file()}
                prepare(path, output, experiment='test_bs4', expected_sha256=sha256(source))
                self.assertEqual(before, {p.relative_to(output): p.read_bytes()
                                         for p in output.rglob('*') if p.is_file()})
                # Existing write protection is unchanged.
                with self.assertRaises(ValueError):
                    prepare(path, output, experiment='different', expected_sha256=sha256(source))
                self.assertEqual(before, {p.relative_to(output): p.read_bytes()
                                         for p in output.rglob('*') if p.is_file()})

    def test_prepare_rejects_wrong_source(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            path = root/'source.txt'
            path.write_bytes(FIXTURE)
            with self.assertRaises(ValueError):
                prepare(path, root/'out', experiment='test', expected_sha256='0' * 64)
            self.assertFalse((root/'out').exists())

    def fixture(self,root,n=4):
        run=root/'run'; logs=run/'detailed_llm_logs';logs.mkdir(parents=True)
        (run/'run_config.json').write_text(json.dumps({'mode':'eval_only','generator_model':'gpt-5-mini','config':{'json_mode':True}}))
        (run/'final_results.json').write_text('{}')
        (run/'test_test_results.json').write_text(json.dumps({'test_results':{'total':n,'accuracy':1.0}}))
        data=root/'data.jsonl';data.write_text('\n'.join(json.dumps({'context':'question '+str(i),'target':'a,b,c,d'}) for i in range(n)))
        pb=root/'pb.txt';pb.write_bytes(FIXTURE)
        return run,logs,data,pb

    def log(self,logs,name,idx,response=None,**kw):
        rec={'role':'generator','call_id':f'test_eval_{idx}','model':'gpt-5-mini',
             'response':json.dumps({'final_answer':'a,b,c,d','bullet_ids':['abc-00001']}) if response is None else response,
             'prompt':'DO_NOT_EXPORT_PROMPT','prompt_num_tokens':100,'response_num_tokens':20,'total_time':2}
        rec.update(kw);(logs/name).write_text(json.dumps(rec))

    def test_order_and_sanitization(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);run,logs,data,pb=self.fixture(root)
            for i in reversed(range(4)):
                self.log(logs,f'{3-i}.json',i)
            s=collect(run,data,pb,root/'out',4,'smoke')
            self.assertTrue(s['complete'])
            rows=[json.loads(x) for x in (root/'out/predictions.jsonl').read_text().splitlines()]
            self.assertEqual([r['sample_index'] for r in rows],list(range(4)))
            self.assertEqual(rows[0]['call_files'],['3.json'])
            self.assertEqual(s['prompt_tokens'],400)
            for p in (root/'out').glob('*.json*'):
                self.assertNotIn('DO_NOT_EXPORT_PROMPT',p.read_text())

    def test_missing_duplicate_invalid_failure(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);run,logs,data,pb=self.fixture(root,6)
            self.log(logs,'first.json',0);self.log(logs,'duplicate.json',0)
            self.log(logs,'broken.json',1,response='{bad')
            self.log(logs,'failed.json',2,error='SECRET_EXCEPTION')
            self.log(logs,'bad_ids.json',3,response=json.dumps({'final_answer':'a,b,c,d','bullet_ids':None}))
            self.log(logs,'unknown.json',4,response=json.dumps({'final_answer':'a,b,c,d','bullet_ids':['no-99999']}))
            s=collect(run,data,pb,root/'out',6,'smoke')
            self.assertFalse(s['complete']);self.assertEqual(s['missing_indices'],[5])
            self.assertEqual(s['duplicate_indices'],[0]);self.assertEqual(s['prediction_rows'],6)
            self.assertEqual(s['unknown_bullet_ids'],['no-99999'])
            self.assertAlmostEqual(s['per_label_accuracy'],2/6)
            self.assertNotIn('SECRET_EXCEPTION',(root/'out/llm_usage.sanitized.json').read_text())
            rows=[json.loads(x) for x in (root/'out/predictions.jsonl').read_text().splitlines()]
            self.assertIsNone(rows[1]['bullet_ids']);self.assertIsNone(rows[5]['bullet_ids'])
            self.assertEqual(rows[3]['bullet_ids_status'],'invalid_bullet_ids')

    def test_completed_failures_remain_in_denominator(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);run,logs,data,pb=self.fixture(root,4)
            self.log(logs,'empty.json',0,response='')
            self.log(logs,'invalid.json',1,response='{}')
            self.log(logs,'ok2.json',2)
            self.log(logs,'ok3.json',3)
            (run/'test_test_results.json').write_text(json.dumps({'test_results':{'total':4,'accuracy':0.5}}))
            s=collect(run,data,pb,root/'out',4,'smoke')
            self.assertTrue(s['complete'])
            self.assertFalse(s['all_outputs_valid'])
            self.assertEqual(s['output_issue_indices'],[0,1])
            self.assertEqual(s['per_label_accuracy'],0.5)
            self.assertEqual(s['prediction_rows'],4)

    def test_reject_training_and_wrong_size(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);run,logs,data,pb=self.fixture(root)
            with self.assertRaises(ValueError):
                collect(run,data,pb,root/'out',441,'test441')
            (run/'run_config.json').write_text('{"mode":"offline"}')
            with self.assertRaises(ValueError):
                collect(run,data,pb,root/'out',4,'smoke')

if __name__ == '__main__':
    unittest.main()
