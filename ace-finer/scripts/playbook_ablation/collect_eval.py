#!/usr/bin/env python3
"""Collect ACE eval-only logs by explicit sample index; never export raw logs."""
import argparse
from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
from prepare_variants import parse_playbook, sha256, json_bytes, write_once, SCHEMA_VERSION

PRICE = {'input_per_million': 0.25, 'output_per_million': 2.0}
CALL_ID = re.compile(r'test_eval_(\d+)\Z')
CONFIG_KEYS = ('task_name','mode','api_provider','json_mode','test_workers','initial_playbook_path',
               'batch_size','max_num_rounds','playbook_token_budget','use_bulletpoint_analyzer')

def load_json(path):
    return json.loads(Path(path).read_text())

def resolve_run(path):
    p = Path(path)
    if (p/'detailed_llm_logs').is_dir():
        return p
    candidates = list(p.glob('*/detailed_llm_logs'))
    if len(candidates) != 1:
        raise ValueError(f'Expected exactly one ACE run in {p}; found {len(candidates)}')
    return candidates[0].parent

def score(answer, target):
    # FiNER labels are taxonomy strings, no eval() of untrusted model output.
    labels = [x.strip().lower() for x in target.split(',')]
    predictions = [x.strip().lower() for x in answer.split(',')] if answer is not None else []
    predictions = (predictions + ['']*len(labels))[:len(labels)]
    correctness = [p == t for p,t in zip(predictions,labels)]
    return correctness

def parsed_response(rec):
    if rec.get('error') or rec.get('test_marked_incorrect_due_to_empty_response'):
        return None, None, 'failed', 'unavailable'
    raw = rec.get('response')
    if not isinstance(raw,str) or not raw.strip():
        return None,None,'empty_response','unavailable'
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        return None,None,'json_error','unavailable'
    if not isinstance(obj,dict):
        return None,None,'json_not_object','unavailable'
    answer = obj.get('final_answer')
    ids = obj.get('bullet_ids')
    answer_status = 'ok' if isinstance(answer,str) and bool(answer.strip()) else 'invalid_final_answer'
    id_status = 'ok' if isinstance(ids,list) and all(isinstance(x,str) for x in ids) else 'invalid_bullet_ids'
    return answer if answer_status == 'ok' else None, ids if id_status == 'ok' else None, answer_status, id_status

