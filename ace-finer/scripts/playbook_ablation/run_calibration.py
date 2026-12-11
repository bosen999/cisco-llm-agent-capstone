#!/usr/bin/env python3
"""val250 reference calibration for one playbook-ablation experiment (Generator only).

Runs ACE's own eval-only path (eval.finance.run.main, unchanged shared settings) with the frozen
original playbook, but with val250 as the evaluated samples. Nothing in ACE or sample_config.json is
modified: the val250 file is loaded with ACE's load_data + DataProcessor and handed to main() in
place of test data, inside this process only. No Reflector or Curator runs; labels are used only
for scoring after generation. Output layout (test_eval_<index> call IDs, test_test_results.json) is
ACE's own, so the shared collect_eval.py collects it with --split val250.

Policy for broken reference lists (decided before any calibration data was seen):
  broken = missing/failed call, empty response, invalid JSON or bullet_ids not a list of strings
  (a valid [] means "cited nothing"). Broken samples get ONE rerun with the identical prompt and
  settings in a separate supplement run; the first attempt stays on record. If any sample is still
  broken, targeted selection is BLOCKED. IDs absent from the playbook are reported and ignored.
  Val accuracy is always the first attempt's.

The experiment directory (EXP below, e.g. results/playbook_ablation/r3_bs20) must first be prepared
with prepare_variants.py; its run_manifest.json and original.txt define the experiment name, the frozen
original hash and the random_drop_60 count (the targeted deletion count). Run name:
pbabl_<experiment>_calibration; outputs go to EXP/calibration/.

Steps (from the shared repo's ace-finer directory; ACE_DIR = your ACE checkout):
  ACE_DIR=... python3 scripts/playbook_ablation/run_calibration.py check --exp EXP        # pre-flight, no API calls
  ACE_DIR=... LIMIT=30 python3 scripts/playbook_ablation/run_calibration.py run --exp EXP # paid, starts in background
  ACE_DIR=... python3 scripts/playbook_ablation/run_calibration.py status --exp EXP
  ACE_DIR=... python3 scripts/playbook_ablation/run_calibration.py collect --exp EXP      # after "=== FINISHED"
  ACE_DIR=... python3 scripts/playbook_ablation/run_calibration.py references --exp EXP   # writes reference_counts.json
  only if references reports broken samples:
  ACE_DIR=... LIMIT=30 python3 scripts/playbook_ablation/run_calibration.py supplement --exp EXP   # paid
  ACE_DIR=... python3 scripts/playbook_ablation/run_calibration.py references --exp EXP
"""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare_variants import parse_playbook, transform, sha256, json_bytes, write_once, SCHEMA_VERSION  # noqa: E402
import ablation_config  # noqa: E402

FINER = HERE.parents[1]
VAL_REL = 'eval/finance/data/finer_val_250_seed42.jsonl'
VAL_SHA = 'be8225cee6b8275e4dc8e48d0a69cd03d04dc1769a0663a5d8a0b577d438624b'
DATA_SHA = {'finer_test_subset_006_seed42.jsonl': 'f6a13de6f55edf2c0cd850dea0d65f1834fa0c49ffcd97de48b2a709bf0bab85',
            'finer_train_500_seed42.jsonl': 'd7fcd940eb623acd4eda833080b2917279132e5a699890dfdf9e76cd24a609ae',
            'finer_val_250_seed42.jsonl': VAL_SHA}
# run_finer.sh as used for Ginger's 13 evaluations (her launch_provenance.json); its shared arguments
# are reproduced below, with --mode eval_only exactly as run_train.sh ... --mode eval_only passes it.
RUN_FINER_SHA = 'cbedf68a7625115c20750409054e7c6f277e5fbcf84d61deb8b944396d9ce0c1'
SHARED_ARGS = ['--task_name', 'finer', '--mode', 'offline', '--api_provider', 'openai',
               '--generator_model', 'gpt-5-mini', '--reflector_model', 'gpt-5-mini', '--curator_model', 'gpt-5-mini',
               '--json_mode', '--max_tokens', '16384',
               '--max_num_rounds', '3', '--batch_size', '1', '--eval_steps', '100', '--save_steps', '50',
               '--test_workers', '20']
POLICY = ('broken = missing/failed call, empty response, invalid JSON, or bullet_ids not a list of strings; '
          'a valid [] is "cited nothing". Broken samples get one rerun with the identical prompt and settings in a '
          'separate supplement run; the first attempt stays on record. If any sample is still broken, targeted '
          'selection is blocked. IDs not in the playbook are reported and excluded. Val accuracy is from the first '
          'attempt. Policy fixed before any calibration data was seen.')


