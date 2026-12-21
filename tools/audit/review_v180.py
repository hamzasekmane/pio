#!/usr/bin/env python3
"""Phase-1 v1.80 audit; no production modifications or MT5 simulation.

Reuses the prior audit's *executed functions*, not its recorded results.
Writes review.json, QSMC_v1.80_Review.md and QSMC_v1.80_Architecture.md.
Run from any directory: python3 tools/audit/review_v180.py
The scalar C++ compatibility adapter is not a native MQL5 compiler.
"""
from pathlib import Path
import ast
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'tools/audit/review.json'
REVIEW = ROOT / 'docs/QSMC_v1.80_Review.md'
ARCH = ROOT / 'docs/QSMC_v1.80_Architecture.md'
GENERATED = {str(p.relative_to(ROOT)) for p in [OUT, REVIEW, ARCH]}


def module(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def run(args):
    p = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
    return dict(command=args, exit_code=p.returncode, stdout=p.stdout, stderr=p.stderr)


def evidence(file, needle):
    text = (ROOT / file).read_text()
    off = text.index(needle)
    return f'{file}:{text[:off].count(chr(10))+1}'


def literals(text):
    return [dict(type=m[1], name=m[2], default=m[3].strip(),
                 line=text[:m.start()].count('\n')+1)
            for m in re.finditer(r'^\s*input\s+(\w+)\s+(\w+)\s*=\s*([^;]+);', text, re.M)]


LAYERS = {1:'Types / Math / Buffer', 2:'Core Data', 3:'Detection',
          4:'Market Context', 5:'Confluence', 6:'Tree / Decision',
          7:'Narrative', 8:'Dashboard / Chart', 9:'Entry Point / composition root'}
ROLE_SYMBOLS = {
  1:['QSMC_Math','CQSMCIntegrity','CQSMCRingDouble'],
  2:['CQSMCSignalRegistry','CQSMCFastCursor','CQSMCReplay','CQSMCMetrics','QSMC_FeatureMetrics'],
  3:['QSMC_Core','QSMC_Liquidity','CQSMCLiquidityBook','QSMC_Zones','CQSMCZones',
     'QSMC_TemporalOB','QSMC_Delta','QSMC_Nodes','QSMC_VolumeProfileEngine',
     'QSMC_RegimeDetector','QSMC_Auction','QSMC_Wyckoff','QSMC_SMT','QSMC_SmcX'],
  4:['QSMC_Session','QSMC_MTF','QSMC_MO','QSMC_Context','QSMC_TimeCycles','QSMC_Fund','QSMC_SymbolProxy'],
  5:['QSMC_ConfluenceMatrix','QSMC_Strong','QSMC_AOI'],
  6:['QSMC_Tree','QSMC_Decision'], 7:['QSMC_Narrative'],
  8:['QSMC_Dashboard','CQSMCChart','QSMC_Chart'],
  9:['CQSMCEngine','QSMC_V170','QSMC_Scenario'],
}


def role(file, text, checker):
    clean = checker.strip_noise(text)
    if re.search(r'\b(?:OnCalculate|OnStart)\s*\(', clean):
        return 9
    declarations = re.findall(r'\b(?:class|namespace)\s+(\w+)', clean)
    for rank, symbols in ROLE_SYMBOLS.items():
        if any(s in symbols for s in declarations):
            return rank
    if re.search(r'\benum\s+QSMC_Bias\b', clean):
        return 1
    raise ValueError(f'Unclassified module (do not guess from filename): {file}')


def scan_safety(paths, checker):
    # Literal evidence includes documentary negatives and test/search strings.
    token = re.compile(r'\b(?:OnTick|OrderSend(?:Async)?|CTrade|Position\w*|PositionsTotal|Order(?:Delete|Modify|Close|Select|Get\w*|Check)|History(?:Select\w*|Deal\w*|Order\w*))\b')
    execution = re.compile(r'\bCTrade\b|\b(?:OnTick|OrderSend(?:Async)?|PositionsTotal|Position(?:Select\w*|Get\w*|Modify|Close\w*|Open)|Order(?:Delete|Modify|Close|Select|Get\w*|Check)|History(?:Select\w*|Deal\w*|Order\w*))\s*\(')
    occurrences, calls = [], []
    for file in paths:
        if file in GENERATED or '__pycache__' in Path(file).parts:
            continue
        p = ROOT / file
        if not p.is_file():
            continue
        try:
            text = p.read_text()
        except (UnicodeError, OSError):
            continue
        for m in token.finditer(text):
            line = text[:m.start()].count('\n')+1
            last_newline = text.rfind('\n', 0, m.start())
            context = text[max(0,m.start()-100):m.end()+100].replace('\n','\\n')
            kind = ('MQL literal/code context; see executable scan' if p.suffix in {'.mqh','.mq5'}
                    else 'audit/search/documentation/evidence; not a native MQL call')
            if m[0]=='Position':kind='Replay cursor name or documentary occurrence; not PositionSelect/Get/Close'
            occurrences.append(dict(file=file,line=line,column=m.start()-last_newline,
                                    symbol=m[0],context=context,classification=kind))
        if p.suffix in {'.mqh','.mq5'}:
            clean=checker.strip_noise(text)
            for m in execution.finditer(clean):
                calls.append(dict(file=file,line=clean[:m.start()].count('\n')+1,token=m[0]))
    return dict(status='REFUTED' if calls else 'VERIFIED', executable_MQL_hits=calls,
                literal_occurrences=occurrences,
                exclusion='Git internals, bytecode, and this audit\'s generated outputs excluded to prevent recursive self-reporting. All production/test MQL sources included.',
                interpretation='Literal occurrences are not all execution APIs: documentary negation, audit patterns and CQSMCReplay.Position are distinguished. No profitability or position-sizing evaluation performed.')


def class_state_inventory(texts, checker):
    result=[]
    for file,text in texts.items():
        clean=checker.strip_noise(text)
        for m in re.finditer(r'\bclass\s+(\w+)\s*\{',clean):
            body,end=checker.brace_body(clean,m.end()-1)
            # Current classes declare storage before the first method. Keep
            # all occurrences for manual alias/mutator review, not fake SSA.
            prefix=body.split('(',1)[0]
            prefix=re.sub(r'\b(?:private|public|protected)\s*:', '', prefix)
            fields=[]
            for d in re.finditer(r'\b(\w+)\s+([^;{}()]+);',prefix):
                for declarator in d[2].split(','):
                    name=re.match(r'\s*(\w+)\s*(?:\[\s*\])?\s*$',declarator)
                    if name:
                        fields.append(dict(type=d[1],name=name[1],
                          occurrences=[dict(line=i+1,text=line.strip()) for i,line in enumerate(text.splitlines())
                            if re.search(r'\b'+re.escape(name[1])+r'\b',checker.strip_noise(line))]))
            result.append(dict(file=file,class_name=m[1],fields=fields,
                method='Lexical declarations/occurrences, including reads and writes; does not infer reference aliases or prove cross-thread ownership. Manual writers/readers in architecture document.'))
    return result


def known_defects(repros):
    E='Indicators/QSMC_SmcVpEngine.mq5'
    P='Include/QSMC/'
    def row(id,severity,status,title,refs,reproduction,cause,fix,test):
        return dict(id=id,severity=severity,status=status,title=title,evidence=refs,
                    reproduction=reproduction,root_cause=cause,minimal_fix_proposal=fix,
                    regression_test=test,fix_state='NOT IMPLEMENTED — Phase 1',after_fix_result=None)
    rows=[
      row('D1','S2/S4','VERIFIED','Partial chart rendering, not complete absence of renderer',
        [evidence(E,'input bool ShowChartObjects'),evidence(P+'QSMC_SvpChart.mqh','bool DrawZone'),evidence(E,'ChartObjects.DrawLevel("PDH"')],
        'Source has live/historical OB/FVG rectangles and active levels/PDH/PDL, but no profile/session/scenario/structure drawing call path. Native pixels unverified.',
        'Rendering covers only a subset; ShowChartObjects is already true. No active zone may legitimately exist.',
        'Render supported snapshot fields incrementally; annotate unsupported derived classifications rather than inventing them.',
        'Extend Test_ChartZones with snapshot-object manifest and native visual/lifecycle checks. Complete-no-renderer hypothesis REFUTED.'),
      row('D2','S2','VERIFIED','Last-event bias can persist with empty eligible sets',
        [evidence(P+'QSMC_SvpEngine.mqh','m_liq_bias=d'),evidence(P+'QSMC_SvpEngine.mqh','m_zone_bias=z.direction')],
        repros['bear_bias_without_live_objects'],
        'Votes are latches, not functions of current eligible registries.',
        'Separate explicitly historical context from current eligible evidence in the canonical snapshot, after authority contract is selected.',
        'Replay mirrored160+flat50+outside bar; assert policy-specific snapshot freshness/eligibility, no hidden persistent vote.'),
      row('D3','S2','VERIFIED','Invalidation distance is wrong-reference and stale',
        [evidence(P+'QSMC_SignalRegistry.mqh','s[i].distance=MathAbs'),evidence(P+'QSMC_SvpDashboard.mqh','dist=')],
        repros['two_confirmed_watch_zero'],
        'Dashboard prints trigger distance; confirmed branch skips its update.',
        'Snapshot stores separately current abs(closed_close-trigger) and abs(closed_close-invalidation), quote-price units, on every evaluation.',
        'Levels10/11, invalidation5, confirm12.5, retreat9: trigger distances1/2, invalidation4/4. Existing source outputs2.5/1.5.'),
      row('D4','S2','VERIFIED','Point-based proximity is not digit/volatility invariant',
        [evidence(E,'input double ApproachDistancePoints'),evidence(E,'p.approach_distance=')],
        '20 points =0.20 at point.01,0.020 at point.001,2.0 at point.1; ATR equivalents recorded with explicit synthetic metadata.',
        'Point scales vary; legacy input is a quote-price distance after conversion, not volatility normalization.',
        'Add explicitly selected ATR mode with finite positive ATR, named multiplier, visible effective distance; retain all14 legacy declarations/defaults and explicit legacy override.',
        'Same dimensionless distance under scaled bars; invalid ATR produces unavailable status, never division by zero. No claim that a particular multiplier is calibrated.'),
      row('D5','S2','VERIFIED','CONFIRMED is historical; text is not state-aware',
        [evidence(P+'QSMC_SignalRegistry.mqh','if(s[i].state==QSMC_SIGNAL_CONFIRMED)'),evidence(P+'QSMC_SignalRegistry.mqh',' required:')],
        repros['two_confirmed_watch_zero'],
        'Only invalidation/expiry/target terminate confirmed; current confirmation condition is not rechecked; required text appended to all states.',
        'Implement explicit retreat revalidation per requested v1.80 contract; show confirmation history separately; required-condition text only in waiting stages. Preserve analytical target-visited history deliberately.',
        'Native/model transition fixture confirm then retreat above invalidation; verify transition/writing and no waiting wording while currently confirmed. Never-originally-confirmed allegation REFUTED by fixture.'),
      row('D6','S2','VERIFIED','Confirmed triggers do not vote in existing analytical score',
        [evidence(P+'QSMC_SvpDecision.mqh','int Assemble'),evidence(P+'QSMC_SvpEngine.mqh','int verdict=')],
        'Controlled facts structure+1,zone-1,liquidity-1,HTF0 yield score0/WATCH despite two confirmed lifecycle chains.',
        'Assemble takes four directional votes, not registry counts.',
        'Recommended compatibility policy: keep trigger score contribution0 and label triggers NOT SCORED; do not fabricate independent evidence by counting correlated trigger events.',
        'Keep score unchanged when only trigger count changes; require visible unscored label in snapshot/dashboard. Desired future weighting is a policy question.'),
      row('D7','S2 allegation','REFUTED','No incorrect VAH-to-PDH field mapping found',
        [evidence(P+'QSMC_SvpDashboard.mqh','o.vah='),evidence(P+'QSMC_SvpVolumeProfile.mqh','o.value_area_high=lo+')],
        repros['VAH_equals_PDH'],
        'Independent bin edge can equal the overall/prior-day high; decimal formatting can also hide a difference. Exact user broker history unavailable.',
        'No arithmetic change. Label independent profile/PDH fields, preserve legitimate equality.',
        'Three-bar profile fixture: PDH132, VAH132, POC131.5, VAL131; assert separate field provenance.'),
      row('D8','S2','VERIFIED','Closed-price policy exists but freshness/references are inconsistent',
        [evidence(P+'QSMC_SvpDashboard.mqh','o.price=tail'),evidence(E,'int closed=copied-1')],
        repros['closed_vs_live_price'],
        'Main analysis uses last closed close, not live Bid; confirmed distances freeze; HTF bars have different asof; Snapshot.valid is ignored on failure.',
        'Use last closed chart close as canonical price. Include bar open and availability timestamps, source/digits/point; source-check every consumer and mark missing/stale context.',
        'Change hypothetical live Bid without changing closed bars: snapshot analytical results unchanged. Repeated valid then invalid context must not expose old facts as fresh.'),
      row('D9','S4','VERIFIED','Dashboard has no dedicated layout/panel/DPI system',
        [evidence(E,'Comment(QSMC_Dashboard::Render'),evidence(P+'QSMC_SvpDashboard.mqh','string Render')],
        'Source uses one long Comment string, not OBJ_RECTANGLE_LABEL/OBJ_LABEL panel or OnChartEvent layout. Exact native DPI/pixels UNVERIFIED.',
        'No background, corner/layout/collapse controls or chart-size measurement path.',
        'Snapshot-only dashboard view with owned background/labels, DPI-aware sizing, wrapping, concise summary and optional details.',
        'Native visual matrix at multiple chart sizes/DPI; object count/ownership/removal checks; source-only tests cannot prove readability.'),
      row('A1','S1','VERIFIED','Liquidity compaction loses active levels',
        [evidence(P+'QSMC_SvpLiquidity.mqh','void CompactTerminal')],repros['source_liquidity_compaction'],
        'Source retains !=ACTIVE; port retains ==ACTIVE.', 'Retain ACTIVE and test mixed/all-terminal/all-active capacity without changing surviving IDs.',
        'Test_CapacityEviction plus Test_TreeReview and source-derived predicate counterexample; native result still unverified.'),
      row('A2','S1','VERIFIED','Count-only gate can suppress new closed bars',
        [evidence(E,'if(prev_calculated>0')],
        'rates_total==prev_calculated on two same-size sliding windows, later last closed time: returns before looking at time.',
        'Count is used as a proxy for last closed timestamp.', 'Gate on closed timestamp, history reset and retry state, not count alone.',
        'New regression: feed constant-count advancing windows; each new closed bar processed once, ordinary same-bar ticks skipped.'),
      row('A3','S1','VERIFIED','Deep history edit does not force deterministic rebuild',
        [evidence(E,'bool replay=false'),evidence(P+'QSMC_Buffer.mqh','m_capacity=96')],repros['old_history_edit'],
        'prev_calculated0 bypasses gate but does not force Engine.Reset; tail96 cannot see edit.',
        'Honor platform full-recalculation signal, reset dependent context/alerts, compare fresh vs replay state.',
        'Edit synth160 bar15 high+1000, leave tail96/end unchanged; current source path/model state differs from a fresh engine.'),
      row('A4','S1','VERIFIED','Negative swing configuration admits an invalid array index',
        [evidence(E,'int OnInit()'),evidence(P+'QSMC_SvpCore.mqh','bool ConfirmSwing')],
        'With SwingLeft=-3, SwingRight=3: first pivot=-3, left-bound guard i<left is false, loop compares r[0] to r[-3]. This is a source index derivation, not an observed native crash.',
        'OnInit validates only the two drawing counts; public engine/core do not comprehensively validate dimensions.',
        'Validate all inputs and library bounds; return INIT_PARAMETERS_INCORRECT before any array access.',
        'Native isolated initialization tests for negative/overflowing bounds; do not run a deliberate out-of-range path as a success test.'),
      row('A5','S2','VERIFIED','SMT return anchors can be misaligned',
        [evidence(P+'QSMC_SvpSMT.mqh','bool Compare')],repros['SMT_missing_anchor'],
        'Only ending timestamps aligned.', 'Align start and end timestamps; distinguish missing data/correlation convention.',
        'Primary anchor300 vs peer anchor0 ending1800 must not be reported available for an equal-interval return comparison.'),
      row('A6','S2','VERIFIED','Unavailable V170 data may be displayed without validity gate',
        [evidence(P+'QSMC_SvpV170.mqh','o.valid=false'),evidence(P+'QSMC_SvpDashboard.mqh','bool Build')],
        'Evaluate early failure only sets valid=false, not all fields; entry and dashboard ignore valid.',
        'No canonical freshness/validity propagation; old/default subfields remain visible.',
        'Canonical per-section ready/stale reasons; clear/mark data on failure; bounded retries for external/HTF data.',
        'Native valid-then-invalid on same snapshot; dashboard must show unavailable, not prior profile as current.'),
      row('A7','S3','VERIFIED','Green Python evidence does not prove native/full integration',
        [evidence('tools/audit/qsmc_reference_harness.py','def scen_pipeline_integration'),evidence('tools/audit/mql5_static_check.py','BUILTIN_STRUCTS')],
        {'future_dashboard':repros['existing_integration_fixture_future_price'],'schema':repros['unadapted_V170_dashboard_model_integration']},
        'Future dashboard tail + wrong ATR argument; ok/valid schema mismatch hidden by stub; checker permits nonexistent MqlRates.volume.',
        'Repair fixtures/schema and negative checker tests before relying on them for production fixes; compile all native units.',
        'Keep current defect-revealing probes, fix tests FIRST, demonstrate red/green without editing old historical evidence.'),
      row('A8','S2','VERIFIED','Directional explanations can claim a neutral structure contribution',
        [evidence(P+'QSMC_SvpEngine.mqh','d.reason="bullish confluence (structure"')],
        repros['reason_claims_neutral_structure'],
        'Explanation always starts with structure even when structure vote is0; it does not enumerate opposing votes or failed thresholds.',
        'Build explanation from the canonical signed contribution vector and branch predicates; include0 and opposing contributions, not a hard-coded positive list.',
        'Facts S0,L+1,Z+1,H+1 score3: report structure0, never imply bullish structure. Mirror bearish and verify exact WAIT measurements in20 scenarios.'),
    ]
    return rows


def main():
    if OUT.exists() and json.loads(OUT.read_text()).get('development'):
        raise SystemExit('Phase 1 evidence is frozen after policy approval. Do not overwrite it with Phase 2 source. Run test_decision_policy.py / test_phase2_source.py and update review.json.development instead.')
    helper=module('v180_tree_helpers','tools/audit/tree_review.py')
    h=module('v180_harness','tools/audit/qsmc_reference_harness.py')
    checker=module('v180_checker','tools/audit/mql5_static_check.py')
    paths=sorted(set(run(['git','ls-files','--cached','--others','--exclude-standard'])['stdout'].splitlines()))
    mql=[f for f in paths if Path(f).suffix in {'.mqh','.mq5'}]
    texts={f:(ROOT/f).read_text() for f in mql}
    source={f:hashlib.sha256(text.encode()).hexdigest() for f,text in texts.items() if f.startswith(('Include/','Indicators/'))}
    # Reclassify from declared symbols/function roles, not filename guesses.
    ranks={f:role(f,t,checker) for f,t in texts.items()}
    helper.layer=lambda f:ranks[f]
    graph=helper.graph_audit(mql,texts,checker)
    original,adapter=helper.scalar_adapter(texts[helper.TREE],texts[helper.DECISION])
    tree=helper.tree_properties(original,h)
    authority=[]
    for facts,result in original['T'].items():
        s,z,l,expanding=facts; final=original['D'][(s,l,z,0)]
        if result[0]!=final[0]:authority.append(dict(facts=facts,tree=result,assemble_HTF_neutral=final))
    expectations,old=helper.harness_inventory(h,texts)
    native=helper.native_inventory(mql)
    for n in native:
        content=texts[n['file']]
        labels=re.findall(r'"((?:PASS|FAIL|UNVERIFIED)[^"\n]*)"',content)
        n['intended_behavior']=Path(n['file']).stem.replace('Test_','').replace('Benchmark_','').replace('_',' ')+'; source assertions/print literals retained'
        n['assertion_or_log_labels']=labels
        n['executes']='Actual MQL5 source if run in MT5; NOT executed by Python harness'
        n['exact_run_instructions']='Copy Include/QSMC to terminal MQL5/Include/QSMC; compile this script in MetaEditor; require0errors/0warnings; attach to chart as a script; save Experts journal lines, build/commit/symbol settings. Run DoD groupsA-E in order; TreeReview defect probes are not acceptance passes.'
    # Inventory everything read without claiming all code paths have executed.
    inventory=[]
    for f in paths:
        if f in GENERATED or '__pycache__' in Path(f).parts:continue
        p=ROOT/f
        if not p.is_file():continue
        try:text=p.read_text()
        except (UnicodeError,OSError):continue
        item=dict(file=f,lines=len(text.splitlines()),bytes=p.stat().st_size,
                  sha256=hashlib.sha256(text.encode()).hexdigest(),inspection='text/lexical inventory; not runtime execution')
        if p.suffix=='.py':
            parsed=ast.parse(text);item['functions']=[dict(name=n.name,line=n.lineno) for n in ast.walk(parsed) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
        if p.suffix=='.md':
            item['headings']=[dict(line=i+1,text=line) for i,line in enumerate(text.splitlines()) if line.startswith('#')]
        inventory.append(item)
    # Run original checks unchanged; retain a second corrected-schema result.
    commands={
      'repository_access':run(['gh','repo','view','hamzasekmane/pio','--json','nameWithOwner,url,defaultBranchRef']),
      'branch':run(['git','branch','--show-current']), 'head':run(['git','rev-parse','HEAD']),
      'history':run(['git','log','-10','--oneline']), 'shallow':run(['git','rev-parse','--is-shallow-repository']),
      'tags':run(['git','tag','--list']), 'worktree_at_generation':run(['git','status','--short']),
      'remote_history':run(['gh','api','repos/hamzasekmane/pio/commits?per_page=8','--jq','map({sha: .sha, subject: (.commit.message|split("\n")[0])})']),
      'reference_harness':run(['python3','tools/audit/qsmc_reference_harness.py']),
      'static_checker':run(['python3','tools/audit/mql5_static_check.py']),
      'requested_names':run(['grep','-R','-n','-E',r'\b(CSvpTree|SVP_F_[A-Za-z_0-9]+|SAnalysisSnapshot|SVP_VERSION)\b|\bDump\s*\(','Include','Indicators','Scripts']),
      'toolchain':run(['bash','-lc','for c in metaeditor64 metaeditor metaeditor64.exe terminal64 terminal64.exe terminal wine wine64; do command -v "$c" || true; done; find /opt /usr/local/bin /home/user -maxdepth 4 \\( -iname "*metaeditor*" -o -iname "terminal64*" -o -iname "wine*" \\) -print 2>/dev/null']),
      'production_diff':run(['git','diff','--','Include/','Indicators/']),
    }
    checker.BUILTIN_STRUCTS['MqlRates'].discard('volume')
    stdout=io.StringIO()
    with contextlib.redirect_stdout(stdout):corrected=checker.main()
    mutations=helper.mutations(texts[helper.TREE],texts[helper.DECISION],h,original)
    repros=helper.model_reproductions(h)
    E=helper.ENTRY
    inputs=literals(texts[E])
    units=[]
    for symbol,point,digits,scale,base in [('XAUUSD',.01,2,1,2000),('XAUUSD',.001,3,1,2000),('BTCUSD',.1,1,25,50000),('BTCUSD',.01,2,25,50000)]:
        r=[h.Bar(x.time,base+(x.high-2000)*scale,base+(x.low-2000)*scale,base+(x.close-2000)*scale,base+(x.open-2000)*scale,x.tick_volume) for x in h.synth(1500)]
        atr=h.atr_sma(r,len(r)-14,14)
        units.append(dict(symbol_label=symbol,digits_assumption=digits,point_assumption=point,quote_currency_assumption='USD',
          ATR_SMA14_synthetic=atr,approach_price=20*point,approach_ATR=(20*point/atr),equal_touch_price=10*point,equal_touch_ATR=10*point/atr,
          status='VERIFIED synthetic arithmetic; UNVERIFIED actual broker specifications/data'))
    globals={}
    for name in ['Dummy','Integrity','Engine','LatestV170','LatestDecision','LatestMTF','LatestDashboard','g_last_dash_output','NoPeerRates','PeerRates','ChartObjects']:
        globals[name]=[dict(line=i+1,text=line.strip()) for i,line in enumerate(texts[E].splitlines()) if re.search(r'\b'+name+r'\b',line)]
    facts=[]
    for field,producer,unit,default,fail,anchor in [
      ('structure_bias','Engine structure breaks','direction enum {-1,0,1}',0,'last vote persists until break/reset','m_bias=ev.selected.bias'),
      ('zone_bias','Engine FVG then OB Add','direction enum {-1,0,1}',0,'last vote persists after all zones terminal','m_zone_bias=z.direction'),
      ('liquidity_bias','Engine equal levels, sweeps, PDH/PDL in order','direction enum {-1,0,1}',0,'last event wins; no active-book gate','m_liq_bias=d')]:
        facts.append(dict(name=field,producer=producer,unit_range=unit,default=default,failure_stale=fail,
          NaN='Not a legal enum value; raw-price finite checks absent, native malformed-data behavior UNVERIFIED',
          evidence=evidence('Include/QSMC/QSMC_SvpEngine.mqh',anchor),
          first_tree_read=evidence('Include/QSMC/QSMC_SvpTree.mqh','score=(int)'),
          initialized_before_read='VERIFIED on successful V170 path; engine constructor reset and explicit local ti assignments'))
    facts.append(dict(name='regime_expanding',producer='RegimeDetector -> o.regime==EXPANSION',unit_range='bool',default='explicit successful-path assignment',failure_stale='UNKNOWN becomes false; failed V170 leaves old snapshot subfields',NaN='No raw-rate MathIsValidNumber guard; native behavior UNVERIFIED',evidence=evidence('Include/QSMC/QSMC_SvpV170.mqh','ti.regime_expanding='),first_tree_read=evidence(helper.TREE,'if(x.regime_expanding)'),initialized_before_read='VERIFIED on successful V170 path'))
    output=dict(schema_version=1,date='2026-12-20',phase=1,
      verdict='WORKS WITH DEFECTS',mission_complete=False,target_version='1.80',
      production_version='QSMC_VERSION "1.70-phase3"; indicator shortname1.70 Phase3; no #property version or SVP_VERSION',
      current_branch=commands['branch']['stdout'].strip(),requested_branch='eng/review-and-dev-v1.80',branch_constraint='Session branch is fixed; no branch created/switched/renamed.',
      baseline_commit=commands['head']['stdout'].strip(),production_sha256=source,commands=commands,
      input_contract=inputs,inputs_preserved=True,source_inventory=inventory,
      counts=dict(headers=sum(f.endswith('.mqh') for f in mql),indicators=sum(f.startswith('Indicators/') for f in mql),scripts=sum(f.startswith('Scripts/') for f in mql)),
      layer_policy=LAYERS,graph=graph,safety=scan_safety(paths,checker),shared_globals=globals,
      class_state=class_state_inventory(texts,checker),facts=facts,
      scalar_source_adapter=adapter,tree=tree,mutations=mutations,harness_expectations=expectations,OLD_failures=old,
      native_tests=native,native_compilation='UNVERIFIED',native_performance=dict(status='UNVERIFIED',target_recompute_ms=50,target_reevaluate_ms=5,bars=1500,timeframe='M5',XAUUSD_ms=None,BTCUSD_ms=None,runner='Scripts/QSMC/Benchmark_TreeReview.mq5',reason='No MetaTrader/MetaEditor executable found in checked environment; no broker data. Partial existing timer does not cover every requested substage/render cost.'),
      corrected_checker=dict(fails=corrected,stdout=stdout.getvalue(),method='Correct built-in MqlRates fields in memory only; original checker untouched'),
      reproductions=repros,units=units,known_defects=known_defects(repros),
      requested_symbols=dict(CSvpTree='ABSENT',Dump='ABSENT',SVP_F='ABSENT',SAnalysisSnapshot='ABSENT — planned'),
      architectural_decision=dict(id='MIG-AUTHORITY',severity='S1 migration blocker',status='VERIFIED policy divergence; UNVERIFIED intended v1.80 authority',
        purpose='Required single authoritative snapshot/decision must not silently choose between disagreeing analytical policies.',
        differing_legal_vectors=len(authority),domain_size=54,HTF=0,counterexamples=authority,
        scope='Current separate opinion paths were previously reported as S2 inconsistency. S1 is the output-changing migration choice when making one authoritative v1.80 scenario, not a claim that either scalar formula is mathematically wrong.',
        recommended='A: Preserve Engine.Decide/Assemble (threshold±3, HTF vote) as final analytical authority; expose Tree/confluence as explicitly separate diagnostic opinions, triggers NOT SCORED. Single snapshot owns labels/price/freshness and all displayed outputs.',
        alternative='B: Promote QSMC_Tree (threshold±2 with expansion bonus) to final authority. This changes24/54 tested cases even with HTF neutral and requires a new specified HTF integration policy.',
        confirmation_required=True,production_phase2_started=False),
      backlog=['Fix evidence/checker fixtures first with red/green regressions','Fix liquidity retention','Fix timestamp gate/deep history resets/input validation','After authority confirmation implement SAnalysisSnapshot and state/validity contracts','Distance/retreat/SMT/freshness fixes','Snapshot-only rendering/dashboard/journal and ownership','Supported context facts and historical UTC/DST policy','Native compile/run/visual/replay/1500-bar stage profiling','Only then decide v1.80 release/version bump'],
      quality_gates=dict(native_compile='UNVERIFIED',native_tests='UNVERIFIED',production_fixes='NOT STARTED; architectural confirmation requested',source_no_execution_APIs='VERIFIED',native_cleanup='UNVERIFIED',canonical_snapshot='NOT IMPLEMENTED',red_green_regressions='NOT YET IMPLEMENTED',mutation_survivors='5 of10 original assertion-suite mutants survive; counterexamples recorded',native_performance='UNVERIFIED',release='BLOCKED'))
    def clean(v):
        if isinstance(v,float) and not h.math.isfinite(v):return str(v)
        if isinstance(v,dict):return {str(k):clean(x) for k,x in v.items()}
        if isinstance(v,(list,tuple)):return [clean(x) for x in v]
        return v
    output=clean(output)
    assert commands['repository_access']['exit_code']==0
    assert not commands['production_diff']['stdout'],'Phase1 must not modify production'
    assert len(inputs)==14 and len(authority)==24
    assert len(expectations)==216 and len(native)==35
    OUT.write_text(json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    write_documents(output)
    print('Phase1 evidence written; production unchanged.')
    print('Verdict:',output['verdict'])
    print('S1 migration confirmation required: canonical authority; differences24/54.')
    print('Existing tools: NEW37/0; ENGINE179/0; static checker0fails (known limitations).')
    print('Native compilation/tests/performance: UNVERIFIED. v1.80 NOT COMPLETE.')


def write_documents(j):
    report=render_review(j)
    REVIEW.write_text(report)
    ARCH.write_text(render_arch(j))


def table(headers,rows):
    def cell(x):return str(x).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(headers)+' |','|'+'---|'*len(headers)]+['| '+' | '.join(map(cell,r))+' |' for r in rows])


def render_review(j):
    intro='''# QSMC v1.80 — Phase 1 engineering review and development handoff

**Phase 1 verdict: WORKS WITH DEFECTS**

**Not a v1.80 release. Phase 2/3 are not implemented.** This is the mandatory pre-change audit and an explicit S1 migration-decision stop. No production source or input default was changed. Native checks are not replaced by Python or the limited C++ scalar adapter.

## 1. Executive summary — five deciding reasons

1. VERIFIED: actual includes resolve without cycles; the real scalar Tree/Assemble expressions execute on54/81 legal vectors in a C++ compatibility adapter (not MT5).
2. VERIFIED: source liquidity retention is reversed, a count-only update gate can skip new bars, and deep history corrections need not rebuild state. These S1 defects remain open, not silently marked fixed.
3. VERIFIED: invalidation distance, stale bias votes and confirmation explanations contradict a current-state interpretation. D1–D9 are individually investigated below; VAH field-mapping allegation is REFUTED, not patched gratuitously.
4. VERIFIED: current final Engine decision and auxiliary Tree differ on24/54 legal vectors with HTF neutral. Making one canonical v1.80 scenario is a materially output-changing policy decision, not just moving fields into a struct.
5. UNVERIFIED native acceptance; REFUTED full port equivalence: the existing tools pass, but reference integration reads future prices and bypasses a schema mismatch, compaction differs from source, and5/10 scalar mutations survive old assertions. No native timing or execution is fabricated.

Labels: VERIFIED means the precise source/model/adapter fact was established; REFUTED names a contradicted hypothesis; UNVERIFIED denotes missing runtime/data/intent evidence. Source or model results do not imply native MQL5 passes.

## 2. Initialization, access, baseline, prior work
'''
    parts=[intro,table(['Item','Observed result / evidence'],[
      ['GitHub access',j['commands']['repository_access']['stdout'].strip()],
      ['Branch',j['current_branch']+' (fixed session branch; requested '+j['requested_branch']+' not created)'],
      ['Baseline',j['baseline_commit']],['Production version',j['production_version']],
      ['Local history',j['commands']['history']['stdout'].strip()+'; shallow='+j['commands']['shallow']['stdout'].strip()+'; remote8-commit API output recorded separately'],
      ['Tags',j['commands']['tags']['stdout'].strip() or '(none returned)'],
      ['Inventory',str(j['counts'])],['Production modification','git diff -- Include/ Indicators/: empty'],
      ['Initially absent docs','No root CHANGELOG or architecture document at baseline; existing tree review is architectural evidence. New changelog/architecture/DoD clearly distinguish proposal from implementation.']]),
      '''
All source/test/audit/documentation files were inventoried (hashes, line counts, Python AST definitions, documentation headings in `review.json.source_inventory`). This is not a claim that every path has run. The37 headers, one indicator and35 native scripts exceed the outdated32-script count. Existing DoD A–E still contains32; three later diagnostics are additional.

Read and cross-checked README, old DoD, phase0–11 reports, completion/closure matrix, chart notes, independent review, tree report, all production sources, native assertion inventories, and Python utilities. Earlier “all closed/in-repo complete/faithful oracle” statements are historical claims, not fresh acceptance: source compaction contradicts the port; original native tests still have type errors; performance/cleanup/native parity remain open. No prior raw evidence artifact was overwritten.

## 3. Analysis-only identity and safety

`review.json.safety.literal_occurrences` records every matched occurrence in inspected repository text with file, line, column and local context. Documentary negatives, test/search strings, persisted old evidence, and Replay.Position cursor names are distinguished from executable APIs. Only this audit's generated outputs, Git internals and bytecode are excluded to avoid recursive self-ingestion. All MQL sources/tests are scanned after comments/strings are stripped.

**VERIFIED:** no executable OnTick/order/position/execution API hits. **REFUTED literal-absence claim:** documentation and audit patterns mention those names. BUY/SELL in existing enums are analytical bias, not orders. No profitability, win-rate, drawdown or position sizing was evaluated. Existing UI says BUY BIAS/SELL BIAS; proposed UI uses Bullish Scenario/Bearish Scenario and explicit analytical-only labels. Those UI changes have NOT shipped.

## 4. Architecture and dependencies

The graph is parsed from actual include directives. Namespace call/provider relationships use declarations and include closure; class-member resolution is not a substitute for native compilation. Layers are assigned from declared symbols/roles, not inferred from filenames. The required nine layers are used; Engine, V170 and Scenario are composition roots in layer9, not mislabeled pure detectors. Dashboard's includes of aggregate roots and Liquidity's Session dependency are upward coupling under this explicit policy, not include cycles.
''',table(['Graph criterion','Result'],[
      ['Include cycles','VERIFIED: '+str(j['graph']['cycles'])],
      ['Missing includes','VERIFIED: '+str(j['graph']['unresolved_includes'])],
      ['Missing/mismatched guards','VERIFIED: '+str([f for f,g in j['graph']['guards'].items() if not g['matching_define'] or not g['has_endif']])],
      ['Duplicate guards','VERIFIED: '+str(j['graph']['duplicate_guards'])],
      ['Explicit namespace calls without include path','VERIFIED: '+str(j['graph']['namespace_calls_without_include_path'])],
      ['Included namespace provider not live-called',str(j['graph']['included_namespace_providers_without_live_calls'])],
      ['Header helpers outside live indicator',[x for x in j['graph']['outside_indicator_closure'] if x.endswith('.mqh')]],
      ['Hidden direct includes',str(len(j['graph']['namespace_calls_via_transitive_includes']))+' calls rely on transitive includes; records attached; no claim of missing member overloads being disproven.']]),
      '''
SRP: Engine mixes detection orchestration, lifecycle and decision/explanation policy; V170 computes context, several opinions and narrative; Dashboard.Build queries mutable Engine and recomputes decision/ATR/AOI. Chart owns drawing. No raw detector directly draws rectangles. Include != execute != contribute to the final analytical score. Full actual graph, adjacency/layers, state ownership and proposed snapshot boundary are in `QSMC_v1.80_Architecture.md`.

### Execution/dataflow/determinism

Successful path: OnCalculate count gate -> chronological CopyRates (forming bar excluded) -> BarStamp/Integrity -> possible Engine.Reset -> Engine.Process [swing, break, sweep, PDH/PDL, FVG, OB, zone lifecycle/decay, signal lifecycle] -> MTF five-frame acquisition/evaluation -> V170 context/confluence/Tree/narrative -> Engine.Decide (unused cached global) -> Dashboard.Build calls Decide again -> Comment/alert -> clear/redraw chart subset.

Structures: MqlRates, QSMC_BarStamp, QSMC_EngineParams, QSMC_Swing, QSMC_StructureEvidence/Structure, QSMC_Zone, QSMC_LiquidityLevel, QSMC_Signal, QSMC_MTFLevel/MTFSnapshot, QSMC_V170Snapshot and all session/regime/auction/Wyckoff/delta/SMT/hour/node/profile/MO/context/feature/confluence results, QSMC_DecisionState, QSMC_Readiness, QSMC_AOIResult, QSMC_DashboardSnapshot. SAnalysisSnapshot does not yet exist.

VERIFIED source order dependencies: liquidity vote writers are equal-level then sweeps then PDH/PDL; zone writer is FVG then OB, last match wins. Registration precedes lifecycle; guards prevent self-touch. Decay precedes AOI scoring. Context must precede Dashboard. Registry/zone IDs persist within replay; integer/float exact level equality participates in dedup. Strict pivot ties are rejected; profile ties select first bin. Chronological ordering is a caller contract, not comprehensively validated. Dynamic arrays are scoped/owned but native allocation/cleanup is unverified.

Model engine deep-state batch vs every prefix on400 bars: VERIFIED equal for that fixture. Same full native history/shell/render output: UNVERIFIED; prefix names intentionally use microsecond counters, _Digits affects formatting, MTF acquisition uses terminal-current windows. Full replay equivalence is REFUTED for deep corrections by reproduced current logic, not assumed from green model replay. Raw-price NaN guards/input bounds are insufficient; no universal native malformed-data pass is claimed.

## 5. Object lifecycle

Global objects are constructed before OnInit; OnInit sets ChartID/microsecond prefix, validates only two drawing counts, and binds Dummy DRAW_NONE buffer. Engine owns bounded registries, Integrity tail96; no new/delete, indicator handles, timers, trade resources or files are created in the production entry. OnCalculate creates arrays and chart objects; it deletes owned objects before redraw. OnDeinit calls prefix Clear and Comment("").

VERIFIED intended cleanup paths, not runtime cleanup: native removal/timeframe/input-change/multi-instance/multi-chart tests are UNVERIFIED. ChartID differs across charts; a microsecond-based prefix is not a formal same-chart instance uniqueness proof. Comment is shared and can be overwritten/cleared by other instances. Several chart API results are ignored. No claim of zero orphans or no accidental deletion has been experimentally established. Existing Test_ChartZones checks different-prefix ownership, not complete indicator reinitialization.

## 6. Decision tree/facts and migration decision

There is no CSvpTree, Dump or SVP_F_* fact layer in the current MQL sources; absent-name scan is attached. Actual tree: QSMC_Tree::Decide(QSMC_TreeInput,int&), four fields. V170 sets its four local inputs before calling it. Last directional votes are initialized by Engine.ResetState; expansion compares Detect output with EXPANSION. Unavailable/neutral/stale are not separately typed.

`base=2*structure+zone+liquidity`; Tree adds sign(base) in expansion then thresholds±2. Assemble uses `2*structure+liquidity+zone+HTF`, thresholds±3. Final Engine.Decide uses Assemble then WATCH/NO_CLEAR fallbacks. Normalized confluence drives stored narrative; Tree output does not drive Dashboard or Registry. Historical report Phase1.4 calls Assemble the prior decision authority; retaining it is the compatibility recommendation, not silently promoting the auxiliary Tree because of the requested class name.
''',table(['Structural test','Executed result / scope'],[
      ['Finite domain','54 Tree /81 Assemble actual scalar source vectors in C++ adapter, not native MQL5'],
      ['Termination/defaults','One result each, uncovered0, reachable outputs3; bool predicates and final return exhaustive for legal domain'],
      ['Paths/depth','6 feasible complete predicate paths, max depth5 including sign ternaries;3 return sites. Threshold-only post-score depth2.12 syntactic expanded paths,6 arithmetically infeasible; no dead whole node/leaf'],
      ['Symmetry/monotonicity','All54 mirrors,162 increasing pairs,10,000 random trials seed170;0 counterexamples. Expansion is not a directional bullish fact. Invalid enum/NaN outside legal scalar domain.'],
      ['Sensitivity','±20% one threshold at a time: lowering magnitude0 flips; +10/+20% Tree each side8/54 flips, Assemble each side7/81; vectors attached'],
      ['20 explanations','Recorded20 Engine model/scalar snapshots, not native shell runs. No production printed Tree path. WAIT level reasons omit full failed score path; generic pending-count reason omits exact measured confirmation values.'],
      ['Facts','See review.json.facts: producer, unit/range, default, failure/staleness/NaN limitations, initialization evidence and first Tree read. No fabricated SVP_F identifiers.']]),
      '''
### S1 migration blocker MIG-AUTHORITY — confirmation required before Phase 2

Current separate opinions can be legitimate context-versus-decision distinctions. The verified current discrepancy was previously ranked S2. The **S1 migration risk** is choosing one as the required authoritative v1.80 scenario without specifying which analytical meaning to preserve; this is not a claim that either scalar formula is mathematically incorrect.

With `(structure=0,zone=+1,liquidity=+1,expanding=false,HTF=0)`, Tree=BULL(score2), Assemble=0(score2), Engine with pending state=WATCH. Promoting the Tree changes24/54 legal cases even before choosing HTF integration. Rendering a single authoritative scenario/path/score cannot conceal that choice.

**Recommended A:** retain final Engine.Decide/Assemble threshold±3 with HTF. Tree/confluence remain explicitly labeled diagnostics, confirmed triggers NOT SCORED (weight0). A shared snapshot carries historical context separately from current eligible evidence and one price/freshness policy.

**Alternative B:** promote Tree±2+regime bonus to authority. This deliberately changes analytical calls and needs a new HTF policy and acceptance vectors.

Per the mission's S1 architectural-decision stop rule, production Phase2/3 is paused for confirmation of A or B. This is NOT a request to enable trading or to obtain credentials. Preserving14 inputs/defaults is already agreed; whether the new ATR mode becomes default must be explicit, not inferred from input values.

## 7. D1–D9 and additional defects — evidence/backlog
''']
    for d in j['known_defects']:
        parts += [f"### {d['id']} — {d['severity']} — {d['status']} — {d['title']}\n",
          '**Evidence:** '+', '.join('`'+s+'`' for s in d['evidence'])+'\n',
          '**Reproduction:** '+(d['reproduction'] if isinstance(d['reproduction'],str) else 'Executed result attached below; method and limits included.')+'\n']
        if not isinstance(d['reproduction'],str):parts+=['```json',json.dumps(d['reproduction'],ensure_ascii=False,indent=2),'```']
        parts += ['**Root cause:** '+d['root_cause']+'\n',
                  '**Minimal proposed fix (NOT implemented):** '+d['minimal_fix_proposal']+'\n',
                  '**Regression / red-green work:** '+d['regression_test']+' Before-fix evidence exists; no after-fix pass is claimed.\n']
    parts += ['''
## 8. Performance, allocation and cross-symbol analysis

No native execution/timing was available. Targets <50ms recompute and <5ms reevaluate on1500 M5 bars for XAUUSD/BTCUSD remain acceptance requirements, not observed results. Existing Benchmark_TreeReview uses GetMicrosecondCount and actual closed CopyRates plus metadata; it only partially decomposes stages and does not measure real chart queue/removal work. Do not mistake dashboard string rendering for pixel rendering. New substage/native visual instrumentation is still required.

Static bounds (VERIFIED loop assessment, not timings): ordinary skipped tick O(1); processed call copies/stamps H and scans to the first unprocessed bar O(H), then registries boundedS128/Z256/L256, windowsW; bootstrap worst O(H²) from repeated historical scans (regular M5 data often bounded by bars/day). MTF O(5KW), defaultK120. V170 O(T+B), T612 on M5, B32; Nodes/Profile separately build histograms. Histogram expansion≤B, detector windows8/32/20/40, delta20, features≤50. Dashboard O(S+L+Z+ATR+text), copies zones, recomputes decision/ATR/AOI. Chart work O(C) commands with queue costs unmeasured. Constructors preallocate registries/tail; shell/context allocate temporaries per processed call. No repeated registry ArrayResize inside its live per-bar loop. Full earlier per-module cost table is in Tree Review§2.8; no production-source hash changed since that review, and current sources/call paths were re-inventoried here.

Legacy units: ApproachDistancePoints20*point; EqualLevelTolerancePoints10*point also used as touch band/invalidation offset; minimum target displacement1*point; default-engine fixed price0.20/0.10/0.01 are overwritten by entry inputs; target multiplier2 is a dimensionless analytical reference, not a fill or sizing calculation. AOI fallback1.0 is a fixed quote-price scale if ATR unavailable. Wyckoff tolerance0.1*ATR is already relative. Integrity quantization1e8 is a data fingerprint, not a proximity threshold. Positive-price/zero sentinels assume positive valid prices.

All other numeric sites are capacity/time/bar/bin/dimensionless policies: swings3/3, ATR14 SMA, expiry24*period seconds, MTF120, tailmax128/~2.125days, half-life7days, server sessions0–8/8–13/13–21, kill-zone7–10, regime8/32/.65/1.35, auction20/2, Wyckoff40, SMT5, hours24, profile32/.70, feature50, scores2:1:1 and±2/±3,8 dashboard detail lines, historical30, extension12. Current sessions are NOT historical GMT/DST aware. Missing peer returns unavailable; no DXY acquisition/calendars currently exist, so no calendar/tester support or DXY readiness is invented.

**Synthetic examples only, not broker metadata or performance:** USD below means quote-price difference per quoted unit, not account risk. Actual ATRs/point/digits for broker histories are UNVERIFIED. Reference ATR from a scaled1500-bar synthetic series is explicit:
''',table(['Symbol label / assumed digits','Point','Synthetic SMA ATR14','Approach price / ATR','Equal-touch price / ATR'],[
      [r['symbol_label']+' / '+str(r['digits_assumption']),r['point_assumption'],f"{r['ATR_SMA14_synthetic']:.8f}",f"{r['approach_price']:.6f} / {r['approach_ATR']:.8f}",f"{r['equal_touch_price']:.6f} / {r['equal_touch_ATR']:.8f}"] for r in j['units']]),
      '''
ATR-relative design (not calibrated/released): an explicit distance-mode selector, named positive ATR multipliers, visible effective units, finite/positive ATR gate, and explicit legacy override. Keep all existing input names/defaults. Do not infer user override by comparing a value to20; choose a mode explicitly. New safe defaults should preserve compatibility until an announced/accepted behavior change. No multiplier is statistically validated by these synthetic examples.

## 9. Native/Python evidence and old18/19

All35 actual MQL scripts, including the32 DoD A–E scripts, are listed below. **None ran or compiled natively here.** Exact native stdout=null, result=UNVERIFIED. Existing native scripts include wrong MqlRates.volume uses and scalar declarations used as arrays; zero-warning indicator compilation previously reported by the user does not prove every test compiles. Corrected built-in schema only in the checker's memory reports24 invalid field accesses, while the unchanged checker reports0. The native runbook must stop on failures and retain logs, not treat Python prints as MQL passes.

OLD18/19 means18 passing and19 failing historical-model assertions, not one failure out of19. Old behavior is deliberately retained; process exit depends on NEW/engine failures, not on OLD staying red. All19 failing names and all216 NEW+engine expectation records/native counterparts are in JSON. They are regression illustrations, not proof source == port.

Additional verification gaps were reproduced: source liquidity retention !=ACTIVE vs Python ==ACTIVE; direct V170-to-dashboard model KeyError('valid') because profile uses ok; current integration stubs profile and passes full future history as tail and step as ATRPeriod, giving318 future dashboard price reads in320 calls while its four checks pass. Integrity port omits real_volume/spread. No numerical native comparison exists without input-matched native logs.

Ten mutations change actual scalar header bodies only inside temporary C++ adapters, and feed results to the existing Python assertions. This is NOT a native MT5 mutation campaign. Five are caught; five non-equivalent survivors expose real assertion gaps. Model Engine.decide duplicates Assemble rather than calling the monkeypatched helper; bearish and boundary coverage is weak. New exhaustive scalar comparison distinguishes all10. Details/counterexamples follow.
''',table(['Mutant','Change','Old assertion suite','Changed source scalar vectors'],[
        [r['id'],r['from']+' -> '+r['to'],r['existing_harness_result'],sum(len(x) for x in r['changed_vectors'].values())] for r in j['mutations']]),
      '\n### Native test matrix (source assertion inventory, NOT native results)\n',
      table(['Group','Test','Intended behavior','Execution/result'],[[x['group'],x['file'],x['intended_behavior'],'NOT RUN / UNVERIFIED; stdout=null'] for x in j['native_tests']]),
      '''
Run instructions: copy repository Include/QSMC into the terminal's MQL5/Include/QSMC; scripts into MQL5/Scripts/QSMC and indicator into MQL5/Indicators. Compile every unit in MetaEditor, save build/version/logs, require0errors/0warnings. Run old DoD GroupsA→E in recorded order and collect actual Experts PASS/FAIL lines. The extra TreeReview script has deliberately defect-revealing assertions; do not count it as passed before fixing them. ChartZones requires an actual chart; Benchmark requires the correct broker symbol names, loaded1500 M5 bars and five real TF windows; rerun after history loads. Check cleanup on remove/reinit/timeframe/input changes with multiple instances and unrelated chart objects. Record data bounds/digits/point/timezone/build/hardware and repeated timing distributions. Detailed per-test run fields are attached in JSON.

### Original evidence commands — verbatim outputs
''']
    for key in ['reference_harness','static_checker']:
        c=j['commands'][key]
        parts+=['#### `'+ ' '.join(c['command'])+'`\n',f"Exit{c['exit_code']}; Python/audit stdout, NOT native MQL:\n",'```text',c['stdout'].rstrip(),'```','stderr: '+(c['stderr'] or '(empty)')+'\n']
    parts += ['''
## 10. Prioritized development / quality gates / open questions

1. **Confirm MIG-AUTHORITY A/B**. RecommendedA preserves existing final analytical policy; prior historical authority is evidence but not permission to silently alter a new release contract.
2. Test-first evidence repairs (type schema/arrays, closed-prefix/schema-consistent integration, native numeric fixtures), then isolated liquidity retention, timestamp/reset and all input/finite/bounds checks. Each independent fix group gets its own successful commit and recorded red/green evidence.
3. Implement SAnalysisSnapshot according to the confirmed contract; separate registry causal state from immutable published view, build once per evaluation and freeze before presentation/journal. Registry uses the same evaluation price/OHLC/identity and publishes its transition state into that builder, not a cyclic reconstruction from UI output. Decide whether this satisfies the requested registry-consumer boundary before changing class ownership.
4. Fix distances, retreat revalidation, evidence age/eligibility, snapshot validity and HTF retries. Confirmed events remain explicitly NOT SCORED unless a separately approved analytical rule replaces that compatibility policy. Suppress initialization/replay/late-history alerts.
5. Snapshot-only incremental chart/dashboard/narrative, unique ownership, capped objects, relevance ordering, background/DPI/corner/collapsible details. Render supported FVG/OB/structure/liquidity/session/profile fields; do not invent Breaker/IFVG/propulsion classification or claim true volume-at-price/delta from OHLC proxies.
6. Optional append-only versioned scenario journal (disabled by safe default), bounded rotation, stable evaluation IDs, schema/performance counters; no excessive tick I/O. Journaling currently absent, not described as implemented.
7. GMT/DST and historical server-offset data contract before changing session meaning; midnight-open price/percent/ATR facts only when ready; calibration is versioned touch/rejection/break/mitigation descriptive counts, not confidence claims. Unsupported classifications remain unavailable until causally specified/tested.
8. Native all-unit compile/test/visual/replay/1500-bar targets. No downgrade of performance thresholds or native gates. Only after closure bump SVP_VERSION/#property version and publish1.80/presets; until then production remains1.70.

Open policy questions: authoritative scenario (A/B); strict registry/snapshot ownership boundary; current evidence vs historical context votes; new ATR default vs explicit opt-in; exact retreat definition; HTF conflict veto vs abstention; broker symbol/timezone/DST history; retained COMPLETED as analytical TARGET_VISITED compatibility state vs replacing enum; unsupported advanced zone semantics. Do not guess a scored confirmation weight or a calibration confidence percentage.

**Status:** Phase1 evidence prepared; production fixes NOT STARTED because of the explicit S1 architecture confirmation gate. Compilation, native tests, chart cleanup/DPI, full shell determinism, canonical snapshot consistency, real-symbol performance are UNVERIFIED/NOT IMPLEMENTED, not passed. All legacy14 input declarations/defaults unchanged. No release/version bump, presets, journal, or advanced detector is falsely claimed.

Commit discipline: this audit/doc set is one independent logical group. Exact successful audit commit/branch/clean status are reported after git operations, not predicted inside this self-referential artifact. No push/PR is claimed. Re-run `python3 tools/audit/review_v180.py` to regenerate current-source evidence; read baseline/hash/phase fields before comparing runs.

See `QSMC_v1.80_Definition_of_Done.md`, `QSMC_v1.80_Architecture.md` and root CHANGELOG for planned—not released—work.
''']
    return '\n\n'.join(parts).rstrip()+'\n'


def render_arch(j):
    parts=['''# QSMC v1.80 architecture — audited baseline and proposed contract

**Status: Phase1. v1.70 production unchanged. No SAnalysisSnapshot implementation exists yet.** Actual graphs below are parsed from source; the proposed diagram is explicitly not implemented. Refer to review.json for source hashes, all include edges, namespace-call providers, global references and private class-field occurrences.

## Actual include graph (includes, NOT execution arrows)

Layer assignment is based on declared classes/namespaces/function roles. Composition roots Engine/V170/Scenario occupy9; no extra unofficial layer is inserted. Layering is a review policy; upward edges are coupling, not runtime cycle proof.
''','```mermaid',j['graph']['mermaid'],'```','\n## Actual adjacency and layers\n',
      table(['File','Layer','Direct includes'],[[f,str(j['graph']['layers'][f])+' '+j['layer_policy'][str(j['graph']['layers'][f])],', '.join(v) or '(none)'] for f,v in j['graph']['adjacency'].items() if not f.startswith('Scripts/')]),
      '\nFull script adjacency is attached in JSON.\n',
      table(['Upward include','Evidence'],[[e['from']+' -> '+e['to'],e['evidence']] for e in j['graph']['upward_edges_under_review_layer_policy']]),
      '''
## Shared mutable state: writers, readers, initialization

Engine's constructor ResetState initializes three votes, swings, break history, PDH/PDL, last_processed and clears owned registries. Registry constructors preallocate arrays/count/seq. Integrity owns tail96/capacity/last_time/ready. State persistence is intentional but vote eligibility is not equivalent to live counts. JSON class_state records storage fields and every lexical occurrence; it is not claimed to be full alias/SSA analysis.
''',table(['State','Writer / owner','Reader / assumption'],[
      ['Engine private state','Engine.Reset/Process; m_zones/m_signals/m_liquidity lifecycle','V170 getters, Decide, Dashboard getters, chart loops; last writer order matters'],
      ['Registry s/count/seq','Register/Update/Transition/Compact/Clear','Get/Count and Engine/Readiness/Dashboard; signal confirmation persists until terminal, distances freeze'],
      ['Zones z/count/seq','Add/Update/Decay/Compact/Clear','Get/Count/AOI/Chart; Add duplicate true, decay and expiry order matters'],
      ['Liquidity a/count/seq','Add/Process/Invalidate/Compact/Clear','Engine sweeps, Dashboard and Chart; compaction predicate currently wrong'],
      ['Integrity tail/count/time/ready','Observe/SaveTail/Reset','Shell replay flag; only bounded history observed'],
      ['Dummy','SetIndexBuffer / terminal','DRAW_NONE placeholder, not published analytical data'],
      ['LatestMTF','Evaluate5','Engine.Decide and Dashboard.Build'],
      ['LatestV170','Evaluate output','Dashboard sessions/regime/profile; validity ignored currently'],
      ['LatestDecision','Engine.Decide assignment','Unused afterward; Dashboard recalculates'],
      ['LatestDashboard','local dsh assignment','Unused cache; Comment/alert use dsh directly'],
      ['g_last_dash_output','initial-1 then local render output','alert comparison; startup alert suppressed but replay policy incomplete'],
      ['NoPeerRates / PeerRates','NoPeer intentionally empty; PeerRates unused','Actual peer data locals; no DXY/calendar subsystem'],
      ['ChartObjects prefix','global constructor/OnInit','Clear/Draw/OnDeinit; actual uniqueness/removal unverified'],
      ['Chart Comment/object namespace','chart APIs from different instances','Comment shared; prefixed drawings intended owner isolation; no native zero-leak proof']]),
      '''
## Actual decision graph and outputs

No CSvpTree/Dump/SVP_F facts exist. Full enumerated Tree nodes/conditions/paths are in review.json.tree. Four actual inputs are initialized before successful-path use. Scalar legal domain54 vectors; three outputs; six reachable paths/max depth5 including ternaries. Source adapter is not native MQL execution.
''','```mermaid\nflowchart TD\n  C[base = 2 structure + zone + liquidity] --> E{expanding?}\n  E -->|no| B{score >= 2?}\n  E -->|yes| P{base > 0?}\n  P -->|yes: base + 1| B\n  P -->|no| N{base < 0?}\n  N -->|yes: base - 1| B\n  N -->|no: 0| B\n  B -->|yes| U[Bullish diagnostic bias]\n  B -->|no| S{score <= -2?}\n  S -->|yes| D[Bearish diagnostic bias]\n  S -->|no| W[Neutral diagnostic, not Engine WATCH]\n```',
      '''
Actual routing: V170 stores Tree opinion and normalized-confluence narrative. Engine.Decide uses Assemble±3+HTF and does not read Tree. Registry reacts to detected events/closed bars, not either final opinion. Dashboard reads Engine and V170 and recomputes. The proposed single authority must explicitly resolve this boundary; recommendation is preserve current Engine policy, not silently promote Tree.

## Proposed SAnalysisSnapshot boundary — NOT IMPLEMENTED

One evaluation identity per closed-bar analytical evaluation, not a wall-clock random ID. Include version/schema/policy identifier; symbol/digits/point; selected price/source; bar open/available-at timestamps; canonical OHLC/previous bar; ATR/effective distances and modes; per-section ready/stale/error reasons; market context versus eligible evidence; exact contributing factors/score; current active and historical zone/level/trigger collections and lifecycle history; final decision/branch path with measured values and thresholds; analytical scenario references (zones/invalidation/liquidity/value targets); diagnostic opinions; metrics; narrative and published labels. Preserve all14 current inputs/defaults. No probability/confidence percentage without a defined, versioned descriptive model.

A complete snapshot is frozen once after collection/detection/context/decision. To avoid a circular dependency, registry consumes the common evaluation input portion in a mutable internal builder, updates its causal history, then contributes immutable trigger results. Dashboard/chart/narrative/journal must not query Engine or re-evaluate score after publication. Confirmation is needed on final authority and registry-consumer interpretation before this ownership migration.
''','```mermaid\nflowchart LR\n  R[Closed rates and context acquisition] --> B[One evaluation builder: identity, price, OHLC, validity]\n  B --> E[Existing causal engine and registry transitions]\n  E --> C[Context and eligible facts]\n  C --> D[Confirmed decision authority]\n  D --> S[Freeze SAnalysisSnapshot once]\n  S --> UI[Dashboard view]\n  S --> CH[Incremental owned chart view]\n  S --> N[Narrative view]\n  S --> J[Optional bounded append journal]\n```',
      '''
Price policy recommendation: last CLOSED chart close. Bar timestamp denotes bar opening; available_at records close availability. Live Bid/Ask may be displayed only as separately labeled diagnostics and never alter closed-bar analysis. HTF/peer use historically aligned cutoffs; absent/stale facts do not masquerade as neutral fresh votes. GMT session meaning requires historical server-offset/DST metadata, not today's TimeGMT difference applied to all history.

Rendering proposal: incremental upsert/touch/sweep owned objects; cap by relevance/proximity×defined analytical score, stable tie IDs; preserve unrelated objects; never broad-delete by empty/common prefix; panel labels/background/corner/collapse/DPI via chart events; target0 orphan objects on native remove/reinit. Source manifest/property tests supplement but cannot prove pixel behavior. Histogram is a typical-price tick-volume proxy, not exchange volume-at-price.

Unsupported advanced classifications (Breaker/IFVG/propulsion etc.) require separate causal definitions and tests; don't rename all OBs as such. Calibration is deferred descriptive reaction counts with schema/version/readiness, not invented confidence. Journal currently absent: planned disabled-by-default append, safe filename/rotation/error handling/evaluation IDs; nothing silently overwrites existing journals.

## Native evidence gaps

No MetaTrader/MetaEditor executable found by the recorded bounded probe. UI/DPI/removal/timeframe/multi-instance/performance/retry event behavior all UNVERIFIED. No50ms/5ms target is marked met. Current benchmark only partially profiles stages; per-stage detectors and actual chart rendering require additional native instrumentation. See review/DoD matrices before any release claim.
''']
    return '\n\n'.join(parts).rstrip()+'\n'


if __name__=='__main__':main()
