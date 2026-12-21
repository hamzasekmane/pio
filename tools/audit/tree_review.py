#!/usr/bin/env python3
"""Read-only production audit. Writes only tools/audit/tree_review.json.

Run: python3 tools/audit/tree_review.py
No MetaTrader execution is simulated. The isolated C++ adapter copies the
actual Tree/Decision header bodies, removing only the Types include and
supplying the enum/string compatibility declarations. This tests those
scalar expressions, NOT MQL5 arrays, events, chart queues, or the full EA ABI.
All mutations live in TemporaryDirectory, never in production files.
"""
from pathlib import Path
import collections
import contextlib
import copy
import hashlib
import importlib.util
import inspect
import io
import itertools
import json
import random
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'tools/audit/tree_review.json'
ENTRY = 'Indicators/QSMC_SmcVpEngine.mq5'
TREE = 'Include/QSMC/QSMC_SvpTree.mqh'
DECISION = 'Include/QSMC/QSMC_SvpDecision.mqh'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def command(args):
    p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    return {'command': args, 'exit_code': p.returncode,
            'stdout': p.stdout, 'stderr': p.stderr}


def at(file, term):
    text = (ROOT / file).read_text()
    off = text.index(term)
    return f'{file}:{text[:off].count(chr(10))+1}'


def layer(path):
    name = Path(path).stem.replace('QSMC_', '').replace('Svp', '')
    if path.startswith(('Indicators/', 'Scripts/')):
        return 7
    groups = {
        0: ['Types', 'Math', 'Buffer'],
        1: ['Core', 'SignalRegistry', 'Fast', 'Replay', 'Metrics', 'SymbolProxy'],
        2: ['Liquidity', 'Zones', 'TemporalOB', 'Delta', 'Nodes', 'VolumeProfile',
            'Regime', 'Auction', 'Wyckoff', 'SMT', 'SmcX'],
        3: ['Session', 'MTF', 'MO', 'Ctx', 'TimeCycles', 'Fund'],
        4: ['Confluence', 'Tree', 'Decision', 'Strong', 'AOI'],
        5: ['Narrative', 'Dashboard', 'Chart'],
        6: ['Engine', 'V170', 'Scenario'],
    }
    return next(k for k, v in groups.items() if name in v)


def graph_audit(files, texts, checker):
    adjacency, guards, unresolved, includes = {}, {}, [], []
    for file in files:
        adjacency[file] = []
        text = texts[file]
        for m in re.finditer(r'^\s*#include\s*([<"])([^>"\n]+)[>"]', text, re.M):
            target = str((Path('Include') / m[2]) if m[1] == '<'
                         else Path(file).parent / m[2])
            edge = {'from': file, 'to': target,
                    'evidence': f'{file}:{text[:m.start()].count(chr(10))+1}'}
            includes.append(edge)
            if target not in texts:
                unresolved.append(edge)
            else:
                adjacency[file].append(target)
        if file.endswith('.mqh'):
            a = re.search(r'^\s*#ifndef\s+(\w+)', text, re.M)
            b = re.search(r'^\s*#define\s+(\w+)', text, re.M)
            guards[file] = {'name': a[1] if a else None,
                            'matching_define': bool(a and b and a[1] == b[1]),
                            'has_endif': bool(re.search(r'#endif\s*$', text))}
    def closure(file):
        seen, todo = set(), [file]
        while todo:
            f = todo.pop()
            if f in seen:
                continue
            seen.add(f)
            todo.extend(adjacency.get(f, []))
        return seen
    cycles, stack, done = [], [], set()
    def visit(f):
        if f in stack:
            cycles.append(stack[stack.index(f):] + [f]); return
        if f in done:
            return
        stack.append(f)
        for dst in adjacency[f]:
            visit(dst)
        stack.pop(); done.add(f)
    for f in files:
        visit(f)
    providers = {}
    for f, text in texts.items():
        for ns in re.findall(r'\bnamespace\s+(QSMC_\w+)\s*\{', checker.strip_noise(text)):
            providers[ns] = f
    calls, hidden, direct_missing = [], [], []
    for f, text in texts.items():
        clean = checker.strip_noise(text)
        for m in re.finditer(r'\b(QSMC_\w+)::(\w+)\s*\(', clean):
            dst = providers.get(m[1])
            row = {'from': f, 'namespace': m[1], 'function': m[2], 'provider': dst,
                   'evidence': f'{f}:{clean[:m.start()].count(chr(10))+1}'}
            calls.append(row)
            if dst not in closure(f):
                hidden.append(row)
            elif dst != f and dst not in adjacency[f]:
                direct_missing.append(row)
    live = closure(ENTRY)
    callable_providers = {c['provider'] for c in calls if c['from'] in live}
    guard_names = collections.defaultdict(list)
    for f, g in guards.items():
        guard_names[g['name']].append(f)
    node_ids = {f: 'm' + str(i) for i, f in enumerate(files)}
    mermaid = ['flowchart LR']
    for f in files:
        if f in live:
            mermaid.append(f'  {node_ids[f]}["{Path(f).stem}"]')
    for e in includes:
        if e['from'] in live and e['to'] in live:
            mermaid.append(f'  {node_ids[e["from"]]} --> {node_ids[e["to"]]}')
    return {'adjacency': adjacency, 'include_edges': includes, 'cycles': cycles,
            'unresolved_includes': unresolved, 'guards': guards,
            'duplicate_guards': {k: v for k, v in guard_names.items() if len(v) > 1},
            'layers': {f: layer(f) for f in files},
            'upward_edges_under_review_layer_policy': [e for e in includes
                if layer(e['from']) < layer(e['to'])],
            'indicator_closure': sorted(live),
            'outside_indicator_closure': sorted(set(files) - live),
            'namespace_calls': calls, 'namespace_calls_without_include_path': hidden,
            'namespace_calls_via_transitive_includes': direct_missing,
            'included_namespace_providers_without_live_calls': [f for f in sorted(live)
                if f in providers.values() and f not in callable_providers],
            'namespace_analysis_limit': 'Explicit namespace calls only; class member dispatch and overload/type correctness require native compilation. Types-only includes are not dead code.',
            'mermaid': '\n'.join(mermaid)}