def die(msg):
    sys.exit(f'STOP: {msg}')


def git(ace, *args):
    return subprocess.run(['git', '-C', str(ace), *args], capture_output=True, text=True)


def ace_args(name, playbook):
    return SHARED_ARGS + ['--save_path', f'results/finer/{name}', '--mode', 'eval_only',
                          '--initial_playbook_path', str(playbook)]


def paths(a):
    cal = a.exp.root / 'calibration'
    return cal, cal / 'playbook.txt'


def preflight(a, name, need_new=True):
    ace = Path(a.ace_dir)
    problems = []
    if git(ace, 'merge-base', '--is-ancestor', '82709de050e1db6e6ef2f07bcb0393560b94992a', 'HEAD').returncode:
        problems.append('ACE checkout is not based on 82709de')
    if git(ace, 'diff', '--quiet', 'HEAD', '--', '*.py').returncode:
        problems.append('uncommitted .py changes in ACE checkout')
    if 'api_params.pop("temperature")' not in (ace / 'llm.py').read_text():
        problems.append('patch 01 missing')
    if 'capstone fix: IDs come as' in (ace / 'ace/core/generator.py').read_text():
        problems.append('patch 02 applied; the team uses patch 01 only')
    env = ace / '.env'
    if not (env.exists() and re.search(r'^OPENAI_API_KEY=.+', env.read_text(), re.M)):
        problems.append('no OPENAI_API_KEY in ACE .env')
    data = ace / 'eval/finance/data'
    for fname, want in DATA_SHA.items():
        if not (data / fname).exists() or sha256((data / fname).read_bytes()) != want:
            problems.append(f'{fname} missing or hash mismatch')
    val = (data / 'finer_val_250_seed42.jsonl').read_bytes() if (data / 'finer_val_250_seed42.jsonl').exists() else b''
    if sum(1 for line in val.splitlines() if line.strip()) != 250:
        problems.append('val250 does not have 250 rows')
    if sha256((FINER / 'scripts/run_finer.sh').read_bytes()) != RUN_FINER_SHA:
        problems.append('scripts/run_finer.sh differs from the version used for the other evaluations')
    if need_new and (ace / f'results/finer/{name}').exists():
        problems.append(f'results/finer/{name} already exists (never overwrite)')
    if subprocess.run(['which', 'uv'], capture_output=True).returncode:
        problems.append('uv not found')
    if problems:
        die('pre-flight failed:\n  - ' + '\n  - '.join(problems))
    tree = git(ace, 'rev-parse', 'HEAD^{tree}').stdout.strip()
    print(f'pre-flight OK: {name}; ACE {git(ace, "rev-parse", "--short", "HEAD").stdout.strip()} (tree {tree[:8]}), '
          f'val250 sha {VAL_SHA[:8]}..., experiment {a.exp.experiment}: original {a.exp.source_sha256[:8]}... '
          f'({a.exp.original_rules} rules, targeted/random_drop_60 count {a.exp.drop60}), '
          f'run_finer.sh {RUN_FINER_SHA[:8]}...')


def write_identity(a):
    cal, pb = paths(a)
    source = (a.exp.root / 'original.txt').read_bytes()
    data, meta = transform(source, 'original')
    meta.update(condition='calibration', split='val250', source=a.exp.source_rel, experiment=a.exp.experiment,
                parser_sha256=sha256((HERE / 'prepare_variants.py').read_bytes()),
                note='identity transformation; frozen original used for val250 reference calibration')
    write_once(pb, data)
    write_once(cal / 'transformation.json', json_bytes(meta))


