#!/usr/bin/env python3
"""Sequential Part A queue for a prepared experiment. Requires an explicit total USD budget.

Use --exp EXP --ace-dir ACE --approved-budget-usd USD; --check launches nothing.
By default, manifest conditions are queued. --conditions and --batch select an
explicit batch of prepared test441 variants. Calibration is always separate.
Optional --smoke runs three paid training-split samples before the queue.

The shared run_train.sh remains the formal entry point. This supervisor monitors
its detached process, records provenance, collects every completed run and stops
on ambiguous/incomplete prior output. It never silently retries a condition.
"""
import argparse
import fcntl
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from prepare_variants import sha256, json_bytes, write_once
from collect_eval import collect
import ablation_config

def stamp():
    return datetime.now(timezone.utc).isoformat()

def save(path,obj):
    tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_bytes(json_bytes(obj));tmp.replace(path)

def smoke_child(ace,root):
    exp=ablation_config.load(root)
    os.chdir(ace);sys.path.insert(0,str(ace))
    from ace import ACE
    from eval.finance.data_processor import DataProcessor
    raw=[json.loads(x) for x in (ace/'eval/finance/data/finer_train_500_seed42.jsonl').read_text().splitlines()[:3]]
    base=ace/'results/finer'/exp.run_name('api_smoke')
    base.mkdir(exist_ok=False)
    write_once(base/'smoke_data.jsonl',b''.join(json.dumps(x).encode()+b'\n' for x in raw))
    pb=root/'original.txt'
    runner=ACE(api_provider='openai',generator_model='gpt-5-mini',reflector_model='gpt-5-mini',curator_model='gpt-5-mini',max_tokens=16384,initial_playbook=pb.read_text())
    config=dict(task_name='finer',mode='eval_only',json_mode=True,max_tokens=16384,test_workers=20,save_dir=str(base),api_provider='openai',initial_playbook_path=str(pb))
    runner.run(mode='eval_only',test_samples=DataProcessor('finer').process_task_data(raw),data_processor=DataProcessor('finer'),config=config)

def snapshot(base):
    n=p=c=unknown=0
    for path in base.glob('*/detailed_llm_logs/*.json'):
        try:
            r=json.loads(path.read_text())
        except (OSError,ValueError):
            unknown+=1
            continue
        n+=1
        a,b=r.get('prompt_num_tokens'),r.get('response_num_tokens')
        if not isinstance(a,int) or not isinstance(b,int):unknown+=1
        else:p+=a;c+=b
    return dict(calls=n,prompt_tokens=p,completion_tokens=c,unknown_usage_calls=unknown,cost_usd=(p*.25+c*2)/1e6)

def terminate_tree(pid):
    # Only descendants of the launcher recorded for this run, deepest first.
    rows=subprocess.check_output(['ps','-axo','pid=,ppid='],text=True).splitlines()
    children={}
    for row in rows:
        child,parent=map(int,row.split());children.setdefault(parent,[]).append(child)
    order=[]
    def visit(p):
        for c in children.get(p,[]):visit(c)
        order.append(p)
    visit(pid)
    for p in order:
        try:os.kill(p,signal.SIGTERM)
        except ProcessLookupError:pass
    time.sleep(3)
    for p in order:
        try:os.kill(p,signal.SIGKILL)
        except ProcessLookupError:pass

