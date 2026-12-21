#property version "1.80"
#property description "Analysis-only XAUUSD research candidate; native acceptance unverified"
#property indicator_chart_window
#property indicator_buffers 1
#property indicator_plots 1
#property indicator_type1 DRAW_NONE
#property indicator_label1 "QSMC"
#include <QSMC/QSMC_Types.mqh>
#include <QSMC/QSMC_Buffer.mqh>
#include <QSMC/QSMC_SvpEngine.mqh>
#include <QSMC/QSMC_SvpMTF.mqh>
#include <QSMC/QSMC_SvpDashboard.mqh>
#include <QSMC/QSMC_SvpTemporalOB.mqh>
#include <QSMC/QSMC_SvpV170.mqh>
#include <QSMC/QSMC_Math.mqh>
#include <QSMC/QSMC_SvpChart.mqh>
#include <QSMC/QSMC_Analysis.mqh>
#include <QSMC/QSMC_ContextData.mqh>
double Dummy[];
input int SwingLeft=3;
input int SwingRight=3;
input int ATRPeriod=14;
input double EqualLevelTolerancePoints=10;
input double ApproachDistancePoints=20;
input int SignalExpiryBars=24;
input int MTFContextBars=120;
input bool AlertOnDecisionChange=false;
input string PeerSymbol=""; // optional peer symbol for SMT divergence (spec 8); empty = off
input bool ShowChartObjects=true; // draw AOIs/live liquidity/PDH-PDL
input bool ShowHistoricalZones=true; // gray dashed outlines only; NOT live setups
input int MaxHistoricalZones=30; // most recent retained terminal zones
input int ZoneExtendBars=12; // live-zone extension into the chart's right margin
input double TemporalHalfLifeDays=7.0; // AOI temporal-decay half-life, days (M-4a; <=0 disables)
CQSMCIntegrity Integrity;
CQSMCEngine Engine;
QSMC_V170Snapshot LatestV170;
QSMC_MTFSnapshot LatestMTF;
int g_last_dash_output=-1;
datetime g_last_closed_time=0;
bool g_context_retry=false;
bool g_chart_retry=false;
ulong g_context_retry_at=0;
MqlRates NoPeerRates[];
MqlRates PeerRates[];
CQSMCChart ChartObjects;
CQSMCDisplayStatus DisplayStatus;
// Shared conversion keeps OnInit and OnCalculate on identical legacy units.
void QSMC_InputEngineParams(QSMC_EngineParams &p){
QSMC_DefaultEngineParams(p);
p.swing_left=SwingLeft;p.swing_right=SwingRight;p.period_seconds=PeriodSeconds(_Period);
p.signal_expiry_bars=SignalExpiryBars;
p.equal_tolerance=EqualLevelTolerancePoints*_Point;
p.approach_distance=ApproachDistancePoints*_Point;
p.point=_Point;
p.temporal_half_life_seconds=TemporalHalfLifeDays>0?TemporalHalfLifeDays*86400.0:0;
}
int OnInit(){
string owner="QSMC170_"+(string)ChartID()+"_"+(string)GetMicrosecondCount()+"_";
ChartObjects.SetPrefix(owner+"ANALYTIC_");
if(!DisplayStatus.Start(owner)){DisplayStatus.InitFailed("diagnostic object creation/properties");return INIT_FAILED;}
QSMC_EngineParams validated;QSMC_InputEngineParams(validated);
if(!QSMC_ValidateEngineParams(validated)||ATRPeriod<1||(long)ATRPeriod+2>2147483647
||MTFContextBars<1||(long)MTFContextBars+1>2147483647
||MaxHistoricalZones<0||ZoneExtendBars<0||!MathIsValidNumber(TemporalHalfLifeDays)){
DisplayStatus.InitFailed("invalid parameters");return INIT_PARAMETERS_INCORRECT;}
g_last_closed_time=0;g_last_dash_output=-1;g_context_retry=false;g_chart_retry=false;g_context_retry_at=0;
ResetLastError();
if(!SetIndexBuffer(0,Dummy,INDICATOR_DATA)||!ArraySetAsSeries(Dummy,false)
||!PlotIndexSetInteger(0,PLOT_DRAW_TYPE,DRAW_NONE)||!PlotIndexSetDouble(0,PLOT_EMPTY_VALUE,EMPTY_VALUE)
||!PlotIndexSetString(0,PLOT_LABEL,"QSMC")||!IndicatorSetString(INDICATOR_SHORTNAME,"QSMC 1.80 RC - analysis only")){
DisplayStatus.InitFailed("buffer/plot binding",GetLastError());return INIT_FAILED;}
// Detect constructor/storage allocation failures before accepting attach.
CQSMCEngine probe;CQSMCIntegrity integrity_probe;
if(!Engine.Fork(probe)||!integrity_probe.CopyFrom(Integrity)){
DisplayStatus.InitFailed("module storage preflight",GetLastError());return INIT_FAILED;}
DisplayStatus.Initialized();return INIT_SUCCEEDED;}
void OnDeinit(const int reason){ChartObjects.Clear();DisplayStatus.Clear();Comment("");ChartRedraw(0);}
void OnChartEvent(const int id,const long &lparam,const double &dparam,const string &sparam){
if(id==CHARTEVENT_CHART_CHANGE&&DisplayStatus.Enabled())DisplayStatus.Refresh(true);}
string QSMC_ContextStatus(const QSMC_ContextOutcome outcome){
if(outcome==QSMC_CONTEXT_READY)return "READY";
if(outcome==QSMC_CONTEXT_UNAVAILABLE)return "UNAVAILABLE";
return "REJECTED";}
int QSMC_DisplayStop(const int previous,const string stage,const string reason,const int error=0){
DisplayStatus.Stop(stage,reason,error);return previous;}
// Data-acquisition shell (Phase 1.3): copy closed bars, verify integrity, feed
// the deterministic engine, then aggregate the V170 context snapshot. All
// analysis state lives in CQSMCEngine so it can be replayed and tested.
int OnCalculate(const int rates_total,const int prev_calculated,const datetime &time[],const double &open[],const double &high[],const double &low[],const double &close[],const long &tick_volume[],const long &volume[],const int &spread[]){
// DRAW_NONE is intentionally not a signal series; explicitly mark all cells empty.
// Keep this UI-only buffer out of analytical transaction state.
if(DisplayStatus.Enabled()){
if(prev_calculated==0)ArrayInitialize(Dummy,EMPTY_VALUE);
else for(int bi=MathMax(0,prev_calculated-1);bi<ArraySize(Dummy);bi++)Dummy[bi]=EMPTY_VALUE;
}
if(rates_total<MathMax((long)ATRPeriod+2,(long)SwingLeft+SwingRight+4)){
DisplayStatus.Begin(rates_total,prev_calculated);return QSMC_DisplayStop(prev_calculated,"CHART_HISTORY","waiting for minimum bars");}
// Count alone is not a closed-bar identity: fixed-size history windows
// advance without growing. Respect either orientation of terminal arrays.
if(ArraySize(time)<rates_total||rates_total<2){DisplayStatus.Begin(rates_total,prev_calculated);return QSMC_DisplayStop(prev_calculated,"CHART_TIME","invalid time array");}
int closed_index=ArrayGetAsSeries(time)?1:rates_total-2;
datetime closed_time=time[closed_index];
ulong now_ms=GetTickCount64();
bool context_retry_due=(g_context_retry||g_chart_retry)&&now_ms>=g_context_retry_at;
if(prev_calculated>0&&prev_calculated==rates_total&&closed_time==g_last_closed_time&&!context_retry_due){
DisplayStatus.Set(1,"OnCalculate: IDLE (closed bar unchanged)");
DisplayStatus.Set(2,"rates_total="+IntegerToString(rates_total)+" prev_calculated="+IntegerToString(prev_calculated));
DisplayStatus.Refresh();return rates_total;}
DisplayStatus.Begin(rates_total,prev_calculated);
// A delayed context refresh may change facts, but must never emit a stale alert.
bool suppress_context_alert=g_context_retry||g_chart_retry;
MqlRates r[];ArraySetAsSeries(r,false);ResetLastError();int copied=CopyRates(_Symbol,_Period,0,rates_total,r);int closed=copied-1;
// Preflight before integrity hashing or any causal-state mutation. Do not
// latch a partial/stale copy as the current chart evaluation.
if(copied!=rates_total||copied>ArraySize(r)||closed<1||!QSMC_ValidateRates(r,closed)||r[closed-1].time!=closed_time){
return QSMC_DisplayStop(prev_calculated,"CHART_DATA","CopyRates short, invalid or misaligned",GetLastError());
}
QSMC_BarStamp stamps[];if(ArrayResize(stamps,closed)!=closed)return QSMC_DisplayStop(prev_calculated,"STAMPS","allocation failed",GetLastError());for(int i=0;i<closed;i++){stamps[i].time=r[i].time;stamps[i].open=r[i].open;stamps[i].high=r[i].high;stamps[i].low=r[i].low;stamps[i].close=r[i].close;stamps[i].tick_volume=r[i].tick_volume;stamps[i].volume=r[i].real_volume;stamps[i].spread=r[i].spread;}
// A platform full recalculation is stronger evidence than the bounded
// integrity tail: deep corrections outside its96 bars must rebuild too.
bool full_recalculation=prev_calculated==0;
CQSMCEngine Working;CQSMCIntegrity PendingIntegrity;
if(!Engine.Fork(Working)||!PendingIntegrity.CopyFrom(Integrity))return QSMC_DisplayStop(prev_calculated,"MODULE_FORK","storage/copy rejected",GetLastError());
QSMC_MTFSnapshot PendingMTF;QSMC_V170Snapshot PendingV170;ZeroMemory(PendingMTF);ZeroMemory(PendingV170);
if(full_recalculation)PendingIntegrity.Reset();
bool replay=false;if(!PendingIntegrity.Observe(stamps,closed,replay))return QSMC_DisplayStop(prev_calculated,"INTEGRITY","closed history rejected",GetLastError());
if(full_recalculation||replay)Working.Reset();
QSMC_EngineParams p;QSMC_InputEngineParams(p);
SAnalysisSnapshot analysis;QSMC_ResetAnalysisSnapshot(analysis);
bool did_process=Working.Process(r,closed,p,analysis);
if(!did_process&&Working.LastProcessed()!=r[closed-1].time)return QSMC_DisplayStop(prev_calculated,"ENGINE_PROCESS","rejected; decision not committed",GetLastError());
if(did_process||context_retry_due){

if(r[closed-1].time>9223372036854775807-p.period_seconds)return QSMC_DisplayStop(prev_calculated,"CONTEXT_CUTOFF","datetime overflow");
datetime context_cutoff=r[closed-1].time+p.period_seconds;
// Context windows are as-of this closed chart bar. A retry reuses causal
// Engine state and republishes context without replaying registry transitions.
MqlRates tf_d1[],tf_h4[],tf_h1[],tf_m15[],tf_m5[];
ArraySetAsSeries(tf_d1,false);ArraySetAsSeries(tf_h4,false);ArraySetAsSeries(tf_h1,false);
ArraySetAsSeries(tf_m15,false);ArraySetAsSeries(tf_m5,false);
int want=(int)MathMax(SwingLeft+SwingRight+1,MTFContextBars);
int n1=0,n4=0,nh=0,nm15=0,nm5=0;
QSMC_ContextOutcome a1=QSMC_AcquireClosedContext(_Symbol,PERIOD_D1,want,context_cutoff,tf_d1,n1);
QSMC_ContextOutcome a4=QSMC_AcquireClosedContext(_Symbol,PERIOD_H4,want,context_cutoff,tf_h4,n4);
QSMC_ContextOutcome ah=QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,want,context_cutoff,tf_h1,nh);
QSMC_ContextOutcome am15=QSMC_AcquireClosedContext(_Symbol,PERIOD_M15,want,context_cutoff,tf_m15,nm15);
QSMC_ContextOutcome am5=QSMC_AcquireClosedContext(_Symbol,PERIOD_M5,want,context_cutoff,tf_m5,nm5);
DisplayStatus.Set(3,"Context: D1="+QSMC_ContextStatus(a1)+" H4="+QSMC_ContextStatus(a4)+" H1="+QSMC_ContextStatus(ah));
if(a1==QSMC_CONTEXT_REJECTED||a4==QSMC_CONTEXT_REJECTED||ah==QSMC_CONTEXT_REJECTED||am15==QSMC_CONTEXT_REJECTED||am5==QSMC_CONTEXT_REJECTED)
return QSMC_DisplayStop(prev_calculated,"MTF_ACQUIRE","D1="+QSMC_ContextStatus(a1)+" H4="+QSMC_ContextStatus(a4)+" H1="+QSMC_ContextStatus(ah)+" M15="+QSMC_ContextStatus(am15)+" M5="+QSMC_ContextStatus(am5),GetLastError());
QSMC_ContextOutcome mtf_outcome=QSMC_MTF::Evaluate5Outcome(tf_d1,n1,tf_h4,n4,tf_h1,nh,tf_m15,nm15,tf_m5,nm5,SwingLeft,SwingRight,PendingMTF);
DisplayStatus.Set(3,"Context: MTF="+QSMC_ContextStatus(mtf_outcome)+" V170=NOT_EVALUATED");
if(mtf_outcome==QSMC_CONTEXT_REJECTED)return QSMC_DisplayStop(prev_calculated,"MTF_EVALUATE","rejected; not committed",GetLastError());
// L-5: adaptive V170 tail - 128 bars OR ~2 chart days of closed bars
// (whichever is larger), so low-TRF charts (M5/M15) keep their intraday
// context (auction day, MO, time cycles) instead of truncating to ~1h.
int bpday=(PeriodSeconds(_Period)>0)?86400/PeriodSeconds(_Period):288;
int tail_count=MathMin(closed,(int)MathMax(128,2*bpday+bpday/8));MqlRates tail[];if(ArrayResize(tail,tail_count)!=tail_count||ArrayCopy(tail,r,0,closed-tail_count,tail_count)!=tail_count)return QSMC_DisplayStop(prev_calculated,"CONTEXT_TAIL","allocation/copy rejected",GetLastError());
// Zone/liquidity biases are real engine outputs (Phase 1.3); the higher-timeframe
// bias now feeds Decision::Assemble's fourth slot (Phase 1.4).
// SMT peer (spec 8): opt-in. Peer window is aligned by timestamp inside
// SMT::Compare, so an independent CopyRates window is safe; empty
// PeerSymbol keeps the historical no-peer behaviour (peer_n=0).
MqlRates peer_tail[];int peer_n=0;
analysis.peer_requested=StringLen(PeerSymbol)>0;
if(analysis.peer_requested){ArraySetAsSeries(peer_tail,false);if(QSMC_AcquireClosedContext(PeerSymbol,_Period,tail_count,context_cutoff,peer_tail,peer_n)==QSMC_CONTEXT_REJECTED)return QSMC_DisplayStop(prev_calculated,"PEER_ACQUIRE","rejected",GetLastError());}
// (explicit if/else - an array ternary is a compile risk in MQL5 and this
// toolchain cannot be checked here)
QSMC_ContextOutcome context_outcome;
if(peer_n>0)context_outcome=QSMC_V170::EvaluateOutcome(tail,peer_tail,tail_count,peer_n,ATRPeriod,Working.StructureBias(),Working.ZoneBias(),Working.LiquidityBias(),PendingV170);
else context_outcome=QSMC_V170::EvaluateOutcome(tail,NoPeerRates,tail_count,0,ATRPeriod,Working.StructureBias(),Working.ZoneBias(),Working.LiquidityBias(),PendingV170);
DisplayStatus.Set(3,"Context: MTF="+QSMC_ContextStatus(mtf_outcome)+" V170="+QSMC_ContextStatus(context_outcome));
if(context_outcome==QSMC_CONTEXT_REJECTED)return QSMC_DisplayStop(prev_calculated,"V170_EVALUATE","rejected; not committed",GetLastError());
analysis.peer_ready=!analysis.peer_requested||(PendingV170.valid&&PendingV170.smt.available);
if(!QSMC_TX_ALLOW("context_staged"))return QSMC_DisplayStop(prev_calculated,"CONTEXT_STAGED","rejected; not committed");
// One authoritative publication; every presenter reads this same object.
QSMC_DashboardSnapshot validated_view;
if(!QSMC_Analysis::Build(Working,PendingMTF,PendingV170,tail,tail_count,ATRPeriod,p,_Symbol,_Digits,_Point,analysis,mtf_outcome,context_outcome))
return QSMC_DisplayStop(prev_calculated,"SNAPSHOT_BUILD","rejected; not committed",GetLastError());
DisplayStatus.Set(4,"Snapshot: BUILT (not committed)");
DisplayStatus.Set(5,"Engine decision: "+QSMC_Dashboard::OutputText((int)analysis.decision.output)+" score="+IntegerToString(analysis.decision.score)+" (not committed)");
if(QSMC_Dashboard::Build(analysis,validated_view)){
// All fallible preparation, including text formatting, precedes ANY live copy.
string dashboard_text="";if(!QSMC_Dashboard::TryRender(analysis,dashboard_text))return QSMC_DisplayStop(prev_calculated,"DASHBOARD_TEXT","rejected; not committed",GetLastError());
DisplayStatus.Set(6,"Dashboard: TEXT_READY (not committed) | chart: NOT_RENDERED");
if(!QSMC_TX_ALLOW("engine_precommit")||!Engine.CanCommitFrom(Working)
||!QSMC_TX_ALLOW("integrity_precommit")||!Integrity.CanCopyFrom(PendingIntegrity)
||!QSMC_TX_ALLOW("before_final_commit"))return QSMC_DisplayStop(prev_calculated,"PRECOMMIT","rejected; not committed",GetLastError());
// Serialized callback: after joint preflight these bounded copies do not
// allocate or change capacity. No rejection/checkpoint may split this section.
// Native string/struct assignment and fatal runtime failures are NOT proven.
Engine.CommitFrom(Working);Integrity.CopyFrom(PendingIntegrity);
LatestMTF=PendingMTF;LatestV170=PendingV170;g_last_closed_time=r[closed-1].time;
Comment(dashboard_text);
if(AlertOnDecisionChange&&!suppress_context_alert&&!analysis.context_pending&&g_last_dash_output>=0&&(int)analysis.decision.output!=g_last_dash_output)
Alert("QSMC analytical scenario changed: ",QSMC_Dashboard::OutputText((int)analysis.decision.output));
g_last_dash_output=(int)analysis.decision.output;
g_context_retry=analysis.context_pending;g_context_retry_at=g_context_retry?now_ms+1000:0;
bool chart_ok=true;
if(ShowChartObjects)chart_ok=ChartObjects.Render(analysis,ShowHistoricalZones,MaxHistoricalZones,ZoneExtendBars);
else chart_ok=ChartObjects.Clear();
g_chart_retry=!chart_ok;
if(g_chart_retry)g_context_retry_at=now_ms+1000;
DisplayStatus.Accepted(analysis.asof);
DisplayStatus.Set(5,"Engine decision: "+QSMC_Dashboard::OutputText((int)analysis.decision.output)+" score="+IntegerToString(analysis.decision.score));
DisplayStatus.Set(6,"Dashboard: Comment SENT | chart: "+(ShowChartObjects?(chart_ok?"COMMANDS_OK":"FAILED"):"DISABLED"));
DisplayStatus.Refresh();DisplayStatus.Notice(chart_ok?"PUBLISHED: snapshot + dashboard commands sent":"PUBLISHED: chart rendering FAILED");
}else return QSMC_DisplayStop(prev_calculated,"DASHBOARD_BUILD","validation rejected; not committed",GetLastError());
}else{DisplayStatus.Set(1,"OnCalculate: IDLE (no new Engine bar)");DisplayStatus.Refresh();}
return rates_total;}