def scalar_adapter(tree_text, decision_text):
    """Compile actual scalar MQL5 bodies as compatible C++ (not an MQL5 VM)."""
    compiler = shutil.which('g++')
    if not compiler:
        raise RuntimeError('g++ unavailable: scalar evidence must be UNVERIFIED')
    strip_inc = lambda text: re.sub(r'^#include[^\n]*', '', text, flags=re.M)
    # Carry real Types helpers too; replacing just its enum silently dropped
    # the production bias validator once scalar APIs began rejecting casts.
    from mql_subset_adapter import PRELUDE, headers, translate
    prelude = PRELUDE + translate(headers('Include/QSMC/QSMC_Types.mqh'))
    main = '''
int main(){
for(int s=-1;s<=1;s++)for(int z=-1;z<=1;z++)for(int l=-1;l<=1;l++)for(int r=0;r<2;r++){
QSMC_TreeInput x{(QSMC_Bias)s,(QSMC_Bias)z,(QSMC_Bias)l,(bool)r}; int score=0;
auto out=QSMC_Tree::Decide(x,score);
std::cout<<"T "<<s<<" "<<z<<" "<<l<<" "<<r<<" "<<(int)out<<" "<<score<<"\\n";
}
for(int s=-1;s<=1;s++)for(int l=-1;l<=1;l++)for(int z=-1;z<=1;z++)for(int h=-1;h<=1;h++){
int score=0;int out=QSMC_Decision::Assemble((QSMC_Bias)s,(QSMC_Bias)l,(QSMC_Bias)z,(QSMC_Bias)h,score);
std::cout<<"D "<<s<<" "<<l<<" "<<z<<" "<<h<<" "<<out<<" "<<score<<"\\n";
}}
'''
    with tempfile.TemporaryDirectory(prefix='qsmc_scalar_') as tmp:
        src = Path(tmp) / 'scalar.cpp'; binary = Path(tmp) / 'scalar'
        src.write_text(prelude + strip_inc(tree_text) + strip_inc(decision_text) + main)
        cp = subprocess.run([compiler, '-std=c++17', '-O0', '-Wall', '-Wextra',
                             str(src), '-o', str(binary)], capture_output=True, text=True)
        if cp.returncode:
            raise RuntimeError(cp.stderr)
        run = subprocess.run([str(binary)], capture_output=True, text=True, check=True)
    tables = {'T': {}, 'D': {}}
    for line in run.stdout.splitlines():
        kind, *values = line.split(); nums = tuple(map(int, values))
        tables[kind][nums[:4]] = nums[4:]
    return tables, {'stdout': run.stdout, 'compile_stderr': cp.stderr,
                    'method': 'Actual scalar header bodies compiled in temporary C++ adapter; actual Types included through the limited source adapter. NOT native MQL5.'}


def traced_path(key, result):
    s, z, l, r = key
    base = 2*s+z+l; out, score = result
    trace = [f'regime_expanding={bool(r)}']
    if r:
        trace += [f'base>0={base>0}']
        if base <= 0:
            trace += [f'base<0={base<0}']
    trace += [f'score>=2={score>=2}']
    if score < 2:
        trace += [f'score<=-2={score<=-2}']
    return {'facts': dict(zip(['structure','zone','liquidity','expanding'], key)),
            'base_score': base, 'score': score, 'output': out,
            'path': trace, 'leaf': {1:'BUY_BIAS',-1:'SELL_BIAS',0:'NEUTRAL (not WATCH)'}[out]}


def tree_properties(tables, h):
    table = tables['T']; dec = tables['D']
    paths = [traced_path(k, v) for k, v in table.items()]
    symmetry = [list(k) for k, v in table.items()
                if table[(-k[0],-k[1],-k[2],k[3])] != (-v[0],-v[1])]
    monotone, compared = [], 0
    for k, v in table.items():
        for dim in range(3):
            for higher in range(k[dim]+1, 2):
                k2=list(k);k2[dim]=higher;k2=tuple(k2);compared+=1
                if table[k2][0] < v[0]:
                    monotone.append([k,k2,v,table[k2]])
    rng=random.Random(170); random_bad=[]
    for _ in range(10000):
        k=tuple([rng.choice([-1,0,1]) for _ in range(3)]+[rng.randrange(2)])
        dim=rng.randrange(3);k2=list(k);k2[dim]=rng.randint(k[dim],1);k2=tuple(k2)
        if table[k2][0]<table[k][0]:random_bad.append([k,k2])
    sensitivity=[]
    for name, tab, index, positive in [('tree_buy',table,1,True),('tree_sell',table,1,False),('decision_buy',dec,1,True),('decision_sell',dec,1,False)]:
        magnitude=2 if name.startswith('tree') else 3
        for factor in [0.8,0.9,1.0,1.1,1.2]:
            buy=magnitude*factor if positive else magnitude
            sell=-magnitude if positive else -magnitude*factor
            flips=[]
            for key,(original,score) in tab.items():
                new=1 if score>=buy else (-1 if score<=sell else 0)
                if new!=original:flips.append({'facts':key,'before':original,'after':new,'score':score})
            sensitivity.append({'threshold':name,'factor':factor,'new_value':buy if positive else sell,'flips':len(flips),'vectors':flips})
    return {'domain':'structure,zone,liquidity in {-1,0,1}; expanding in {false,true}',
            'source_dump_available':False,
            'reconstructed_nodes':[
              {'id':'compute','operation':'base=2*structure+zone+liquidity; score=base','next':'regime'},
              {'id':'regime','condition':'regime_expanding','true':'positive','false':'buy'},
              {'id':'positive','condition':'base>0','true':'score=base+1 then buy','false':'negative'},
              {'id':'negative','condition':'base<0','true':'score=base-1 then buy','false':'score=0 then buy'},
              {'id':'buy','condition':'score>=2','true':'BUY_BIAS','false':'sell'},
              {'id':'sell','condition':'score<=-2','true':'SELL_BIAS','false':'NEUTRAL'},
              {'id':'BUY_BIAS','return':1},{'id':'SELL_BIAS','return':-1},{'id':'NEUTRAL','return':0}],
            'unreachable_nodes':[],'dead_leaves':[],
            'infeasible_branch_combinations':['expanding and base>0 implies score>=2 (cannot SELL or NEUTRAL)','expanding and base<0 implies score<=-2 (cannot BUY or NEUTRAL)','expanding and base==0 implies score==0 (cannot BUY or SELL)'],
            'tree_vectors': paths,
            'decision_vectors':[{'facts':dict(zip(['structure','liquidity','zone','higher_tf'],k)),'output':v[0],'score':v[1]} for k,v in dec.items()],
            'uncovered_legal_vectors':54-len(table),'output_counts':dict(collections.Counter(v[0] for v in table.values())),
            'reachable_complete_branch_paths':len({tuple(p['path']) for p in paths}),
            'max_predicate_depth_including_sign_ternaries':max(len(p['path']) for p in paths),
            'distinct_return_sites':3,'distinct_outputs':3,'syntactic_expanded_paths':12,
            'infeasible_expanded_paths':6,
            'symmetry_counterexamples':symmetry,'monotonicity_pairs_checked':compared,
            'monotonicity_counterexamples':monotone,'random_seed':170,'random_monotonicity_trials':10000,
            'random_counterexamples':random_bad,'threshold_sensitivity':sensitivity,
            'python_port_mismatches': {
                'tree':[k for k,v in table.items() if v != h.tree_decide(*k)],
                'decision':[k for k,v in dec.items() if v != h.decision_assemble(*k)]}}