def main(a):
    ace=Path(a.ace_dir).expanduser().resolve();shared=Path(a.shared_dir).expanduser().resolve()
    exp=ablation_config.load(a.exp)
    root=exp.root
    for value in (a.approved_budget_usd,a.limit,a.reserve_usd):
        if not math.isfinite(value) or value<=0:
            raise ValueError('Budget, per-run limit and reserve must be positive finite numbers')
    manifest=exp.manifest
    selected=getattr(a,'conditions',None)
    batch=getattr(a,'batch',None)
    suffix=''
    if bool(selected)!=bool(batch):
        raise ValueError('--conditions and --batch must be used together')
    if selected:
        if a.smoke:
            raise ValueError('Selected batches do not run a smoke evaluation')
        if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]*',batch):
            raise ValueError('Invalid batch name')
        if len(selected)!=len(set(selected)):
            raise ValueError('Duplicate selected conditions')
        listed={item['condition']:item for item in manifest['conditions']}
        items=[]
        for condition in selected:
            if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]*',condition):
                raise ValueError('Invalid condition name')
            meta=json.loads((root/condition/'transformation.json').read_text())
            if meta.get('condition')!=condition:
                raise ValueError(f'Condition metadata mismatch: {condition}')
            item=listed.get(condition,dict(condition=condition,run_name=exp.run_name(condition),
                         playbook=f'{condition}/playbook.txt',sha256=meta['output_sha256']))
            items.append(item)
        manifest=dict(exp.manifest,conditions=items)
        suffix='_'+batch
        prior=root/f'queue{suffix}_status.json'
        if prior.exists() and json.loads(prior.read_text()).get('selected_conditions')!=selected:
            raise ValueError('Batch name already used for a different condition list')
    for item in manifest['conditions']:
        if item['run_name']!=exp.run_name(item['condition']):
            raise ValueError('Run name does not match experiment')
        pb=root/item['playbook']
        meta=json.loads((root/item['condition']/'transformation.json').read_text())
        if sha256(pb.read_bytes())!=item['sha256'] or meta['output_sha256']!=item['sha256'] or meta['source_sha256']!=exp.source_sha256:
            raise ValueError(f"Playbook/hash mismatch: {item['condition']}")
    if a.check:
        for item in manifest['conditions']:
            base=ace/'results/finer'/item['run_name']
            print(f"{item['run_name']}: {'existing; collect only, never relaunch' if base.exists() else 'not yet run'}")
        print(f'Check only: {exp.experiment}, {len(manifest["conditions"])} evaluations; '
              f'budget ${a.approved_budget_usd:g}, per-run limit ${a.limit:g}, reserve ${a.reserve_usd:g}; '
              f'optional paid smoke={a.smoke}. No files changed or API calls made.')
        return
    with (root/'queue.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run_queue(a,ace,shared,exp,manifest,suffix)

def run_queue(a,ace,shared,exp,manifest,suffix):
    root=exp.root
    smoke_name=exp.run_name('api_smoke')
    smoke=ace/'results/finer'/smoke_name
    actual_diff=subprocess.check_output(['git','-C',str(ace),'diff','82709de','--','*.py'])
    assert actual_diff==(shared/'patches/01-gpt5-temperature.patch').read_bytes(), 'ACE must have patch01 only'
    assert subprocess.check_output(['git','-C',str(ace),'diff','HEAD','--','*.py'])==b''
    env=os.environ.copy();env.update(ACE_DIR=str(ace),SPLIT='sub500',LIMIT=str(a.limit),PYTHONDONTWRITEBYTECODE='1',PYTHONUNBUFFERED='1')
    subprocess.run(['bash','scripts/use_split.sh'],cwd=shared,env=env,check=True)
    # Durable approval record; a resume may keep the same or explicitly revised budget.
    approval=dict(approved_total_budget_usd=a.approved_budget_usd,approval_source='Explicit --approved-budget-usd argument',recorded_at_utc=stamp(),per_run_limit_usd=a.limit,total_stop_reserve_usd=a.reserve_usd,smoke_limit_usd=.25)
    save(root/f'budget_approval{suffix}.json',approval)
    state=dict(status='running',started_at_utc=stamp(),approved_total_budget_usd=a.approved_budget_usd,conditions=[],current=None,selected_conditions=[r['condition'] for r in manifest['conditions']])
    all_names=([smoke_name] if not suffix else [])+[r['run_name'] for r in manifest['conditions']]
    def update():
        spending={n:snapshot(ace/'results/finer'/n) for n in all_names}
        state['spending']=spending;state['total_cost_usd']=sum(s['cost_usd'] for s in spending.values());state['updated_at_utc']=stamp()
        save(root/f'queue{suffix}_status.json',state)
        return spending
    def require_budget(next_limit):
        update()
        if any(v['unknown_usage_calls'] for v in state['spending'].values()):
            raise RuntimeError('Unknown logged usage; inspect before launching another run')
        if next_limit+a.reserve_usd>a.approved_budget_usd-state['total_cost_usd']:
            raise RuntimeError('Insufficient remaining budget for next run limit plus reserve')

    def monitor(name,pid,log,limit,child=None):
        started=time.monotonic();last_print=0
        while True:
            spend=update();current=spend[name]
            text=log.read_text(errors='replace') if log.exists() else ''
            done=re.search(r'=== FINISHED .*exit code (\d+)',text)
            if child is not None and child.poll() is not None:
                if child.returncode!=0:raise RuntimeError('API smoke process failed; inspect local ACE log')
                return
            if done:
                if int(done[1])!=0:raise RuntimeError(f'{name} failed; exit {done[1]}')
                return
            reason=None
            if current['cost_usd']>limit:reason='per_run_cost_stop'
            if state['total_cost_usd']>=a.approved_budget_usd-a.reserve_usd:reason='total_budget_reserve_stop'
            if current['unknown_usage_calls']:reason='unknown_logged_usage'
            if time.monotonic()-started>7200:reason='two_hour_run_timeout'
            if reason:
                terminate_tree(pid);raise RuntimeError(reason)
            if time.monotonic()-last_print>60:
                print(json.dumps(dict(current=name,calls=current['calls'],run_cost=current['cost_usd'],total_cost=state['total_cost_usd'])),flush=True);last_print=time.monotonic()
            time.sleep(5)
    def launch_provenance(condition,args):
        data={}
        for f in ['finer_train_500_seed42.jsonl','finer_val_250_seed42.jsonl','finer_test_subset_006_seed42.jsonl','sample_config.json']:
            data[f]=sha256((ace/'eval/finance/data'/f).read_bytes())
        scripts={str(p.relative_to(shared)):sha256(p.read_bytes()) for p in (shared/'scripts/playbook_ablation').glob('*.py')}
        scripts.update({f'scripts/{f}':sha256((shared/'scripts'/f).read_bytes()) for f in ['run_train.sh','run_finer.sh','cost_watch_finer.py']})
        write_once(root/condition/'launch_provenance.json',json_bytes(dict(launched_at_utc=stamp(),command=args,cwd=str(shared),ACE_DIR=str(ace),SPLIT='sub500',LIMIT=.25 if condition=='api_smoke' else a.limit,experiment=exp.experiment,playbook_sha256=sha256((root/'original.txt' if condition=='api_smoke' else root/condition/'playbook.txt').read_bytes()),mode='eval_only',model='gpt-5-mini',api_provider='openai',json_mode=True,max_tokens=16384,test_workers=20,approved_total_budget_usd=a.approved_budget_usd,ace_head=subprocess.check_output(['git','-C',str(ace),'rev-parse','HEAD'],text=True).strip(),data_sha256=data,scripts_sha256=scripts)))
    try:
        if a.smoke:
            smoke_out=root/'api_smoke';smoke_out.mkdir(exist_ok=True)
            state['current']='api_smoke';update()
            if not smoke.exists():
                require_budget(.25)
                args=[str(ace/'.venv/bin/python'),str(Path(__file__).resolve()),'--smoke-child',
                      '--ace-dir',str(ace),'--exp',str(root),'--shared-dir',str(shared)]
                log=ace/'results/finer'/f'{smoke_name}.log'
                if log.exists() or (smoke_out/'predictions.jsonl').exists():
                    raise RuntimeError('Prior smoke artifacts exist without raw run; inspect before relaunching')
                launch_provenance('api_smoke',args)
                with log.open('x') as f:
                    child=subprocess.Popen(args,cwd=ace,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
                monitor(smoke_name,child.pid,log,.25,child)
            result=collect(smoke,smoke/'smoke_data.jsonl',root/'original.txt',smoke_out,3,'smoke',ace_dir=ace)
            if not result['complete']:raise RuntimeError('API smoke collection incomplete; no formal runs started')
            state['smoke_complete']=True;update()
        for item in manifest['conditions']:
            condition=item['condition'];name=item['run_name'];base=ace/'results/finer'/name
            log=ace/'results/finer'/f'{name}.log';out=root/condition;pb=root/item['playbook']
            state['current']=condition;update()
            if not base.exists():
                require_budget(a.limit)
                if (out/'predictions.jsonl').exists():
                    raise RuntimeError(f'{condition}: collected output exists without raw run; inspect, never relaunch')
                if log.exists():raise RuntimeError(f'Prior launch log exists without run directory: {name}; manual inspection required')
                args=['bash','scripts/run_train.sh',name,'--mode','eval_only','--initial_playbook_path',str(pb)]
                launch_provenance(condition,args)
                launch=subprocess.run(args,cwd=shared,env=env,check=True,capture_output=True,text=True)
                match=re.search(r'started in background \(pid (\d+)\)',launch.stdout)
                if not match:raise RuntimeError('Could not identify formal launcher PID')
                pid=int(match[1]);state['current_launcher_pid']=pid;update()
                monitor(name,pid,log,a.limit)
            # Existing directories are collected only. Partial ones are never relaunched.
            if not log.exists() or not re.search(r'=== FINISHED .*exit code 0',log.read_text(errors='replace')):
                raise RuntimeError(f'{condition}: prior run is unfinished or failed; inspect before resuming')
            summary=collect(base,ace/'eval/finance/data/finer_test_subset_006_seed42.jsonl',pb,out,441,'test441',log,ace)
            if not summary['complete']:raise RuntimeError(f'{condition}: incomplete or invalid existing results; no automatic rerun')
            state['conditions'].append(dict(condition=condition,status='complete',cost_usd=summary['cost_usd_list_price'],per_label_accuracy=summary['per_label_accuracy'],all_labels_correct_rate=summary['all_labels_correct_rate']))
            update();print(f'COLLECTED {condition}: 441/441',flush=True)
        state['status']='complete';state['current']=None;state['finished_at_utc']=stamp();update()
    except Exception as exc:
        state['status']='stopped';state['stop_reason']=str(exc);update();raise

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--ace-dir',required=True)
    ap.add_argument('--shared-dir',default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument('--exp',required=True,help='Prepared experiment directory')
    ap.add_argument('--conditions',nargs='+',help='Prepared test441 conditions to run, in order')
    ap.add_argument('--batch',help='Separate progress/budget record name for --conditions')
    ap.add_argument('--check',action='store_true',help='Validate manifest and print queue; no writes or API calls')
    ap.add_argument('--smoke',action='store_true',help='Run/collect an optional three-sample paid smoke test')
    ap.add_argument('--limit',type=float,default=30,help='Per-evaluation cost threshold, also reserved before each launch')
    ap.add_argument('--reserve-usd',type=float,default=3,help='Leave this amount for in-flight costs; not a hard billing cap')
    ap.add_argument('--approved-budget-usd',type=float)
    ap.add_argument('--smoke-child',action='store_true',help=argparse.SUPPRESS)
    a=ap.parse_args()
    if a.smoke_child:smoke_child(Path(a.ace_dir).expanduser().resolve(),Path(a.exp).resolve())
    elif a.approved_budget_usd is None:ap.error('Explicit approved total budget required')
    else:main(a)
