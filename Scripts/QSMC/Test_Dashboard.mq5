// Phase 2 MQL5 test: dashboard snapshot + render - the 12 information
// groups (spec 8). Mirrors tools/audit/qsmc_reference_harness.py
// scen_dashboard (ENGINE 72/0 there). Build copies facts, Render formats;
// no new analysis, no thresholds. Analysis only: no OrderSend, no trading.
#include <QSMC/QSMC_Types.mqh>
#include <QSMC/QSMC_SvpEngine.mqh>
#include <QSMC/QSMC_SvpMTF.mqh>
#include <QSMC/QSMC_SvpV170.mqh>
#include <QSMC/QSMC_SvpDashboard.mqh>
bool g_failed=false;
void Expect(bool ok,string label){if(!ok){g_failed=true;Print("FAIL: ",label);}else Print("PASS: ",label);}
// Same deterministic series as the Python harness synth(160).
void FillSynth(MqlRates &out[],int n){
ArrayResize(out,n);
double price=2000.0;long t0=1740960000;
for(int i=0;i<n;i++){
double step;
if(i<8)step=0.1;
else if(i<88)step=(((i-8)/8)%2==0?1.25:-1.25);
else if(i==118)step=-4.0;
else if(i==119)step=6.0;
else step=2.0;
double o=price;double c=price+step;
double h,l;
if(c>=o){h=c+0.20;l=o-0.15;}else{h=o+0.15;l=c-0.20;}
out[i].time=(datetime)(t0+i*300);out[i].high=h;out[i].low=l;
out[i].close=c;out[i].open=o;out[i].tick_volume=1;out[i].real_volume=0;out[i].spread=0;price=c;}}
void OnStart(){
MqlRates r[];FillSynth(r,160);int n=160;
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
// engine 1: full pipeline
CQSMCEngine e1;
// Process takes a CLOSED-BAR COUNT: i+1 so bar 0 is processed on the first
// call (the old `Process(r,i,p)` started at closed=0 and failed immediately).
for(int i=0;i<n;i++){if(!e1.Process(r,i+1,p)){PrintFormat("FAIL process stopped at bar %d",i);return;}}
QSMC_MTFSnapshot mtf;QSMC_ContextOutcome mtf_outcome=QSMC_MTF::EvaluateOutcome(r,n,r,n,r,n,3,3,mtf);
MqlRates noPeer[];
QSMC_V170Snapshot v170;
QSMC_ContextOutcome context_outcome=QSMC_V170::EvaluateOutcome(r,noPeer,n,0,14,e1.StructureBias(),e1.ZoneBias(),e1.LiquidityBias(),v170);
QSMC_DashboardSnapshot d;
Expect(QSMC_Dashboard::Build(e1,mtf,v170,r,n,14,d,mtf_outcome,context_outcome),"dashboard_build: Build succeeds on synth(160)");
string out=QSMC_Dashboard::Render(d);

// 1) all 12 numbered groups present, in order
string headers[12];
headers[0]="1. DECISION:";headers[1]="2. MARKET BIAS:";headers[2]="3. SETUP QUALITY:";
headers[3]="4. MTF CONTEXT:";headers[4]="5. ENTRY READINESS:";headers[5]="6. CONFIRMATION:";
headers[6]="7. INVALIDATION RISK:";headers[7]="8. STRUCTURE:";
headers[8]="9. LIQUIDITY & SESSION:";headers[9]="10. STRONGEST AOIs:";
headers[10]="11. SIGNAL TRIGGERS:";headers[11]="12. REGIME & VOLUME:";
bool ordered=true;int prev=-1;
for(int i=0;i<12;i++){int pos=StringFind(out,headers[i]);if(pos<0||pos<=prev)ordered=false;prev=pos;}
Expect(ordered,"dash_12_groups: all headers present in order");

// 2) decision group matches an independent Decide call
QSMC_DecisionState dec=e1.Decide(mtf.bias);
Expect(d.decision_output==(int)dec.output&&d.decision_score==dec.score,
       "dash_decision: snapshot equals Decide output");
Expect(StringFind(out,"1. DECISION: "+QSMC_Dashboard::OutputText(d.decision_output))>=0,
       "dash_decision: output text rendered");
Expect(StringFind(out,dec.reason)>=0,"dash_decision: reason rendered");

// 3) per-factor contributions sum to the decision score
Expect(d.contrib_structure+d.contrib_liquidity+d.contrib_zone+d.contrib_htf==d.decision_score,
       "dash_contrib_sum: structure+liquidity+zones+htf == score");

// 4) MTF group mirrors the snapshot (identity + rendered aggregate)
Expect(d.mtf.bias==mtf.bias&&d.mtf.conflict==mtf.conflict&&d.mtf.asof==mtf.asof,
       "dash_mtf: snapshot copy");
Expect(StringFind(out,"-> "+QSMC_Dashboard::BiasText(mtf.bias))>=0,
       "dash_mtf: aggregate rendered");

// 5) readiness copy equals an independent engine call
QSMC_Readiness r1=e1.Readiness();
Expect(d.readiness.detected==r1.detected&&d.readiness.watching==r1.watching
       &&d.readiness.approaching==r1.approaching&&d.readiness.zone_touched==r1.zone_touched
       &&d.readiness.awaiting_confirmation==r1.awaiting_confirmation
       &&d.readiness.confirmed_active==r1.confirmed_active
       &&d.readiness.active_total==r1.active_total,"dash_readiness: field-by-field copy");

// 11) counts vs independent scans; DBL_MAX distance must be masked
int n_active=0,n_wait=0,n_inv=0;ulong newest_id=0;
for(int i=0;i<e1.SignalCount();i++){
QSMC_Signal x=e1.SignalAt(i);
if(x.state>=QSMC_SIGNAL_INVALIDATED)continue;
n_active++;newest_id=x.id;
if(x.state==QSMC_SIGNAL_WAITING_CONFIRMATION)n_wait++;
if(x.invalidation!=0)n_inv++;}
Expect(d.active_signals==n_active&&d.waiting_count==n_wait&&d.invalidation_count==n_inv,
       "dash_signal_counts: active/waiting/invalidation vs registry scan");
Expect(StringFind(out,"11. SIGNAL TRIGGERS: active="+IntegerToString(n_active))>=0,
       "dash_signal_counts: active rendered");
Expect(StringFind(out,DoubleToString(DBL_MAX,_Digits))<0,
       "dash_distance_masked: no 309-digit DBL_MAX in the render");
// newest-first: the first trigger line after the group-11 header is the
// newest active signal (registry is append-ordered, loop runs newest first)
int h11=StringFind(out,"11. SIGNAL TRIGGERS:");
int first_line=(h11>=0)?StringFind(out,"   #",h11):-1;
bool newest_ok=true;
if(n_active>0){
if(first_line<0)newest_ok=false;
else{
int nl=StringFind(out,"\n",first_line);
string head=StringSubstr(out,first_line,nl-first_line);
newest_ok=(StringFind(head,"   #"+IntegerToString((int)newest_id)+" ")==0);}}
Expect(newest_ok,"dash_newest_first: first trigger line is the newest signal");

// 8) structure group mirrors the tracked swings/classes/events
Expect(d.confirmed_high==e1.LastConfirmedHigh()&&d.confirmed_low==e1.LastConfirmedLow()
       &&d.high_class==(int)e1.HighClass()&&d.low_class==(int)e1.LowClass()
       &&d.last_event==(int)e1.LastStructureEvent()&&d.last_event_time==e1.LastStructureTime(),
       "dash_structure: mirrors engine accessors");
Expect(StringFind(out,"8. STRUCTURE: last="+QSMC_Dashboard::EventText(e1.LastStructureEvent()))>=0,
       "dash_structure: event rendered");

// 9) level count, PDH/PDL copy, session markers
int n_lv=0;
for(int i=0;i<e1.LevelCount();i++)if(e1.LevelAt(i).state==QSMC_LIQ_ACTIVE)n_lv++;
Expect(d.active_levels==n_lv&&d.pdh==e1.PriorDayHigh()&&d.pdl==e1.PriorDayLow(),
       "dash_levels: count + pdh/pdl copy");
Expect(StringFind(out,"ASIA=")>=0&&StringFind(out,"LONDON=")>=0&&StringFind(out,"NY=")>=0,
       "dash_levels: session markers rendered");

// 10) AOI: active-zone count matches; a found AOI has non-negative distance
int n_az=0;
for(int i=0;i<e1.ZoneCount();i++)if(e1.ZoneAt(i).state<QSMC_ZONE_MITIGATED)n_az++;
Expect(d.active_zones==n_az&&(!d.aoi_found||d.aoi_distance>=0.0),
       "dash_aoi: active zone count + distance sign");

// 12) regime + volume-profile values come from V170 and render
Expect(StringFind(out,"regime="+QSMC_Dashboard::RegimeText(v170.regime))>=0,
       "dash_regime: regime text from V170");
Expect(StringFind(out,"POC="+DoubleToString(v170.volume_profile.poc,_Digits))>=0
       &&StringFind(out,"VAH="+DoubleToString(v170.volume_profile.value_area_high,_Digits))>=0
       &&StringFind(out,"VAL="+DoubleToString(v170.volume_profile.value_area_low,_Digits))>=0,
       "dash_vp: POC/VAH/VAL values rendered");

// determinism: a fresh engine on the same bars renders identically
CQSMCEngine e2;
for(int i=0;i<n;i++)if(!e2.Process(r,i+1,p)){Print("FAIL process e2");return;}
QSMC_DashboardSnapshot d2;
QSMC_Dashboard::Build(e2,mtf,v170,r,n,14,d2,mtf_outcome,context_outcome);
Expect(StringCompare(out,QSMC_Dashboard::Render(d2))==0,"dash_determinism: identical renders");

// no lookahead: asof is the last bar; no signal event time exceeds it
bool future=false;
for(int i=0;i<e1.SignalCount();i++)if(e1.SignalAt(i).event_time>d.asof)future=true;
Expect(d.asof==r[n-1].time&&!future,"dash_asof: asof == last bar, no future events");

Print(g_failed?"DASHBOARD TEST FAILED":"DASHBOARD TEST PASSED");
}