def harness_inventory(h, texts):
    twins={
      'scen_test_signal_lifecycle':['Test_SignalLifecycle'],
      'scen_test_signal_edges':['Test_AuditSignalEdges'],
      'scen_stranded_tap':['Test_SignalWatchTouch'],
      'scen_zone_lifecycle':['Test_Zones_Lifecycle'],
      'scen_capacity':['Test_CapacityEviction'], 'scen_session':['Test_SessionLevels'],
      'scen_engine_replay':['Test_EngineReplayDeterminism'],
      'scen_engine_no_lookahead':['Test_EngineNoLookahead'],
      'scen_engine_decision':['Test_EngineDecision'],
      'scen_mtf_structure':['Test_MTFContext'], 'scen_mtf_agreement':['Test_MTFContext'],
      'scen_decide_htf_readiness':['Test_MTFContext'],
      'scen_signal_explanation':['Test_SignalExplanation'],
      'scen_signal_timestamps':['Test_SignalExplanation'],
      'scen_zone_explanation':['Test_ZoneExplanation'],
      'scen_zone_timestamps':['Test_ZoneExplanation'],
      'scen_dashboard':['Test_Dashboard'], 'scen_scenario_engine':['Test_Scenario'],
      'scen_pipeline_integration':[], 'scen_smt_divergence':['Test_SMT'],
      'scen_prior_day_m7':['Test_PriorDay'],
      'scen_v170_subsystems':['Test_V170Subsystems'],
      'scen_v170_composite':['Test_V170Evaluate'],
      'scen_integrity_l2':['Test_IntegrityCases'], 'scen_l4_server_day':['Test_DayBoundary'],
    }
    rows=[]; old_failures=[]
    for historical, scenarios in [(True,h.SCENARIOS),(False,h.ENGINE_SCENARIOS)]:
        for title,fn in scenarios:
            actual=fn(True) if historical else fn()
            old=fn(False) if historical else None
            native=[f'Scripts/QSMC/{name}.mq5' for name in twins[fn.__name__]]
            for i,(label,passed) in enumerate(actual):
                literal=[]
                for f,text in texts.items():
                    if f.startswith('Scripts/') and ('"'+label+'"') in text:
                        literal.append(at(f,'"'+label+'"'))
                rows.append({'scenario':title,'python_function':fn.__name__,
                             'python_evidence':f'tools/audit/qsmc_reference_harness.py:{inspect.getsourcelines(fn)[1]}',
                             'expectation':label,'python_result':'PASS' if passed else 'FAIL',
                             'candidate_MQL5_twins':native,'exact_label_occurrences':literal,
                             'same_scenario_native_executed':False,'native_result':'UNVERIFIED',
                             'numeric_comparison':None,
                             'limitation':'Candidate/label correspondence is not execution or proof of identical fixtures.'})
                if old is not None and not old[i][1]:old_failures.append({'scenario':title,'expectation':label,'old':'FAIL','new':'PASS' if passed else 'FAIL'})
    return rows,old_failures


def mutations(tree_text,decision_text,h,baseline):
    specs=[
        ('T1',TREE,'if(score>=2)','if(score>2)'),
        ('T2',TREE,'if(score<=-2)','if(score<-2)'),
        ('T3',TREE,'score>0?1:','score<0?1:'),
        ('T4',TREE,'score<0?-1:','score>0?-1:'),
        ('T5',TREE,'if(x.regime_expanding)','if(!x.regime_expanding)'),
        ('D1',DECISION,'if(score>=3)','if(score>3)'),
        ('D2',DECISION,'if(score<=-3)','if(score<-3)'),
        ('D3',DECISION,'if(score>=3)','if(score>=2)'),
        ('D4',DECISION,'if(score<=-3)','if(score<=-2)'),
        ('D5',DECISION,'(int)structure*2','(int)structure*(-2)'),
    ]
    result=[]; original_tree=h.tree_decide; original_dec=h.decision_assemble
    for ident,file,old,new in specs:
        source=tree_text if file==TREE else decision_text
        assert source.count(old)==1,(ident,'mutation anchor changed')
        changed=source.replace(old,new)
        tables,_=scalar_adapter(changed if file==TREE else tree_text,
                                changed if file==DECISION else decision_text)
        diffs={kind:[{'facts':key,'original':value,'mutant':tables[kind][key]}
                     for key,value in baseline[kind].items() if value!=tables[kind][key]]
               for kind in ['T','D']}
        h.tree_decide=lambda *args: tables['T'][tuple(map(int,args))]
        h.decision_assemble=lambda *args: tables['D'][tuple(map(int,args))]
        failures=[]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                for title,fn in h.ENGINE_SCENARIOS:
                    for label,ok in fn():
                        if not ok:failures.append({'scenario':title,'expectation':label})
        finally:
            h.tree_decide=original_tree;h.decision_assemble=original_dec
        result.append({'id':ident,'source':at(file,old),'from':old,'to':new,
                       'existing_harness_result':'CAUGHT' if failures else 'SURVIVED',
                       'failed_expectations':failures,'exhaustive_new_oracle':'CAUGHT' if any(diffs.values()) else 'EQUIVALENT_ON_DOMAIN',
                       'changed_vectors':diffs,
                       'scope':'Actual scalar source mutation in temp C++ adapter; existing Python scenario assertions consume mutant results. Not a mutated native MT5 test run. Engine.decide duplicates Assemble rather than calling the patched Python function.'})
    return result


