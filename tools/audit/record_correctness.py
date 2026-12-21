#!/usr/bin/env python3
"""Capture exact source-bridge red/green/full-suite evidence. NOT native MQL5.
Use --stage before to require a failing focused regression; after requires
focused and full available local checks to pass. Never replaces old records.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]

def run(command):
    p=subprocess.run(command,cwd=ROOT,text=True,capture_output=True)
    return dict(command=command,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr)

def main():
    p=argparse.ArgumentParser();p.add_argument('--issue',required=True);p.add_argument('--stage',choices=['before','after'],required=True);p.add_argument('--pattern',required=True);p.add_argument('--attempt',type=int,default=1);a=p.parse_args()
    assert a.attempt>=1
    stage=a.stage if a.attempt==1 else a.stage+'_'+str(a.attempt)
    result={'scope':'Actual-source limited C++ bridge/host mocks + Python checks, NOT native MQL5',
      'head':run(['git','rev-parse','HEAD'])['stdout'].strip(),
      'source_sha256':{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for root in ['Include','Indicators','Scripts'] for f in (ROOT/root).rglob('*') if f.suffix in ['.mqh','.mq5']},
      'focused':run(['python3','-m','unittest','discover','-s','tools/audit','-p',a.pattern,'-v'])}
    print(result['focused']['stderr'])
    if a.stage=='after':
        result['full']=[run(cmd) for cmd in [
          ['python3','-m','unittest','discover','-s','tools/audit','-p','test_*.py','-v'],
          ['python3','tools/audit/qsmc_reference_harness.py'],
          ['python3','tools/audit/mql5_static_check.py'],
          ['python3','-m','compileall','-q','tools/audit']]]
        for r in result['full']:print(' '.join(r['command']),r['exit_code'],r['stderr'][-180:] or r['stdout'][:100])
    path=ROOT/'tools/audit/phase2_results.json';j=json.loads(path.read_text())
    target=j.setdefault('correctness_continuation',{}).setdefault(a.issue,{})
    if stage in target:raise SystemExit('Stage already recorded: do not overwrite historical evidence; choose a new issue id')
    target[stage]=result;path.write_text(json.dumps(j,indent=2)+'\n')
    review=ROOT/'tools/audit/review.json';d=json.loads(review.read_text())
    d['development'].setdefault('correctness_runs',{}).setdefault(a.issue,{})[stage]={'evidence':'tools/audit/phase2_results.json.correctness_continuation.'+a.issue+'.'+stage,'focused_exit':result['focused']['exit_code'],'full_exits':[r['exit_code'] for r in result.get('full',[])],'native':'UNVERIFIED'}
    review.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
    assert (result['focused']['exit_code']!=0 if a.stage=='before' else result['focused']['exit_code']==0)
    assert all(r['exit_code']==0 for r in result.get('full',[]))

if __name__=='__main__':main()