def launch(a, name, indices=None):
    ace = Path(a.ace_dir)
    cal, pb = paths(a)
    args = ace_args(name, pb)
    prov_name = 'launch_provenance.json' if indices is None else 'supplement_launch_provenance.json'
    scripts = {f'scripts/{p}': sha256((FINER / 'scripts' / p).read_bytes()) for p in
               ('run_finer.sh', 'cost_watch_finer.py', 'playbook_ablation/run_calibration.py',
                'playbook_ablation/collect_eval.py', 'playbook_ablation/prepare_variants.py',
                'playbook_ablation/ablation_config.py')}
    prov = dict(schema_version=SCHEMA_VERSION, experiment=a.exp.experiment, run_name=name, split='val250',
                expected_samples=250,
                supplement_indices=indices, ACE_DIR=str(ace), LIMIT=a.limit,
                ace_head=git(ace, 'rev-parse', 'HEAD').stdout.strip(),
                ace_tree=git(ace, 'rev-parse', 'HEAD^{tree}').stdout.strip(),
                command=['python3', 'scripts/playbook_ablation/run_calibration.py',
                         'run' if indices is None else 'supplement', '--exp', ablation_config.rel(a.exp.root)],
                ace_args=args, entry='eval.finance.run.main() with val250 passed as the evaluated samples'
                if indices is None else 'utils.evaluate_single_test_sample per index (same Generator call as eval)',
                model='gpt-5-mini', api_provider='openai', mode='eval_only', json_mode=True, max_tokens=16384,
                test_workers=20, data_file=VAL_REL,
                data_sha256={f: sha256((ace / 'eval/finance/data' / f).read_bytes()) for f in
                             list(DATA_SHA) + ['sample_config.json']},
                playbook_sha256=sha256(pb.read_bytes()), scripts_sha256=scripts,
                fake_llm=bool(os.environ.get('ABL_FAKE_LLM')), policy=POLICY,
                cwd=str(FINER), launched_at_utc=datetime.now(timezone.utc).isoformat())
    write_once(cal / prov_name, json_bytes(prov))
    (ace / 'results/finer').mkdir(parents=True, exist_ok=True)
    log = ace / f'results/finer/{name}.log'
    inner = ('set -m\n'
             'uv run python "$1" _inner "$2" "$3" "$4" &\n'
             'PID=$!\nset +m\n'
             'python3 "$5" "$PID" "results/finer/$2" "$6" &\n'
             'WPID=$!\nRC=0; wait "$PID" || RC=$?\nwait "$WPID" || true\n'
             'echo "=== FINISHED $(date), exit code $RC"\n')
    with open(log, 'w') as out:
        proc = subprocess.Popen(['nohup', 'caffeinate', '-dims', 'bash', '-c', inner, '_', str(HERE / 'run_calibration.py'),
                                 name, str(pb), ','.join(map(str, indices or [])),
                                 str(FINER / 'scripts/cost_watch_finer.py'), str(a.limit)],
                                cwd=ace, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
    print(f'started in background (pid {proc.pid}). Log: {log}\ncheck: tail -f "{log}"')


# ---------------------------------------------------------------- inside the ACE venv (cwd = ACE_DIR)
def install_fake_llm(val, playbook):
    """Offline test only: replace the OpenAI transport; checks the exact API parameters ACE sends."""
    import openai.resources.chat.completions as cc
    from types import SimpleNamespace as NS
    from ace.prompts.generator import GENERATOR_PROMPT
    index = {GENERATOR_PROMPT.format(playbook, '(empty)', s['question'], s['context']): i for i, s in enumerate(val)}
    broken = {int(x) for x in os.environ.get('ABL_FAKE_BROKEN', '').split(',') if x}
    ids = [b.id for b in parse_playbook(playbook) if b.id]

    def create(self, **kw):
        assert kw['model'] == 'gpt-5-mini' and kw['max_completion_tokens'] == 16384
        assert kw['response_format'] == {'type': 'json_object'} and 'temperature' not in kw
        i = index[kw['messages'][0]['content']]
        body = 'not json' if i in broken else json.dumps(
            {'reasoning': 'fake', 'bullet_ids': [ids[i % 7], ids[(3 * i) % 11], 'zzz-99999'],
             'final_answer': val[i]['target'] if i % 2 else 'a,b,c,d'})
        return NS(choices=[NS(message=NS(content=body))], usage=NS(prompt_tokens=100, completion_tokens=10))
    cc.Completions.create = create


def inner(name, playbook_path, indices):
    sys.path.insert(0, os.getcwd())
    import eval.finance.run as acerun
    from eval.finance.data_processor import DataProcessor
    raw = acerun.load_data(VAL_REL)
    assert len(raw) == 250, len(raw)
    processor = DataProcessor(task_name='finer')
    val = processor.process_task_data(raw)
    playbook = Path(playbook_path).read_text()
    if os.environ.get('ABL_FAKE_LLM'):
        install_fake_llm(val, playbook)
    sys.argv = ['eval.finance.run'] + ace_args(name, playbook_path)
    if not indices:
        acerun.preprocess_data = lambda task_name, config, mode: (None, None, val, processor)
        acerun.main()
        return
    from utils import evaluate_single_test_sample
    args = acerun.parse_args()
    system = acerun.ACE(api_provider=args.api_provider, generator_model=args.generator_model,
                        reflector_model=args.reflector_model, curator_model=args.curator_model,
                        max_tokens=args.max_tokens, initial_playbook=acerun.load_initial_playbook(playbook_path),
                        use_bulletpoint_analyzer=args.use_bulletpoint_analyzer,
                        bulletpoint_analyzer_threshold=args.bulletpoint_analyzer_threshold)
    save_path, log_dir = system._setup_paths(args.save_path, 'finer', 'eval_only')
    idx = [int(x) for x in indices.split(',')]
    json.dump(dict(task_name='finer', mode='eval_only', supplement_indices=idx, generator_model=args.generator_model,
                   config=dict(json_mode=args.json_mode, max_tokens=args.max_tokens)),
              open(os.path.join(save_path, 'run_config.json'), 'w'), indent=2)
    results = []
    for i in idx:
        res, err = evaluate_single_test_sample((i, val[i], system.generator, system.playbook, system.max_tokens,
                                                log_dir, args.json_mode), processor)
        results.append(dict(index=i, success=bool(res), error=err.split(':')[0] if err else None))
    json.dump(dict(results=results), open(os.path.join(save_path, 'supplement_results.json'), 'w'), indent=2)
    print('SUPPLEMENT COMPLETE')


# ---------------------------------------------------------------- collection and reference counts
def run_dir(ace, name):
    runs = list((Path(ace) / f'results/finer/{name}').glob('*/detailed_llm_logs'))
    if len(runs) != 1:
        die(f'expected exactly one run under results/finer/{name}, found {len(runs)}')
    return runs[0].parent


def finished_ok(ace, name):
    log = Path(ace) / f'results/finer/{name}.log'
    return log.exists() and bool(re.search(r'=== FINISHED .*exit code 0', log.read_text(errors='replace')))


def collect_primary(a):
    from collect_eval import collect
    cal, pb = paths(a)
    if not finished_ok(a.ace_dir, a.run_name):
        die('run has not finished with exit code 0; see the log')
    s = collect(run_dir(a.ace_dir, a.run_name), Path(a.ace_dir) / VAL_REL, pb, cal, expected=250, split='val250',
                console_log=Path(a.ace_dir) / f'results/finer/{a.run_name}.log', ace_dir=a.ace_dir)
    keys = ('complete', 'observed_unique_indices', 'all_outputs_valid', 'output_issue_indices', 'missing_indices',
            'duplicate_indices', 'evaluation_failed_indices', 'prompt_mismatch_logs', 'unknown_bullet_ids',
            'per_label_accuracy', 'ace_metric_matches', 'calls', 'cost_usd_list_price', 'wall_seconds_logged_span')
    print(json.dumps({k: s[k] for k in keys}, indent=2))


def prompt_template(ace):
    tree = ast.parse((Path(ace) / 'ace/prompts/generator.py').read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'GENERATOR_PROMPT' for t in node.targets):
            return ast.literal_eval(node.value)
    die('cannot read GENERATOR_PROMPT')


def expected_prompt(template, playbook, raw_sample):
    # Same reconstruction as collect_eval.py (FiNER 'Instruction: ... Input: ... Answer:' format).
    context = raw_sample.get('context', '')
    if 'Input: ' in context and 'Instruction: ' in context:
        question = context.split('Input: ')[0].strip().split('Instruction: ')[1].strip()
        context = context.split('Input: ')[1].split('Answer: ')[0].strip()
    else:
        question, context = context, ''
    return template.format(playbook, '(empty)', question, context)


def read_supplement(a, broken, playbook, samples, valid_ids):
    from collect_eval import parsed_response
    name = a.run_name + '_supplement'
    if not finished_ok(a.ace_dir, name):
        die(f'supplement {name} has not finished with exit code 0')
    run = run_dir(a.ace_dir, name)
    template = prompt_template(a.ace_dir)
    records = {}
    for path in sorted((run / 'detailed_llm_logs').glob('*.json')):
        rec = json.loads(path.read_text())
        m = re.fullmatch(r'test_eval_(\d+)', str(rec.get('call_id', '')))
        if rec.get('role') != 'generator' or not m or int(m[1]) not in broken:
            die(f'unexpected supplement log {path.name}')
        records.setdefault(int(m[1]), []).append((path, rec))
    out = {}
    for i in broken:
        attempts = records.get(i, [])
        entry = dict(sample_index=i, call_count=len(attempts), call_files=[p.name for p, _ in attempts])
        if len(attempts) != 1:
            entry.update(bullet_ids=None, bullet_ids_status='missing' if not attempts else 'duplicate_calls')
        else:
            path, rec = attempts[0]
            _, ids, status, id_status = parsed_response(rec)
            if rec.get('prompt') != expected_prompt(template, playbook, samples[i]):
                ids, id_status = None, 'prompt_mismatch'
            p, c = rec.get('prompt_num_tokens'), rec.get('response_num_tokens')
            entry.update(parse_status=status, bullet_ids=ids, bullet_ids_status=id_status,
                         unknown_bullet_ids=sorted(set(ids) - valid_ids) if ids is not None else None,
                         file_sha256=sha256(path.read_bytes()), prompt_tokens=p, completion_tokens=c,
                         seconds=rec.get('total_time'),
                         cost_usd_list_price=(p * 0.25 + c * 2) / 1e6 if isinstance(p, int) and isinstance(c, int) else None)
        out[i] = entry
    return dict(run_name=name, local_run_path=str(run.resolve()), samples=[out[i] for i in broken])


def references(a):
    cal, pb = paths(a)
    summary = json.loads((cal / 'summary.json').read_text())
    preds = [json.loads(line) for line in (cal / 'predictions.jsonl').read_text().splitlines()]
    playbook = pb.read_text()
    blocks = [b for b in parse_playbook(playbook.encode()) if b.id]
    valid_ids = {b.id for b in blocks}
    raw = (Path(a.ace_dir) / VAL_REL).read_bytes()
    samples = [json.loads(line) for line in raw.splitlines() if line.strip()]
    structural = {k: summary[k] for k in ('unreadable_logs', 'unexpected_logs', 'prompt_mismatch_logs',
                                          'duplicate_indices') if summary[k]}
    if summary['unknown_usage_calls'] or not summary['ace_finished'] or len(preds) != 250 or structural:
        die(f'collection problem, not a per-sample failure; resolve before counting references: {structural}')
    if not summary['complete'] and not (summary['missing_indices'] or summary['evaluation_failed_indices']):
        die('collection incomplete for a reason other than failed/missing samples; inspect summary.json')
    broken = [p['sample_index'] for p in preds if p['bullet_ids_status'] != 'ok']
    refs = {p['sample_index']: p['bullet_ids'] for p in preds if p['bullet_ids_status'] == 'ok'}
    supplement = None
    if broken:
        if not (Path(a.ace_dir) / f'results/finer/{a.run_name}_supplement').exists():
            print(f'{len(broken)} broken reference lists at indices {broken}. Per policy, run the supplement once:\n'
                  f'  python3 scripts/playbook_ablation/run_calibration.py supplement --exp {ablation_config.rel(a.exp.root)}')
            sys.exit(3)
        supplement = read_supplement(a, broken, playbook, samples, valid_ids)
        for s in supplement['samples']:
            if s['bullet_ids_status'] == 'ok':
                refs[s['sample_index']] = s['bullet_ids']
        write_once(cal / 'supplement.json', json_bytes(dict(schema_version=SCHEMA_VERSION, policy=POLICY, **supplement)))
    still = [i for i in range(250) if i not in refs]
    unknown = {}
    for i, ids in refs.items():
        for x in set(ids) - valid_ids:
            unknown.setdefault(x, []).append(i)
    counts = {b.id: sum(b.id in set(refs[i]) for i in refs) for b in blocks}
    never = [b.id for b in blocks if counts[b.id] == 0] if not still else None
    u = len(never) if never is not None else None
    k = a.exp.drop60
    branch = (None if u is None else 'skip: U = 0' if u == 0 else
              f'delete {k} sampled (seed 101) from U; reuse random_drop_60 controls' if u >= k else
              f'delete all U = {u}; evaluate random_drop_matched_{u}_s1/s2/s3 (seeds 101-103)')
    record = dict(
        schema_version=SCHEMA_VERSION, status='blocked' if still else 'complete', policy=POLICY,
        experiment=a.exp.experiment, targeted_drop_count=k,
        source=a.exp.source_rel, source_sha256=sha256(pb.read_bytes()),
        data_file=VAL_REL, data_sha256=sha256(raw), expected_samples=250,
        first_attempt=dict(per_label_accuracy=summary['per_label_accuracy'],
                           all_labels_correct_rate=summary['all_labels_correct_rate'], complete=summary['complete'],
                           broken_reference_indices=broken, collector_summary_sha256=sha256((cal / 'summary.json').read_bytes())),
        supplement=None if supplement is None else dict(run_name=supplement['run_name'], indices=broken,
                                                        fixed=[s['sample_index'] for s in supplement['samples'] if s['bullet_ids_status'] == 'ok']),
        valid_reference_samples=len(refs), still_broken_indices=still,
        unknown_bullet_ids={k: sorted(v) for k, v in sorted(unknown.items())},
        counting_rule='each valid playbook ID counted at most once per sample; unknown IDs excluded',
        referenced_rules=sum(c > 0 for c in counts.values()), original_rules=len(blocks),
        per_rule_sample_counts=counts, never_referenced_ids=never, U=u, targeted_branch=branch,
        blocked_reason=(f'{len(still)} samples still broken after one supplement rerun; targeted selection blocked '
                        'per policy' if still else None),
        script_sha256=sha256(Path(__file__).read_bytes()))
    write_once(cal / 'reference_counts.json', json_bytes(record))
    shown = {k: record[k] for k in ('status', 'valid_reference_samples', 'still_broken_indices', 'referenced_rules',
                                    'U', 'targeted_branch')}
    shown['unknown_bullet_ids'] = {k: f'{len(v)} samples' for k, v in record['unknown_bullet_ids'].items()}
    print(json.dumps(shown, indent=2))
    sys.exit(4 if still else 0)


def status(a):
    for name in (a.run_name, a.run_name + '_supplement'):
        log = Path(a.ace_dir) / f'results/finer/{name}.log'
        if not log.exists():
            print(f'{name}: not started (no log)')
            continue
        text = log.read_text(errors='replace')
        done = len(re.findall(r'\[GENERATOR\] Call test_eval_\d+ completed', text))
        tail = [line for line in text.splitlines() if 'cost_watch' in line or 'FINISHED' in line or 'Accuracy' in line][-3:]
        print(f'{name}: {done} generator calls completed\n  ' + '\n  '.join(tail))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '_inner':
        inner(sys.argv[2], sys.argv[3], sys.argv[4])
        sys.exit(0)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['check', 'run', 'status', 'collect', 'supplement', 'references'])
    ap.add_argument('--exp', required=True, help='prepared experiment directory, e.g. results/playbook_ablation/r3_bs20')
    ap.add_argument('--ace-dir', default=os.environ.get('ACE_DIR'))
    ap.add_argument('--limit', type=float, default=float(os.environ.get('LIMIT', 30)))
    ap.add_argument('--run-name', help=argparse.SUPPRESS)  # offline tests only
    a = ap.parse_args()
    if not a.ace_dir:
        die('set ACE_DIR to your ACE checkout')
    a.ace_dir = str(Path(a.ace_dir).expanduser().resolve())
    a.exp = ablation_config.load(a.exp)
    official = a.exp.run_name('calibration')
    a.run_name = a.run_name or official
    if os.environ.get('ABL_FAKE_LLM') and (a.run_name == official or a.exp.root.is_relative_to(FINER / 'results')):
        die('ABL_FAKE_LLM is for offline tests; use a test --run-name and an experiment directory outside results/')
    if a.cmd == 'check':
        preflight(a, a.run_name)
        # r1/bs4 measured: 0.2214 prompt tokens per playbook character per call, 2,122 completion tokens per call.
        size = len((a.exp.root / 'original.txt').read_bytes())
        est = 250 * (size * 0.2214 * 0.25 + 2122 * 2) / 1e6
        print(f'check only: no API calls made. run would launch {a.run_name} with LIMIT ${a.limit:g} '
              f'(estimated ~${est:.2f} for 250 Generator calls with a {size:,}-character playbook).')
    elif a.cmd == 'run':
        preflight(a, a.run_name)
        write_identity(a)
        launch(a, a.run_name)
    elif a.cmd == 'status':
        status(a)
    elif a.cmd == 'collect':
        collect_primary(a)
    elif a.cmd == 'supplement':
        cal, _ = paths(a)
        broken = [json.loads(line)['sample_index'] for line in (cal / 'predictions.jsonl').read_text().splitlines()
                  if json.loads(line)['bullet_ids_status'] != 'ok']
        if not broken:
            die('no broken reference lists; no supplement needed')
        preflight(a, a.run_name + '_supplement')
        launch(a, a.run_name + '_supplement', broken)
    elif a.cmd == 'references':
        references(a)