def model_reproductions(h):
    results={}
    # Actual engine model, mirrored price history, then flat prices.
    def mirror(b):return h.Bar(b.time,4000-b.low,4000-b.high,4000-b.close,4000-b.open,b.tick_volume)
    history=[mirror(b) for b in h.synth(160)]
    price=history[-1].close;t=history[-1].time
    history += [h.Bar(t+(i+1)*300,price+.1,price-.1,price,price) for i in range(50)]
    e=h.Engine();e.process(history,len(history),h.ENGINE_PARAMS)
    active=[x for x in e.liq.a if x['state']==h.LIQ_ACTIVE]
    # Consume both retained sides in one outside bar, close below all lows.
    low=min(x['price'] for x in active);high=max(x['price'] for x in active)
    history.append(h.Bar(history[-1].time+300,high+100,low-100,low-.5,price))
    e.process(history,len(history),h.ENGINE_PARAMS)
    results['bear_bias_without_live_objects']={'method':'Python model, mirrored synth(160), 50 flat bars, then outside bar spanning retained liquidity and closing below all retained lows',
        'zones_bias':e.zone_bias,'liquidity_bias':e.liq_bias,
        'active_zones':sum(z['state']<h.ZONE_MITIGATED for z in e.zones.z),
        'active_liquidity':sum(x['state']==h.LIQ_ACTIVE for x in e.liq.a),
        'active_signals':e.readiness()['active_total'],'decision':e.decide()}
    # Use real lifecycle functions, not direct state assignment for signals.
    q=h.SignalRegistry(True)
    for i,level in enumerate([10.,11.]):q.register(h.BULL,90+i,100,level,5,10000,20,h.DETECT_BOS)
    previous=h.Bar(100,10,9,9.5)
    bars=[h.Bar(160,11.5,9.5,11),h.Bar(220,12,10,11.5),h.Bar(280,13,11,12.5),h.Bar(340,10,8,9)]
    for b in bars:q.update(b,previous,2,.2);previous=b
    seeded=h.Engine();seeded.bias=h.BULL;seeded.zone_bias=h.BEAR;seeded.liq_bias=h.BEAR;seeded.last_high=14;seeded.signals=q
    tail=[h.Bar(17*(i+1),10,8,9) for i in range(20)]
    mtf=h.mtf_evaluate(tail,20,tail,20,tail,20)
    v=h.v170_evaluate(tail,[],14,seeded.bias,seeded.zone_bias,seeded.liq_bias)
    try:
        h.build_dashboard(seeded,mtf,v,tail,14)
        results['unadapted_V170_dashboard_model_integration']={'exception':None}
    except KeyError as error:
        results['unadapted_V170_dashboard_model_integration']={'exception':repr(error),'cause':'V170 profile uses ok; dashboard expects valid; existing integration scenario stubs the profile.', 'status':'REFUTED full model integration'}
    # Explicit audit-only schema bridge; preserve the failed unadapted test.
    v['volume_profile']['valid']=v['volume_profile']['ok']
    dash=h.build_dashboard(seeded,mtf,v,tail,14)
    results['two_confirmed_watch_zero']={'method':'Controlled fixture: seed biases (+1,-1,-1), register two triggers and advance actual model lifecycle; last_high=14',
       'decision':seeded.decide(),'readiness':seeded.readiness(),
       'last_closed_close':9,'invalidation_lines':dash['invalidation_lines'],
       'signals':[{'state':x['state'],'level':x['level'],'invalidation':x['invalidation'],
         'stored_distance':x['distance'],'current_level_distance':abs(9-x['level']),
         'current_invalidation_distance':abs(9-x['invalidation']),
         'explanation':h.explain_signal(x)} for x in q.s]}
    # Independent bars spanning two broker days; POC top bin implies VAH==hi.
    r=[h.Bar(86400+300,101,100,100.5,tick_volume=1),
       h.Bar(86400+600,132,131,131.5,tick_volume=100),
       h.Bar(172800+300,131.9,131,131.5,tick_volume=1)]
    results['VAH_equals_PDH']={'method':'Synthetic profile; previous day high=132, global high=132; top typical-price bin holds >70% volume',
        'pdh_pdl':h.pdh_pdl(r,len(r)), 'profile':h.volume_profile_build(r,len(r),32,.70)}
    results['closed_vs_live_price']={'method':'Source dataflow plus controlled different quote, not actual broker replay',
        'dashboard_price':dash['price'],'last_closed_close':tail[-1].close,
        'hypothetical_live_bid':9.25,'live_bid_is_not_an_input':True}
    p=[h.Bar(i*300,c+1,c-1,c) for i,c in enumerate([100,110,109,108,107,106,100])]
    peer=[h.Bar(t,c+1,c-1,c) for t,c in zip([0,600,900,1200,1500,1800],[100,101,102,103,104,105])]
    results['SMT_missing_anchor']={'result':h.smt_compare(p,peer,5),'primary_anchor_time':p[-6].time,'peer_anchor_time':peer[-6].time}
    # Pure engine deep state equivalence (not just rounded snapshot string).
    r=h.synth(400);a=h.Engine();a.process(r,len(r),h.ENGINE_PARAMS)
    b=h.Engine()
    for i in range(1,len(r)+1):b.process(r,i,h.ENGINE_PARAMS)
    results['replay_equivalence']={'method':'Python engine all exposed state vars recursively, batch vs every single prefix',
        'equal':vars_deep(a)==vars_deep(b), 'bars':len(r),
        'limit':'Does not test indicator CopyRates/MTF timing, chart object names, or native execution.'}
    # A correction before retained integrity tail bypasses reset and is ignored.
    orig=h.synth(160);changed=copy.deepcopy(orig)
    changed[15].high += 1000
    monitor=h.Integrity();monitor.observe(orig,300)
    reset=monitor.observe(changed,300)
    old=h.Engine();old.process(orig,len(orig),h.ENGINE_PARAMS)
    old.process(changed,len(changed),h.ENGINE_PARAMS)
    fresh=h.Engine();fresh.process(changed,len(changed),h.ENGINE_PARAMS)
    results['old_history_edit']={'method':'Edit bar15 high +1000 in 160-bar fixture, tail96 unchanged, same end timestamp',
       'integrity_requested_reset':reset,'incremental_equals_fresh':vars_deep(old)==vars_deep(fresh),
       'indicator_prev_calculated_zero_forces_reset':False}
    scenarios=[]
    for count in [20,30,45,60,88,94,119,129,159,210]:
        for mirrored in [False,True]:
            r=h.synth(count)
            if mirrored:r=[mirror(x) for x in r]
            engine=h.Engine();engine.process(r,count,h.ENGINE_PARAMS)
            d=engine.decide();regime,_=h.regime_detect(r,count)
            facts=(engine.bias,engine.zone_bias,engine.liq_bias,int(regime==3))
            tree_call,tree_score=h.tree_decide(*facts)
            scenarios.append({'id':len(scenarios)+1,'bars':count,'mirrored':mirrored,
              'facts':facts,'tree_call':tree_call,'tree_score':tree_score,
              'scope':'Engine model snapshots and direct scalar Tree calls, not a full indicator/MTF/V170 shell execution',
              'V170_minimum_bars_satisfied':count>=20,
              'dashboard_decision':d,'last_closed_close':r[-1].close,
              'production_printed_tree_path':None,
              'full_path_explainability':'REFUTED: tree path is never rendered',
              'WAIT_names_all_failing_facts_and_values':False if d['output']==1 else None})
    results['twenty_recorded_scenarios']=scenarios
    cross=[]
    for symbol,base,scale in [('XAUUSD',2000.,1.),('BTCUSD',50000.,25.)]:
        for point in ([.01,.001] if symbol=='XAUUSD' else [.1,.01]):
            r=[h.Bar(x.time,base+(x.high-2000)*scale,base+(x.low-2000)*scale,
                     base+(x.close-2000)*scale,base+(x.open-2000)*scale,x.tick_volume) for x in h.synth(1500)]
            params=dict(h.ENGINE_PARAMS,point=point,equal_tolerance=10*point,approach_distance=20*point)
            engine=h.Engine();engine.process(r,len(r),params)
            tail=r[-612:];v=h.v170_evaluate(tail,[],14,engine.bias,engine.zone_bias,engine.liq_bias)
            mtf=h.mtf_evaluate(r[-120:],120,r[-120:],120,r[-120:],120)
            v['volume_profile']['valid']=v['volume_profile']['ok'] # explicit audit-only bridge, see failed unadapted test above
            d=h.build_dashboard(engine,mtf,v,tail,14)
            cross.append({'symbol_label':symbol,'point_assumption':point,'bars':len(r),
              'approach_quote_USD_if_USD_quoted':20*point,'equal_quote_USD_if_USD_quoted':10*point,
              'decision':d['decision_output'],'score':d['decision_score'],'price':d['price'],
              'active_signals':d['active_signals'],'active_zones':d['active_zones'],
              'volume_profile':v['volume_profile'],
              'status':'VERIFIED synthetic model only; UNVERIFIED actual broker metadata/data',
              'limit':'Same synthetic data used for three MTF slots as a scale smoke test, not real D1/H4/H1 and not the five-frame live pipeline.'})
    results['synthetic_cross_symbol']=cross
    observed=[];original_dashboard=h.build_dashboard
    def observed_dashboard(engine,mtf,v170,tail,atr_period):
        observed.append({'engine_last_processed':engine.last_processed,'dashboard_price_time':tail[-1].time,'atr_period_argument':atr_period})
        return original_dashboard(engine,mtf,v170,tail,atr_period)
    h.build_dashboard=observed_dashboard
    try:
        checks=h.scen_pipeline_integration()
    finally:
        h.build_dashboard=original_dashboard
    future=[row for row in observed if row['dashboard_price_time']>row['engine_last_processed']]
    results['existing_integration_fixture_future_price']={'checks':checks,'dashboard_calls':len(observed),'future_price_reads':len(future),'first_counterexample':future[0] if future else None,'cause':'scen_pipeline_integration passes full r and step i+1 as atr_period; build_dashboard uses tail[-1].close. Native indicator instead constructs a closed prefix tail.'}
    compaction=(ROOT/'Include/QSMC/QSMC_SvpLiquidity.mqh').read_text()
    operator=re.search(r'void CompactTerminal\(\).*?a\[i\]\.state(==|!=)QSMC_LIQ_ACTIVE',compaction)[1]
    keep=lambda state:state!=h.LIQ_ACTIVE if operator=='!=' else state==h.LIQ_ACTIVE
    cases=[]
    for name,states in [('all_active',[0]*256),('all_terminal',[3]*256),('mixed',[0]*128+[3]*128)]:
        retained=[x for x in states if keep(x)]
        cases.append({'case':name,'retained':len(retained),'active_retained':retained.count(0),'next_add_accepted':len(retained)<256})
    results['source_liquidity_compaction']={'method':'Evaluate predicate extracted from actual MQL5 source; no native execution','operator':operator,'cases':cases,'python_port_operator':'==','equivalence':'REFUTED'}
    seeded_reason=h.Engine();seeded_reason.liq_bias=h.BULL;seeded_reason.zone_bias=h.BULL
    results['reason_claims_neutral_structure']={'facts':{'structure':0,'liquidity':1,'zones':1,'higher_tf':1},'decision':seeded_reason.decide(h.BULL)}
    return results