def collect(run_path, data_path, playbook_path, output, expected=441, split='test441', console_log=None, ace_dir=None):
    run = resolve_run(run_path)
    config_path = run/'run_config.json'
    cfg = load_json(config_path)
    if cfg.get('mode') != 'eval_only':
        raise ValueError('Only eval_only accepted; training logs reuse test indices across phases')
    inner = cfg.get('config',{})
    if inner.get('json_mode') is not True:
        raise ValueError('json_mode must be enabled')
    raw_data = Path(data_path).read_bytes()
    samples = [json.loads(line) for line in raw_data.splitlines() if line.strip()]
    if len(samples) != expected:
        raise ValueError(f'Expected {expected} rows, got {len(samples)}')
    if split == 'test441' and (expected != 441 or sha256(raw_data) != 'f6a13de6f55edf2c0cd850dea0d65f1834fa0c49ffcd97de48b2a709bf0bab85'):
        raise ValueError('Formal test441 data mismatch')
    if split == 'val250' and (expected != 250 or sha256(raw_data) != 'be8225cee6b8275e4dc8e48d0a69cd03d04dc1769a0663a5d8a0b577d438624b'):
        raise ValueError('val250 data mismatch')
    if any(len(s['target'].split(',')) != 4 for s in samples):
        raise ValueError('Expected four FiNER labels per sample')
    pb = Path(playbook_path).read_bytes()
    valid_ids = {b.id for b in parse_playbook(pb) if b.id}
    calls, usage, bad_files, foreign = defaultdict(list), [], [], []
    start_times,end_times = [],[]
    prompt_mismatches = []
    prompt_template = None
    if ace_dir:
        # Read a constant without importing ACE or triggering API/client initialization.
        import ast
        tree = ast.parse((Path(ace_dir)/'ace/prompts/generator.py').read_text())
        for node in tree.body:
            if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id == 'GENERATOR_PROMPT' for t in node.targets):
                prompt_template = ast.literal_eval(node.value)
        if not isinstance(prompt_template,str):
            raise ValueError('Cannot read ACE Generator prompt template')
    for path in sorted((run/'detailed_llm_logs').glob('*.json')):
        try:
            rec = load_json(path)
            if not isinstance(rec,dict):
                raise ValueError('not a record')
        except (ValueError,OSError):
            bad_files.append(path.name)
            continue
        match = CALL_ID.fullmatch(str(rec.get('call_id','')))
        idx = int(match[1]) if match else None
        if rec.get('role') != 'generator' or idx is None or not 0 <= idx < expected:
            foreign.append(path.name)
        else:
            calls[idx].append((path,rec))
            if prompt_template:
                context = samples[idx].get('context','')
                if 'Input: ' in context and 'Instruction: ' in context:
                    question = context.split('Input: ')[0].strip().split('Instruction: ')[1].strip()
                    context = context.split('Input: ')[1].split('Answer: ')[0].strip()
                else:
                    question,context = context,''
                prompt = prompt_template.format(pb.decode('utf-8'),'(empty)',question,context)
                if rec.get('prompt') != prompt:
                    prompt_mismatches.append(path.name)
        p,c = rec.get('prompt_num_tokens'), rec.get('response_num_tokens')
        known = all(isinstance(v,int) and not isinstance(v,bool) and v >= 0 for v in (p,c))
        sec = rec.get('total_time')
        item = dict(file=path.name, sha256=sha256(path.read_bytes()), sample_index=idx,
                    role=rec.get('role'), model=rec.get('model'),
                    prompt_tokens=p if known else None, completion_tokens=c if known else None,
                    usage_known=known, seconds=sec if isinstance(sec,(float,int)) else None,
                    cost_usd_list_price=(p*0.25+c*2)/1e6 if known else None,
                    failed=bool(rec.get('error') or rec.get('test_marked_incorrect_due_to_empty_response')))
        usage.append(item)
        try:
            end = datetime.fromisoformat(rec['datetime']).timestamp()
            end_times.append(end)
            start_times.append(end-float(sec or 0))
        except (KeyError,TypeError,ValueError):
            pass
    # Only extract fixed indices/error types from console; never copy exception text.
    failed_indices = set()
    completion_marker = False
    if console_log:
        text = Path(console_log).read_text(errors='replace')
        failed_indices = {int(x) for x in re.findall(r'Error evaluating sample (\d+):',text)}
        completion_marker = bool(re.search(r'=== FINISHED .*exit code 0',text))
    final_path = run/'test_test_results.json'
    reported = load_json(final_path).get('test_results',{}) if final_path.exists() else {}
    finished = (run/'final_results.json').exists() and final_path.exists()
    predictions = []
    for idx,sample in enumerate(samples):
        attempts = calls.get(idx,[])
        answer,ids,status,id_status = None,None,'missing','unavailable'
        if len(attempts) == 1:
            answer,ids,status,id_status = parsed_response(attempts[0][1])
        elif len(attempts) > 1:
            status = 'duplicate_calls'  # Do not silently select a winning attempt.
        if idx in failed_indices:
            status = 'evaluation_failed'
            answer,ids,id_status = None,None,'unavailable'
        correct = score(answer,sample['target'])
        unknown = sorted(set(ids or []) - valid_ids) if ids is not None else None
        predictions.append(dict(schema_version=SCHEMA_VERSION, sample_index=idx,
            sample_sha256=sha256(json_bytes(sample)), final_answer=answer,
            target=sample['target'], label_correct=correct, correct_labels=sum(correct),
            label_count=4, predicted_label_count=len(answer.split(',')) if answer is not None else None,
            all_correct=all(correct), parse_status=status,
            bullet_ids=ids, bullet_ids_status=id_status, unknown_bullet_ids=unknown,
            call_count=len(attempts), call_files=[p.name for p,_ in attempts],
            prompt_tokens=sum(r.get('prompt_num_tokens') or 0 for _,r in attempts) if attempts and all(isinstance(r.get('prompt_num_tokens'),int) for _,r in attempts) else None,
            completion_tokens=sum(r.get('response_num_tokens') or 0 for _,r in attempts) if attempts and all(isinstance(r.get('response_num_tokens'),int) for _,r in attempts) else None))
    counts = {status:sum(p['parse_status']==status for p in predictions) for status in sorted({p['parse_status'] for p in predictions})}
    duplicate = [p['sample_index'] for p in predictions if p['call_count'] > 1]
    missing = [p['sample_index'] for p in predictions if p['call_count'] == 0]
    ready = (finished and not duplicate and not missing and not bad_files and not foreign and not prompt_mismatches
             and reported.get('total') == expected and (not console_log or completion_marker)
             and not failed_indices)
    accuracy = sum(p['correct_labels'] for p in predictions)/(4*expected)
    reported_accuracy = reported.get('accuracy')
    metric_match = isinstance(reported_accuracy,(float,int)) and abs(reported_accuracy-accuracy)<1e-10
    ready = ready and metric_match and all(u['usage_known'] for u in usage)
    summary = dict(schema_version=SCHEMA_VERSION, split=split, expected_samples=expected,
        prediction_rows=len(predictions), observed_unique_indices=len(calls), complete=bool(ready),
        collection_policy_version='1.1',
        all_outputs_valid=(counts.get('ok',0) == expected and all(p['bullet_ids_status'] == 'ok' for p in predictions)),
        output_issue_indices=[p['sample_index'] for p in predictions if p['parse_status'] != 'ok' or p['bullet_ids_status'] != 'ok'],
        ace_finished=finished, parse_status_counts=counts, missing_indices=missing, duplicate_indices=duplicate,
        evaluation_failed_indices=sorted(failed_indices), unreadable_logs=bad_files, unexpected_logs=foreign,
        prompt_mismatch_logs=prompt_mismatches, prompt_verification='exact' if prompt_template else 'not_requested',
        bullet_ids_invalid_samples=sum(p['bullet_ids_status']!='ok' for p in predictions),
        unknown_bullet_ids=sorted({x for p in predictions for x in (p['unknown_bullet_ids'] or [])}),
        per_label_accuracy=accuracy, all_labels_correct_rate=sum(p['all_correct'] for p in predictions)/expected,
        metric_policy='Fixed denominator; missing/failed/invalid/ambiguous answers score zero; duplicates require review.',
        ace_reported_accuracy=reported_accuracy, ace_reported_total=reported.get('total'), ace_metric_matches=metric_match,
        bullets=len(valid_ids), calls=len(usage), prompt_tokens=sum(u['prompt_tokens'] or 0 for u in usage),
        completion_tokens=sum(u['completion_tokens'] or 0 for u in usage),
        unknown_usage_calls=sum(not u['usage_known'] for u in usage),
        cost_usd_list_price=sum(u['cost_usd_list_price'] or 0 for u in usage),
        cost_note='Logged token estimate, uncached list price; unlogged retries/unknown usage not included; not invoice cost.',
        wall_seconds_logged_span=max(end_times)-min(start_times) if end_times else None,
        summed_call_seconds=sum(u['seconds'] or 0 for u in usage))
    safe_cfg = {k:cfg[k] for k in ('task_name','mode','generator_model','reflector_model','curator_model') if k in cfg}
    safe_cfg['config'] = {k:inner[k] for k in CONFIG_KEYS if k in inner}
    safe_cfg.update(schema_version=SCHEMA_VERSION, split=split, expected_samples=expected,
                    max_tokens=inner.get('max_tokens'), max_tokens_note='ACE omits this from run_config; see launch provenance when null')
    provenance = dict(schema_version=SCHEMA_VERSION, local_run_path=str(run.resolve()),
        data_sha256=sha256(raw_data), playbook_sha256=sha256(pb), source_run_config_sha256=sha256(config_path.read_bytes()),
        collector_sha256=sha256(Path(__file__).read_bytes()), parser_sha256=sha256(Path(__file__).with_name('prepare_variants.py').read_bytes()),
        pricing=PRICE, pricing_source='https://developers.openai.com/api/docs/models/gpt-5-mini',
        indexing='0-based nonempty JSONL row; call_id test_eval_<index>', raw_logs_exported=False)
    if ace_dir:
        provenance['ace_head_at_collection'] = subprocess.check_output(['git','-C',str(ace_dir),'rev-parse','HEAD'],text=True).strip()
    out = Path(output)
    if (out/'transformation.json').exists():
        transformation = load_json(out/'transformation.json')
        if transformation['output_sha256'] != sha256(pb):
            raise ValueError('Playbook differs from recorded transformation')
        provenance['original_playbook_sha256'] = transformation['source_sha256']
        summary['actual_deletion_fraction'] = transformation['actual_deletion_fraction']
    write_once(out/'playbook.txt',pb)
    # Collection is replaceable after an incomplete run, but never across source runs.
    if (out/'provenance.json').exists() and load_json(out/'provenance.json').get('local_run_path') != provenance['local_run_path']:
        raise ValueError('Output already belongs to a different run')
    outputs = {'predictions.jsonl':b''.join(json_bytes(p).replace(b'\n',b'')+b'\n' for p in predictions),
               'summary.json':json_bytes(summary), 'run_config.json':json_bytes(safe_cfg),
               'provenance.json':json_bytes(provenance),
               'llm_usage.sanitized.json':json_bytes(dict(schema_version=SCHEMA_VERSION,pricing=PRICE,calls=usage))}
    for name,data in outputs.items():
        temp=out/(name+'.tmp');temp.write_bytes(data);temp.replace(out/name)
    return summary

if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('run');ap.add_argument('output')
    ap.add_argument('--data',required=True);ap.add_argument('--playbook',required=True)
    ap.add_argument('--expected',type=int,default=441)
    ap.add_argument('--split',choices=['test441','val250','smoke'],default='test441')
    ap.add_argument('--console-log');ap.add_argument('--ace-dir')
    a=ap.parse_args()
    result=collect(a.run,a.data,a.playbook,a.output,a.expected,a.split,a.console_log,a.ace_dir)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result['complete'] else 2)
