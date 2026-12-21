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
ulong g_context_retry_at=0;
MqlRates NoPeerRates[];
MqlRates PeerRates[];
CQSMCChart ChartObjects;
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
ChartObjects.SetPrefix("QSMC170_"+(string)ChartID()+"_"+(string)GetMicrosecondCount()+"_");
QSMC_EngineParams validated;QSMC_InputEngineParams(validated);
if(!QSMC_ValidateEngineParams(validated)||ATRPeriod<1||(long)ATRPeriod+2>2147483647
||MTFContextBars<1||(long)MTFContextBars+1>2147483647
||MaxHistoricalZones<0||ZoneExtendBars<0||!MathIsValidNumber(TemporalHalfLifeDays)){
Print("QSMC: invalid dimensions, finite price-distance inputs, expiry or context window");return INIT_PARAMETERS_INCORRECT;}
g_last_closed_time=0;g_last_dash_output=-1;g_context_retry=false;g_context_retry_at=0;
SetIndexBuffer(0,Dummy,INDICATOR_DATA);IndicatorSetString(INDICATOR_SHORTNAME,"QSMC 1.80 RC - analysis only");return INIT_SUCCEEDED;}
void OnDeinit(const int reason){ChartObjects.Clear();Comment("");ChartRedraw(0);}
// Data-acquisition shell (Phase 1.3): copy closed bars, verify integrity, feed
// the deterministic engine, then aggregate the V170 context snapshot. All
// analysis state lives in CQSMCEngine so it can be replayed and tested.
int OnCalculate(const int rates_total,const int prev_calculated,const datetime &time[],const double &open[],const double &high[],const double &low[],const double &close[],const long &tick_volume[],const long &volume[],const int &spread[]){if(rates_total<MathMax((long)ATRPeriod+2,(long)SwingLeft+SwingRight+4))return prev_calculated;
// Count alone is not a closed-bar identity: fixed-size history windows
// advance without growing. Respect either orientation of terminal arrays.
if(ArraySize(time)<rates_total||rates_total<2)return prev_calculated;
int closed_index=ArrayGetAsSeries(time)?1:rates_total-2;
datetime closed_time=time[closed_index];
ulong now_ms=GetTickCount64();
bool context_retry_due=g_context_retry&&now_ms>=g_context_retry_at;
if(prev_calculated>0&&prev_calculated==rates_total&&closed_time==g_last_closed_time&&!context_retry_due)return rates_total;
// A delayed context refresh may change facts, but must never emit a stale alert.
bool suppress_context_alert=g_context_retry;
MqlRates r[];ArraySetAsSeries(r,false);int copied=CopyRates(_Symbol,_Period,0,rates_total,r);int closed=copied-1;
// Preflight before integrity hashing or any causal-state mutation. Do not
// latch a partial/stale copy as the current chart evaluation.
if(copied!=rates_total||copied>ArraySize(r)||closed<1||!QSMC_ValidateRates(r,closed)||r[closed-1].time!=closed_time){
return prev_calculated;
}
QSMC_BarStamp stamps[];if(ArrayResize(stamps,closed)!=closed)return prev_calculated;for(int i=0;i<closed;i++){stamps[i].time=r[i].time;stamps[i].open=r[i].open;stamps[i].high=r[i].high;stamps[i].low=r[i].low;stamps[i].close=r[i].close;stamps[i].tick_volume=r[i].tick_volume;stamps[i].volume=r[i].real_volume;stamps[i].spread=r[i].spread;}
// A platform full recalculation is stronger evidence than the bounded
// integrity tail: deep corrections outside its96 bars must rebuild too.
bool full_recalculation=prev_calculated==0;
CQSMCEngine Working;CQSMCIntegrity PendingIntegrity;
if(!Engine.Fork(Working)||!PendingIntegrity.CopyFrom(Integrity))return prev_calculated;
QSMC_MTFSnapshot PendingMTF;QSMC_V170Snapshot PendingV170;ZeroMemory(PendingMTF);ZeroMemory(PendingV170);
if(full_recalculation)PendingIntegrity.Reset();
bool replay=false;if(!PendingIntegrity.Observe(stamps,closed,replay))return prev_calculated;
if(full_recalculation||replay)Working.Reset();
QSMC_EngineParams p;QSMC_InputEngineParams(p);
SAnalysisSnapshot analysis;QSMC_ResetAnalysisSnapshot(analysis);
bool did_process=Working.Process(r,closed,p,analysis);
if(!did_process&&Working.LastProcessed()!=r[closed-1].time)return prev_calculated;
if(did_process||context_retry_due){

if(r[closed-1].time>9223372036854775807-p.period_seconds)return prev_calculated;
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
if(a1==QSMC_CONTEXT_REJECTED||a4==QSMC_CONTEXT_REJECTED||ah==QSMC_CONTEXT_REJECTED||am15==QSMC_CONTEXT_REJECTED||am5==QSMC_CONTEXT_REJECTED)return prev_calculated;
QSMC_ContextOutcome mtf_outcome=QSMC_MTF::Evaluate5Outcome(tf_d1,n1,tf_h4,n4,tf_h1,nh,tf_m15,nm15,tf_m5,nm5,SwingLeft,SwingRight,PendingMTF);
if(mtf_outcome==QSMC_CONTEXT_REJECTED)return prev_calculated;
// L-5: adaptive V170 tail - 128 bars OR ~2 chart days of closed bars
// (whichever is larger), so low-TRF charts (M5/M15) keep their intraday
// context (auction day, MO, time cycles) instead of truncating to ~1h.
int bpday=(PeriodSeconds(_Period)>0)?86400/PeriodSeconds(_Period):288;
int tail_count=MathMin(closed,(int)MathMax(128,2*bpday+bpday/8));MqlRates tail[];if(ArrayResize(tail,tail_count)!=tail_count||ArrayCopy(tail,r,0,closed-tail_count,tail_count)!=tail_count)return prev_calculated;
// Zone/liquidity biases are real engine outputs (Phase 1.3); the higher-timeframe
// bias now feeds Decision::Assemble's fourth slot (Phase 1.4).
// SMT peer (spec 8): opt-in. Peer window is aligned by timestamp inside
// SMT::Compare, so an independent CopyRates window is safe; empty
// PeerSymbol keeps the historical no-peer behaviour (peer_n=0).
MqlRates peer_tail[];int peer_n=0;
analysis.peer_requested=StringLen(PeerSymbol)>0;
if(analysis.peer_requested){ArraySetAsSeries(peer_tail,false);if(QSMC_AcquireClosedContext(PeerSymbol,_Period,tail_count,context_cutoff,peer_tail,peer_n)==QSMC_CONTEXT_REJECTED)return prev_calculated;}
// (explicit if/else - an array ternary is a compile risk in MQL5 and this
// toolchain cannot be checked here)
QSMC_ContextOutcome context_outcome;
if(peer_n>0)context_outcome=QSMC_V170::EvaluateOutcome(tail,peer_tail,tail_count,peer_n,ATRPeriod,Working.StructureBias(),Working.ZoneBias(),Working.LiquidityBias(),PendingV170);
else context_outcome=QSMC_V170::EvaluateOutcome(tail,NoPeerRates,tail_count,0,ATRPeriod,Working.StructureBias(),Working.ZoneBias(),Working.LiquidityBias(),PendingV170);
if(context_outcome==QSMC_CONTEXT_REJECTED)return prev_calculated;
analysis.peer_ready=!analysis.peer_requested||(PendingV170.valid&&PendingV170.smt.available);
if(!QSMC_TX_ALLOW("context_staged"))return prev_calculated;
// One authoritative publication; every presenter reads this same object.
QSMC_DashboardSnapshot validated_view;
if(QSMC_Analysis::Build(Working,PendingMTF,PendingV170,tail,tail_count,ATRPeriod,p,_Symbol,_Digits,_Point,analysis,mtf_outcome,context_outcome)&&QSMC_Dashboard::Build(analysis,validated_view)){
// All fallible preparation, including text formatting, precedes ANY live copy.
string dashboard_text="";if(!QSMC_Dashboard::TryRender(analysis,dashboard_text))return prev_calculated;
if(!QSMC_TX_ALLOW("engine_precommit")||!Engine.CanCommitFrom(Working)
||!QSMC_TX_ALLOW("integrity_precommit")||!Integrity.CanCopyFrom(PendingIntegrity)
||!QSMC_TX_ALLOW("before_final_commit"))return prev_calculated;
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
if(ShowChartObjects)ChartObjects.Render(analysis,ShowHistoricalZones,MaxHistoricalZones,ZoneExtendBars);
else ChartObjects.Clear();
}else return prev_calculated;
}
return rates_total;}