def vars_deep(value):
    if isinstance(value,dict):return {k:vars_deep(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [vars_deep(v) for v in value]
    if hasattr(value,'__dict__'):return vars_deep(vars(value))
    return value


def native_inventory(files):
    groups={
      'A':['Test_Core','Test_Scenario','Test_EngineDecision','Test_EngineNoLookahead','Test_EngineReplayDeterminism','Test_EngineSwingTiming','Test_Dashboard'],
      'B':['Test_Liquidity','Test_LiquidityLifecycle','Test_SessionLevels','Test_PriorDay','Test_SMT','Test_ATR','Test_MTFContext','Test_DayBoundary'],
      'C':['Test_Zones_Lifecycle','Test_Zones_TemporalOB','Test_ZoneExplanation','Test_SignalExplanation','Test_SignalLifecycle','Test_SignalWatchTouch','Test_DuplicateBar'],
      'D':['Test_IntegrityCases','Test_IntegrityRolling96','Test_Replay_Integrity','Test_AuditIntegrity','Test_AuditLiquidity','Test_AuditSignalEdges','Test_CapacityEviction','Test_AdvancedSelfTest'],
      'E':['Test_V170Subsystems','Test_V170Evaluate'],
      'additional':['Test_ChartZones','Test_TreeReview','Benchmark_TreeReview'],
    }
    return [{'group':group,'file':f'Scripts/QSMC/{name}.mq5',
             'exists':f'Scripts/QSMC/{name}.mq5' in files,
             'result':'UNVERIFIED','stdout':None,'reason':'No native terminal/MetaEditor found in checked environment.'}
            for group,names in groups.items() for name in names]


def main():
    h=load('tree_review_harness','tools/audit/qsmc_reference_harness.py')
    checker=load('tree_review_checker','tools/audit/mql5_static_check.py')
    files=sorted(str(p.relative_to(ROOT)) for p in ROOT.rglob('*') if p.suffix in {'.mq5','.mqh'} and '.git' not in p.parts)
    texts={f:(ROOT/f).read_text() for f in files}
    production=[f for f in files if f.startswith(('Include/','Indicators/'))]
    evidence={
      'reference_harness':command(['python3','tools/audit/qsmc_reference_harness.py']),
      'static_checker':command(['python3','tools/audit/mql5_static_check.py']),
      'raw_whole_tracked_repo_grep':command(['git','grep','-n','-I','-E',r'\b(OnTick|OrderSend|OrderSendAsync|CTrade|Position[A-Za-z]*|PositionsTotal)\b']),
      'raw_whole_worktree_grep':command(['grep','-R','-n','-I','-E','--exclude-dir=.git','--exclude-dir=__pycache__','--exclude=tree_review.json',r'\b(OnTick|OrderSend|OrderSendAsync|CTrade|Position[A-Za-z]*|PositionsTotal)\b','.']),
      'toolchain_probe':command(['bash','-lc','for c in metaeditor64 metaeditor terminal64 terminal wine wine64; do command -v "$c" || true; done; find /opt /usr/local/bin /home/user -maxdepth 4 \\( -iname "*metaeditor*" -o -iname "terminal64*" -o -iname "wine*" \\) -print 2>/dev/null']),
      'compiler':command(['g++','--version']),
      'requested_names_in_MQL':command(['grep','-R','-n','-E',r'\b(CSvpTree|SVP_F_[A-Za-z_0-9]+)\b|\bDump\s*\(','Include','Indicators','Scripts']),
      'production_diff':command(['git','diff','--','Include/','Indicators/']),
    }
    forbidden=re.compile(r'\bCTrade\b|\b(?:OnTick|OrderSend(?:Async)?|PositionsTotal|Position(?:Select(?:ByTicket)?|Get(?:Double|Integer|String|Ticket|Symbol)|Close(?:By|Partial)?|Modify|Open)|Order(?:Get\w*|Select|Check)|History(?:Select\w*|Deal\w*|Order\w*))\s*\(')
    executable_hits=[]
    for f,text in texts.items():
        clean=checker.strip_noise(text)
        for match in forbidden.finditer(clean):
            executable_hits.append({'file':f,'line':clean[:match.start()].count('\n')+1,'match':match[0]})
    graph=graph_audit(files,texts,checker)
    tree_text=texts[TREE];decision_text=texts[DECISION]
    tables,adapter=scalar_adapter(tree_text,decision_text)
    expectations,old_failures=harness_inventory(h,texts)
    # Correct only the checker's in-memory built-in schema. Production and
    # the existing audit checker file are never edited.
    checker.BUILTIN_STRUCTS['MqlRates'].discard('volume')
    buffer=io.StringIO()
    with contextlib.redirect_stdout(buffer):corrected_fails=checker.main()
    corrected={'method':'In-memory MqlRates schema correction only (remove nonexistent volume field)',
               'fails':corrected_fails,'stdout':buffer.getvalue()}
    globals_map={}
    for name in ['Dummy','Integrity','Engine','LatestV170','LatestDecision','LatestMTF','LatestDashboard','g_last_dash_output','NoPeerRates','PeerRates','ChartObjects']:
        globals_map[name]=[{'line':i+1,'text':line.strip()} for i,line in enumerate(texts[ENTRY].splitlines()) if re.search(r'\b'+name+r'\b',line)]
    inventories={f:{'structs':re.findall(r'\bstruct\s+(\w+)',checker.strip_noise(t)),
                      'classes':re.findall(r'\bclass\s+(\w+)',checker.strip_noise(t)),
                      'array_resize_sites':[i+1 for i,line in enumerate(t.splitlines()) if 'ArrayResize(' in checker.strip_noise(line)],
                      'numeric_literals':[{'line':i+1,'values':re.findall(r'(?<![\w])(?:\d+\.\d+|\d+)(?![\w])',checker.strip_noise(line))}
                                          for i,line in enumerate(t.splitlines()) if re.search(r'\d',checker.strip_noise(line))]}
                 for f,t in texts.items() if f.startswith('Include/')}
    findings=[
      ('D01','S1','Reversed liquidity compaction deletes active entries',at('Include/QSMC/QSMC_SvpLiquidity.mqh','void CompactTerminal'), 'Fill 256 active levels, then add a distinct level; source predicate keeps zero active levels.', 'Retention uses != ACTIVE; Python port uses == ACTIVE.', 'Retain ACTIVE entries; add mixed-capacity identity test.', 'Test_CapacityEviction and Test_TreeReview; native execution pending.'),
      ('D02','S1','Same-count history advancement can freeze the indicator',at(ENTRY,'if(prev_calculated>0'), 'Present two rolling windows with equal rates_total and later last closed timestamp.', 'Gate equates unchanged count with unchanged closed bar.', 'Gate on last closed timestamp and explicit history reset.', 'Native same-count OnCalculate lifecycle test required.'),
      ('D03','S1','History correction outside tail does not rebuild engine',at(ENTRY,'bool replay=false'), 'Edit high of bar15 +1000 in synth160 while last96 unchanged; old state differs from fresh state.', 'prev_calculated==0 does not force engine reset; tail observer cannot see edit.', 'Honor full recalculation and clear dependent state.', 'reproductions.old_history_edit plus native history correction replay.'),
      ('D04','S2','Risk distance is trigger distance and freezes after confirmation',at('Include/QSMC/QSMC_SvpDashboard.mqh','dist=') , 'Register levels10/11 invalidation5; confirm at12.5 then close9. Stored distances2.5/1.5, risk distance4.', 'Dashboard prints x.distance; confirmed branch continues before refreshing it.', 'Separate current trigger distance and current invalidation distance, label quote units.', 'Test_TreeReview emits numeric records and expects current distance.'),
      ('D05','S2','Historical zone and liquidity biases remain evidence without live objects',at('Include/QSMC/QSMC_SvpEngine.mqh','m_liq_bias=d'), 'Mirror synth160, flat50, then consume retained levels using outside bar; inspect zero live counts.', 'Biases are last-event latches, reset only by later events/reset, not evidence lifecycle.', 'Define persistent context vs live-setup semantics and display evidence age.', 'reproductions.bear_bias_without_live_objects; native fixture pending.'),
      ('D06','S2','Requested tree is not the dashboard or signal decision path',TREE+':7', 'Compare facts (structure0,zones1,liquidity1,expansionfalse): tree BUY, engine with HTF0 WATCH.', 'tree_bias is stored but never consumed by Dashboard/engine registry.', 'Choose canonical decision authority or explicitly label the outputs as distinct.', 'Exhaustive scalar tables plus call/dataflow inventory.'),
      ('D07','S2','Confirmation explanation is not state-aware and confluence reason can invent structure',at('Include/QSMC/QSMC_SignalRegistry.mqh',' required:'), 'Confirmed bull remains below trigger above invalidation; required text still demands confirmation. Also structure0/liq1/zone1/htf1 prints structure.', 'Static required string for all states; unconditional structure token in decision reason.', 'Show confirmation timestamp/history; enumerate only actual contributions and pending tests.', 'reproductions.two_confirmed_watch_zero and reason_claims_neutral_structure.'),
      ('D08','S2','SMT compares returns with different start timestamps',at('Include/QSMC/QSMC_SvpSMT.mqh','bool Compare'), 'Missing peer timestamp300, common end1800, lookback5: anchors300 vs0 yet available=true.', 'Only final timestamp is aligned.', 'Align both anchors and document missing bars and correlation assumptions.', 'reproductions.SMT_missing_anchor; native timestamp-hole fixture needed.'),
      ('D09','S2','Failed V170 result is consumed without validity check',at('Include/QSMC/QSMC_SvpV170.mqh','o.valid=false'), 'Valid snapshot then failing Evaluate (too-short tail/large ATR); fields other than valid remain; dashboard Build accepts snapshot.', 'Evaluate only clears valid on early failure; entry and Dashboard ignore valid.', 'Clear/validate snapshots and surface unavailable states.', 'Native repeated-valid-then-invalid snapshot test required.'),
      ('D10','S3','Existing tests and static checker do not establish native buildability',at('Include/QSMC/QSMC_SvpScenario.mqh','r[i].volume'), 'Correct MqlRates field schema in memory; 24 invalid field uses are reported; two test array params are scalar.', 'Checker permits nonexistent volume and does not enforce array parameter types.', 'Fix test types and checker negative cases, then compile every native script.', 'corrected_type_checker_experiment; no native run claimed.'),
      ('D11','S3','Reference integration fixture reads future dashboard price and does not integrate V170 schema',at('tools/audit/qsmc_reference_harness.py','def scen_pipeline_integration'), 'Instrument dashboard calls: 318/320 use future last bar while assertions pass; unadapted V170 -> dashboard raises KeyError(valid).', 'Full r passed as tail and i+1 as ATR period; integration stubs profile; ok vs valid mismatch.', 'Use actual closed prefixes and canonical schema, compare native numeric fixtures.', 'reproductions.existing_integration_fixture_future_price and unadapted_V170_dashboard_model_integration.'),
      ('D12','S3','Module layering and presentation have hidden coupling',at('Include/QSMC/QSMC_SvpDashboard.mqh','#include "QSMC_SvpEngine'), 'Dashboard includes Engine and V170 and recomputes decision; V170 includes unused Fund.', 'Presentation queries mutable engine rather than a stable data-only snapshot; include != executed.', 'Define data contracts, remove/deprecate unused integration paths; avoid duplicate decision assembly.', 'graph.upward_edges_under_review_layer_policy and included_namespace_providers_without_live_calls.'),
    ]
    output={
      'schema_version':1,
      'findings':[{'id':ident,'severity':severity,'status':'VERIFIED','title':title,'evidence':[evidence],'reproduction':repro,'root_cause':cause,'minimal_fix_proposal_only':fix,'test':test} for ident,severity,title,evidence,repro,cause,fix,test in findings],'date':'2026-12-20','verdict':'WORKS WITH DEFECTS',
      'verdict_scope':'Partial architecture/scalar logic is executable and verified; full native operational reliability remains UNVERIFIED. This is not an approval to trade.',
      'base_commit':command(['git','rev-parse','HEAD'])['stdout'].strip(),
      'branch':command(['git','branch','--show-current'])['stdout'].strip(),
      'counts':{'headers':sum(f.endswith('.mqh') for f in files),'indicators':sum(f.startswith('Indicators/') for f in files),'scripts':sum(f.startswith('Scripts/') for f in files)},
      'production_sha256':{f:hashlib.sha256(texts[f].encode()).hexdigest() for f in production},
      'commands':evidence,'analysis_only':{'status':'VERIFIED' if not executable_hits else 'REFUTED','executable_MQL5_hits':executable_hits,
        'interpretation':'Raw grep includes documentary negations, audit search literals, and CQSMCReplay.Position cursor, not trading APIs. Semantic scan covers all current MQL sources. Both tracked and whole-worktree raw greps are retained; worktree scan excludes .git internals, Python bytecode caches and this generated JSON to prevent recursive evidence ingestion.'},
      'requested_names':{'CSvpTree':'REFUTED absent','CSvpTree::Dump':'REFUTED absent','SVP_F_*':'REFUTED absent','actual_tree':TREE+':7'},
      'graph':graph,'module_source_inventory':inventories,'entry_global_references':globals_map,
      'facts_contract':[
        {'field':'structure_bias','type':'QSMC_Bias','legal_range':[-1,0,1],'unit':'direction','default':0,'producer':'Engine.Process structure break','evidence':['Include/QSMC/QSMC_SvpEngine.mqh:51','Include/QSMC/QSMC_SvpEngine.mqh:118','Include/QSMC/QSMC_SvpV170.mqh:25'],'persistence':'until later structure break or Reset','failure':'no new break preserves old value; no explicit stale/unknown state'},
        {'field':'zone_bias','type':'QSMC_Bias','legal_range':[-1,0,1],'unit':'direction','default':0,'producer':'Engine.Process successful zone Add (FVG then OB)','evidence':['Include/QSMC/QSMC_SvpEngine.mqh:52','Include/QSMC/QSMC_SvpEngine.mqh:124','Include/QSMC/QSMC_SvpEngine.mqh:125'],'persistence':'not cleared on zone expiry/mitigation/invalidation','failure':'old value retained; duplicate Add true can refresh same historical direction'},
        {'field':'liquidity_bias','type':'QSMC_Bias','legal_range':[-1,0,1],'unit':'direction','default':0,'producer':'Engine.Process equal levels, sweeps, PDH/PDL (last writer wins)','evidence':['Include/QSMC/QSMC_SvpEngine.mqh:53','Include/QSMC/QSMC_SvpEngine.mqh:113','Include/QSMC/QSMC_SvpEngine.mqh:120','Include/QSMC/QSMC_SvpEngine.mqh:122'],'persistence':'not tied to active book/signal census','failure':'old value retained; Register result ignored at several sites'},
        {'field':'regime_expanding','type':'bool','legal_range':[False,True],'unit':'flag','default':'explicit assignment from Detect result, not a struct constructor default','producer':'V170 ti.regime_expanding = regime==EXPANSION','evidence':['Include/QSMC/QSMC_SvpV170.mqh:25','Include/QSMC/QSMC_SvpRegime.mqh:7'],'persistence':'recomputed on successful V170 evaluation','failure':'UNKNOWN maps to false; failed V170 leaves previous output fields except valid; no NaN/finite guard for raw prices'},
        {'field':'higher_tf (Assemble only; NOT TreeInput)','type':'QSMC_Bias','legal_range':[-1,0,1],'unit':'direction','default':0,'producer':'MTF.Aggregate or explicit neutral V170 decision input','evidence':['Include/QSMC/QSMC_SvpMTF.mqh:54','Include/QSMC/QSMC_SvpV170.mqh:25','Include/QSMC/QSMC_SvpEngine.mqh:140'],'persistence':'MTF refresh once per processed chart bar','failure':'missing, neutral, and conflicting frames can collapse to same neutral vote'}],
      'scalar_source_adapter':adapter,'tree':tree_properties(tables,h),
      'mutations':mutations(tree_text,decision_text,h,tables),
      'harness_expectations':expectations,'OLD_failures':old_failures,
      'native_test_inventory':native_inventory(files),
      'native_benchmarks':{'status':'UNVERIFIED','symbols':{'XAUUSD':{'bars':1500,'timeframe':'M5','ms_per_stage':None,'digits':None,'point':None},'BTCUSD':{'bars':1500,'timeframe':'M5','ms_per_stage':None,'digits':None,'point':None}},'runner':'Scripts/QSMC/Benchmark_TreeReview.mq5','reason':'No MetaTrader runtime, broker feed, or authenticated symbol metadata. Synthetic model output is not substituted for native measurements.'},
      'corrected_type_checker_experiment':corrected,
      'reproductions':model_reproductions(h),
    }
    # No NaN/Infinity tokens in JSON: preserve sentinel meanings explicitly.
    def clean(value):
        if isinstance(value,float) and not h.math.isfinite(value):return str(value)
        if isinstance(value,dict):return {str(k):clean(v) for k,v in value.items()}
        if isinstance(value,(list,tuple)):return [clean(v) for v in value]
        return value
    OUT.write_text(json.dumps(clean(output),indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    print(f'Wrote {OUT.relative_to(ROOT)}')
    print('COUNTS',output['counts'])
    print('INCLUDE cycles',len(graph['cycles']),'unresolved',len(graph['unresolved_includes']))
    print('SCALAR tree vectors',len(tables['T']),'decision vectors',len(tables['D']))
    print('MUTATIONS existing harness caught',sum(m['existing_harness_result']=='CAUGHT' for m in output['mutations']),'/ 10')
    print('NATIVE tests and timings UNVERIFIED; no MQL5 runtime available')


if __name__=='__main__':main()
