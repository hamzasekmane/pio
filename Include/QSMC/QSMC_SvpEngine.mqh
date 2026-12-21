#ifndef QSMC_SVPENGINE_MQH
#define QSMC_SVPENGINE_MQH
#include "QSMC_Types.mqh"
#include "QSMC_TransactionGuard.mqh"
#include "QSMC_SvpCore.mqh"
#include "QSMC_SvpLiquidity.mqh"
#include "QSMC_SvpZones.mqh"
#include "QSMC_SignalRegistry.mqh"
#include "QSMC_SvpDecision.mqh"
#include "QSMC_SvpTemporalOB.mqh"
// Processing parameters for one run. equal_tolerance/approach_distance are
// already converted to price units (input points * _Point) by the caller.
// temporal_half_life_seconds <= 0 disables AOI temporal decay (Phase 3,
// M-4a): callers that zero-init get the legacy no-decay behaviour; the
// default below applies a 7-day half-life via QSMC_TemporalOB::ApplyDecay.
struct QSMC_EngineParams {int swing_left;int swing_right;int period_seconds;int signal_expiry_bars;double equal_tolerance;double approach_distance;double point;double temporal_half_life_seconds;};
void QSMC_DefaultEngineParams(QSMC_EngineParams &p){p.swing_left=3;p.swing_right=3;p.period_seconds=300;p.signal_expiry_bars=24;p.equal_tolerance=0.10;p.approach_distance=0.20;p.point=0.01;p.temporal_half_life_seconds=7*86400;}
// Reject unsafe dimensions before any index/expiry computation. Nonpositive
// finite half-life intentionally retains the existing decay-disable contract.
bool QSMC_ValidateEngineParams(const QSMC_EngineParams &p){
return p.swing_left>=0&&p.swing_right>=0&&(long)p.swing_left+(long)p.swing_right+4<=2147483647
&&p.period_seconds>0&&p.signal_expiry_bars>0
&&MathIsValidNumber(p.point)&&p.point>0
&&MathIsValidNumber(p.equal_tolerance)&&p.equal_tolerance>=0
&&MathIsValidNumber(p.approach_distance)&&p.approach_distance>=0
&&MathIsValidNumber(p.temporal_half_life_seconds);
}
// M-3: single home for the Register target expression. Was inlined at every
// registration site (8 copies, 4 of them through a degenerate constant
// comparison like (QSMC_BIAS_BEAR==QSMC_BIAS_BULL) that happened to evaluate
// to the correct sign). Behaviour is bit-identical to those copies.
bool QSMC_TryTargetFor(const double level,const double invalidation,const QSMC_Bias dir,const double point,double &out){
if(!MathIsValidNumber(level)||!MathIsValidNumber(invalidation)||!MathIsValidNumber(point)||point<=0||(dir!=QSMC_BIAS_BULL&&dir!=QSMC_BIAS_BEAR))return false;
double delta=level-invalidation;if(!MathIsValidNumber(delta)||!MathIsValidNumber(MathAbs(delta)*2))return false;
double x=level+(dir==QSMC_BIAS_BULL?1:-1)*MathMax(point,MathAbs(delta)*2);
if(!MathIsValidNumber(x)||x==level)return false;out=x;return true;
}
double QSMC_TargetFor(const double level,const double invalidation,const QSMC_Bias dir,const double point){double out=0;QSMC_TryTargetFor(level,invalidation,dir,point,out);return out;}
// Entry-readiness / confirmation counts (spec 4/7 keep bias, setup quality,
// entry readiness and confirmation separate - this is the raw lifecycle
// census, no thresholds, no scoring).
// QSMC_Readiness is declared in the shared analytical snapshot contract.
// Deterministic closed-bar pipeline (Phase 1.3 extraction). Owns all mutable
// analysis state so identical input bars always produce identical states,
// whether bars arrive in one batch or incrementally (replay-safe).
// Causality contract: Process() may only be fed confirmed closed bars in
// chronological order; every event it emits has available_time <= the bar
// that produced it; nothing reads beyond the bar currently being processed.
class CQSMCEngine {
private:
CQSMCZones m_zones;
CQSMCSignalRegistry m_signals;
CQSMCLiquidityBook m_liquidity;
datetime m_last_processed;bool m_evaluation_failed;
QSMC_Bias m_bias;
QSMC_Bias m_zone_bias;
QSMC_Bias m_liq_bias;
double m_last_high,m_last_low,m_prior_high,m_prior_low,m_pdh,m_pdl;
datetime m_high_event,m_low_event;
// Last confirmed swing per side + its HH/HL/LH/LL classification (spec 5:
// classification happens where swings flow, never re-derived downstream),
// and the most recent structure-break event for the dashboard.
QSMC_Swing m_prev_high_sw,m_prev_low_sw;
QSMC_SwingKind m_high_class,m_low_class;
QSMC_StructureEvent m_last_structure_event;datetime m_last_structure_time;
// Explicit bounded copies avoid relying on implicit class/dynamic-array
// assignment. CopyState preflights all three stores before copying any one.
bool CopyState(CQSMCEngine &other,const bool outward){
if(!CanCommitFrom(other))return false;
if(outward){
other.m_zones.CopyFrom(m_zones);other.m_signals.CopyFrom(m_signals);other.m_liquidity.CopyFrom(m_liquidity);
other.m_evaluation_failed=m_evaluation_failed;other.m_last_processed=m_last_processed;other.m_bias=m_bias;other.m_zone_bias=m_zone_bias;other.m_liq_bias=m_liq_bias;other.m_last_high=m_last_high;other.m_last_low=m_last_low;other.m_prior_high=m_prior_high;other.m_prior_low=m_prior_low;other.m_pdh=m_pdh;other.m_pdl=m_pdl;other.m_high_event=m_high_event;other.m_low_event=m_low_event;other.m_prev_high_sw=m_prev_high_sw;other.m_prev_low_sw=m_prev_low_sw;other.m_high_class=m_high_class;other.m_low_class=m_low_class;other.m_last_structure_event=m_last_structure_event;other.m_last_structure_time=m_last_structure_time;
}else{
m_zones.CopyFrom(other.m_zones);m_signals.CopyFrom(other.m_signals);m_liquidity.CopyFrom(other.m_liquidity);
m_evaluation_failed=other.m_evaluation_failed;m_last_processed=other.m_last_processed;m_bias=other.m_bias;m_zone_bias=other.m_zone_bias;m_liq_bias=other.m_liq_bias;m_last_high=other.m_last_high;m_last_low=other.m_last_low;m_prior_high=other.m_prior_high;m_prior_low=other.m_prior_low;m_pdh=other.m_pdh;m_pdl=other.m_pdl;m_high_event=other.m_high_event;m_low_event=other.m_low_event;m_prev_high_sw=other.m_prev_high_sw;m_prev_low_sw=other.m_prev_low_sw;m_high_class=other.m_high_class;m_low_class=other.m_low_class;m_last_structure_event=other.m_last_structure_event;m_last_structure_time=other.m_last_structure_time;
}return true;
}
double CheckedTarget(double level,double invalidation,QSMC_Bias dir,double point){double value=0;if(!QSMC_TryTargetFor(level,invalidation,dir,point,value))m_evaluation_failed=true;return value;}
ulong RegisterSignal(QSMC_Bias dir,datetime event_t,datetime available_t,double level,double inv,datetime expiry,double target,QSMC_DetectionKind kind,const double lo=0,const double hi=0){
if(!MathIsValidNumber(level)||!MathIsValidNumber(inv)||!MathIsValidNumber(target)||!MathIsValidNumber(lo)||!MathIsValidNumber(hi))m_evaluation_failed=true;
return m_signals.Register(dir,event_t,available_t,level,inv,expiry,target,kind,lo,hi);
}
void ResetState(){
m_last_processed=0;m_evaluation_failed=false;
m_bias=QSMC_BIAS_NEUTRAL;
m_zone_bias=QSMC_BIAS_NEUTRAL;
m_liq_bias=QSMC_BIAS_NEUTRAL;
m_last_high=0;m_last_low=0;m_prior_high=0;m_prior_low=0;m_pdh=0;m_pdl=0;
m_high_event=0;m_low_event=0;
m_prev_high_sw.event_time=0;m_prev_high_sw.available_time=0;m_prev_high_sw.price=0;m_prev_high_sw.is_high=false;m_prev_high_sw.kind=QSMC_SWING_NONE;
m_prev_low_sw.event_time=0;m_prev_low_sw.available_time=0;m_prev_low_sw.price=0;m_prev_low_sw.is_high=false;m_prev_low_sw.kind=QSMC_SWING_NONE;
m_high_class=QSMC_SWING_NONE;m_low_class=QSMC_SWING_NONE;
m_last_structure_event=QSMC_EVENT_NONE;m_last_structure_time=0;
m_zones.Clear();m_signals.Clear();m_liquidity.Clear();
}
public:
CQSMCEngine(){ResetState();}
// Full deterministic reprocessing from scratch (integrity rewind / replay).
void Reset(){ResetState();}
QSMC_Bias StructureBias(){return m_bias;}
QSMC_Bias ZoneBias(){return m_zone_bias;}
QSMC_Bias LiquidityBias(){return m_liq_bias;}
// Dashboard accessors (Phase 2): last confirmed swings + classification,
// live unconsumed levels, last structure break, prior-day range.
double LastConfirmedHigh(){return m_prev_high_sw.event_time>0?m_prev_high_sw.price:0;}
double LastConfirmedLow(){return m_prev_low_sw.event_time>0?m_prev_low_sw.price:0;}
double ActiveHigh(){return m_last_high;}
double ActiveLow(){return m_last_low;}
QSMC_SwingKind HighClass(){return m_high_class;}
QSMC_SwingKind LowClass(){return m_low_class;}
QSMC_StructureEvent LastStructureEvent(){return m_last_structure_event;}
datetime LastStructureTime(){return m_last_structure_time;}
double PriorDayHigh(){return m_pdh;}
double PriorDayLow(){return m_pdl;}
datetime LastProcessed(){return m_last_processed;}
int SignalCount(){return m_signals.Count();}
int ZoneCount(){return m_zones.Count();}
int LevelCount(){return m_liquidity.Count();}
QSMC_Signal SignalAt(int i){return m_signals.Get(i);}
QSMC_Zone ZoneAt(int i){return m_zones.Get(i);}
QSMC_LiquidityLevel LevelAt(int i){return m_liquidity.Get(i);}
// Lifecycle census: how far every signal has progressed (spec 4/7 separation
// of entry readiness and confirmation from bias).
QSMC_Readiness Readiness(){
QSMC_Readiness r;
r.detected=0;r.watching=0;r.approaching=0;r.zone_touched=0;r.awaiting_confirmation=0;r.confirmed_active=0;r.active_total=0;
for(int i=0;i<m_signals.Count();i++){
QSMC_SignalState st=m_signals.Get(i).state;
if(st==QSMC_SIGNAL_DETECTED)r.detected++;
else if(st==QSMC_SIGNAL_WATCHING)r.watching++;
else if(st==QSMC_SIGNAL_APPROACHING)r.approaching++;
else if(st==QSMC_SIGNAL_ZONE_TOUCHED)r.zone_touched++;
else if(st==QSMC_SIGNAL_WAITING_CONFIRMATION)r.awaiting_confirmation++;
else if(st==QSMC_SIGNAL_CONFIRMED)r.confirmed_active++;
if(st<QSMC_SIGNAL_INVALIDATED)r.active_total++;
}
return r;
}
// Process confirmed closed bars r[0..closed-1] (index 0 oldest, closed-1 the
// newest closed bar). r must contain the full loaded history because PDH/PDL
// scans backward from each bar. Returns true if at least one bar was processed.
bool Process(const MqlRates &r[],const int closed,const QSMC_EngineParams &p){
SAnalysisSnapshot evaluation;QSMC_ResetAnalysisSnapshot(evaluation);return Process(r,closed,p,evaluation);
}
// Input-stage snapshot is reused per causal replay bar, then published once
// for the final closed bar. The final scenario never feeds registry scoring.
bool Process(const MqlRates &r[],const int closed,const QSMC_EngineParams &p,SAnalysisSnapshot &evaluation){
if(evaluation.published||!QSMC_ValidateEngineParams(p)||!QSMC_ValidateRates(r,closed)||!QSMC_ExactTickVolumes(r,closed))return false;
if(r[closed-1].time<=m_last_processed)return false;
long horizon=(long)p.period_seconds*(long)p.signal_expiry_bars;
if(r[closed-1].time>9223372036854775807-horizon)return false;
// A full-prefix span must remain representable for every possible swing,
// imbalance and reference; no isolated detector may silently swallow it.
double lo=r[0].low,hi=r[0].high;
for(int i=1;i<closed;i++){lo=MathMin(lo,r[i].low);hi=MathMax(hi,r[i].high);}
if(!MathIsValidNumber(hi-lo))return false;
CQSMCEngine staged;if(!CopyState(staged,true))return false;
SAnalysisSnapshot next;QSMC_ResetAnalysisSnapshot(next);next.peer_requested=evaluation.peer_requested;next.peer_ready=evaluation.peer_ready;
if(!staged.ProcessWorking(r,closed,p,next)||!QSMC_TX_ALLOW("engine_staged"))return false;
if(!CopyState(staged,false))return false;
evaluation=next;return true;
}
// Fork/commit copy only an already-owned Engine, never an untrusted raw state.
bool Fork(CQSMCEngine &destination){return CopyState(destination,true);}
bool CanCommitFrom(CQSMCEngine &other){return m_zones.StorageReady()&&m_signals.StorageReady()&&m_liquidity.StorageReady()&&other.m_zones.StorageReady()&&other.m_signals.StorageReady()&&other.m_liquidity.StorageReady();}
bool CommitFrom(CQSMCEngine &source){return CopyState(source,false);}
private:
bool ProcessWorking(const MqlRates &r[],const int closed,const QSMC_EngineParams &p,SAnalysisSnapshot &evaluation){
m_evaluation_failed=false;if(evaluation.published)return false;
if(!QSMC_ValidateEngineParams(p)||!QSMC_ValidateRates(r,closed))return false;
evaluation.history_start=r[0].time;
int first=0;
if(m_last_processed>0)while(first<closed&&r[first].time<=m_last_processed)first++;
bool did=false;
for(int i=first;i<closed;i++){if(r[i].time<=m_last_processed)continue;
int pivot=i-p.swing_right;if(pivot>=p.swing_left){QSMC_Swing sw;if(QSMC_Core::ConfirmSwing(r,pivot,p.swing_left,p.swing_right,sw)){if(sw.is_high){m_high_class=(m_prev_high_sw.event_time>0&&m_prev_high_sw.is_high)?QSMC_Core::ClassifySwing(sw,m_prev_high_sw):QSMC_SWING_NONE;m_prev_high_sw=sw;m_prior_high=m_last_high;m_last_high=sw.price;m_high_event=sw.event_time;m_liquidity.Add(sw.price,true,sw.event_time,sw.available_time,p.equal_tolerance);if(m_prior_high>0&&MathAbs(sw.price-m_prior_high)<=p.equal_tolerance){double mid=QSMC_Math::Lerp(sw.price,m_prior_high,.5);RegisterSignal(QSMC_BIAS_BEAR,sw.event_time,sw.available_time,mid,sw.price+p.equal_tolerance,r[i].time+(long)p.period_seconds*(long)p.signal_expiry_bars,CheckedTarget(mid,sw.price+p.equal_tolerance,QSMC_BIAS_BEAR,p.point),QSMC_DETECT_EQUAL_LEVEL);m_liq_bias=QSMC_BIAS_BEAR;}}else{m_low_class=(m_prev_low_sw.event_time>0&&!m_prev_low_sw.is_high)?QSMC_Core::ClassifySwing(sw,m_prev_low_sw):QSMC_SWING_NONE;m_prev_low_sw=sw;m_prior_low=m_last_low;m_last_low=sw.price;m_low_event=sw.event_time;m_liquidity.Add(sw.price,false,sw.event_time,sw.available_time,p.equal_tolerance);if(m_prior_low>0&&MathAbs(sw.price-m_prior_low)<=p.equal_tolerance){double mid=QSMC_Math::Lerp(sw.price,m_prior_low,.5);RegisterSignal(QSMC_BIAS_BULL,sw.event_time,sw.available_time,mid,sw.price-p.equal_tolerance,r[i].time+(long)p.period_seconds*(long)p.signal_expiry_bars,CheckedTarget(mid,sw.price-p.equal_tolerance,QSMC_BIAS_BULL,p.point),QSMC_DETECT_EQUAL_LEVEL);m_liq_bias=QSMC_BIAS_BULL;}}}}
// Determine both break evidences against the same prior bias. Only a fresh close-cross can emit; simultaneous breaks are resolved by EvaluateBreaks (ambiguous => no event).
bool crossH=m_last_high>0&&i>0&&r[i-1].close<=m_last_high&&r[i].close>m_last_high;
bool crossL=m_last_low>0&&i>0&&r[i-1].close>=m_last_low&&r[i].close<m_last_low;
QSMC_StructureEvidence ev=QSMC_Core::EvaluateBreaks(r[i],crossH?m_last_high:0,m_high_event,crossL?m_last_low:0,m_low_event,m_bias);
if(ev.selected.event!=QSMC_EVENT_NONE){m_bias=ev.selected.bias;m_last_structure_event=ev.selected.event;m_last_structure_time=ev.selected.event_time;double inv=m_bias==QSMC_BIAS_BULL?m_last_low:m_last_high;RegisterSignal(m_bias,ev.selected.event_time,ev.selected.available_time,ev.selected.level,inv,r[i].time+(long)p.period_seconds*(long)p.signal_expiry_bars,CheckedTarget(ev.selected.level,inv,m_bias,p.point),ev.selected.event==QSMC_EVENT_BOS?QSMC_DETECT_BOS:(ev.selected.event==QSMC_EVENT_CHOCH?QSMC_DETECT_CHOCH:QSMC_DETECT_MSS));if(crossH)m_last_high=0;if(crossL)m_last_low=0;}
// Liquidity levels transition once. Only the transition bar emits a corresponding signal.
for(int li=0;li<m_liquidity.Count();li++){QSMC_SweepResult sr;if(m_liquidity.Process(li,r[i],sr)){QSMC_LiquidityLevel ll=m_liquidity.Get(li);QSMC_Bias d;if(ll.is_high)d=(sr==QSMC_SWEEP_REJECTION?QSMC_BIAS_BEAR:QSMC_BIAS_BULL);else d=(sr==QSMC_SWEEP_REJECTION?QSMC_BIAS_BULL:QSMC_BIAS_BEAR);double inv=ll.price+(d==QSMC_BIAS_BULL?-p.equal_tolerance:p.equal_tolerance);double target=CheckedTarget(ll.price,inv,d,p.point);RegisterSignal(d,r[i].time,r[i].time,ll.price,inv,r[i].time+(long)p.period_seconds*(long)p.signal_expiry_bars,target,sr==QSMC_SWEEP_REJECTION?QSMC_DETECT_SWEEP_REJECTION:QSMC_DETECT_SWEEP_ACCEPTANCE);m_liq_bias=d;}}
// PDH/PDL use broker-server calendar dates (00:00 server time); latest completed prior calendar date found in loaded data.
if(QSMC_Liquidity::PDH_PDL(r,i+1,m_pdh,m_pdl)){if(r[i].high>m_pdh&&r[i].close<m_pdh){RegisterSignal(QSMC_BIAS_BEAR,r[i].time,r[i].time,m_pdh,m_pdh+p.equal_tolerance,r[i].time+(long)p.period_seconds*(long)p.signal_expiry_bars,CheckedTarget(m_pdh,m_pdh+p.equal_tolerance,QSMC_BIAS_BEAR,p.point),QSMC_DETECT_PDH);m_liq_bias=QSMC_BIAS_BEAR;}if(r[i].low<m_pdl&&r[i].close>m_pdl){RegisterSignal(QSMC_BIAS_BULL,r[i].time,r[i].time,m_pdl,m_pdl-p.equal_tolerance,r[i].time+(long)p.period_seconds*(long)p.signal_expiry_bars,CheckedTarget(m_pdl,m_pdl-p.equal_tolerance,QSMC_BIAS_BULL,p.point),QSMC_DETECT_PDL);m_liq_bias=QSMC_BIAS_BULL;}}
QSMC_Zone z;
if(QSMC_Zones::DetectFVG(r,i,z)&&m_zones.Add(z.kind,z.direction,z.event_time,z.available_time,z.low,z.high,z.invalidation,r[i].time+(long)p.period_seconds*(long)p.signal_expiry_bars)){RegisterSignal(z.direction,z.event_time,z.available_time,QSMC_Math::Lerp(z.low,z.high,.5),z.invalidation,r[i].time+(long)p.period_seconds*(long)p.signal_expiry_bars,CheckedTarget(QSMC_Math::Lerp(z.low,z.high,.5),z.invalidation,z.direction,p.point),QSMC_DETECT_FVG,z.low,z.high);m_zone_bias=z.direction;}
if(QSMC_Zones::DetectOB(r,i,MathMax(3,p.swing_left),z)&&m_zones.Add(z.kind,z.direction,z.event_time,z.available_time,z.low,z.high,z.invalidation,r[i].time+(long)p.period_seconds*(long)p.signal_expiry_bars)){RegisterSignal(z.direction,z.event_time,z.available_time,QSMC_Math::Lerp(z.low,z.high,.5),z.invalidation,r[i].time+(long)p.period_seconds*(long)p.signal_expiry_bars,CheckedTarget(QSMC_Math::Lerp(z.low,z.high,.5),z.invalidation,z.direction,p.point),QSMC_DETECT_OB,z.low,z.high);m_zone_bias=z.direction;}
m_zones.Update(r[i]);
if(p.temporal_half_life_seconds>0){if(!m_zones.CanDecay(r[i].time,p.temporal_half_life_seconds))m_evaluation_failed=true;else m_zones.Decay(r[i].time,p.temporal_half_life_seconds);}
evaluation.bar=r[i];if(i>0)evaluation.previous=r[i-1];else evaluation.previous=r[i];
evaluation.asof=r[i].time;evaluation.price=r[i].close;evaluation.period_seconds=p.period_seconds;
evaluation.approach_distance=p.approach_distance;evaluation.touch_distance=p.equal_tolerance;
if(i>0){if(!m_signals.CanUpdate(evaluation))m_evaluation_failed=true;else m_signals.Update(evaluation);}
if(!QSMC_TX_ALLOW("registry_staged"))return false;
m_last_processed=r[i].time;
did=true;
}
return did&&!m_evaluation_failed;
}
public:
// Decision (spec 7). Uses the pre-existing Assemble +-3 confluence threshold
// (no new arbitrary thresholds); higher_tf feeds Assemble's fourth slot
// (NEUTRAL when no multi-timeframe context is available). WATCH always names
// the exact pending event; bias outputs never imply an entry - bias != setup
// != entry readiness. The tally governs: a contrary higher-timeframe only
// forces WATCH when the confluence itself is inconclusive.
QSMC_DecisionState Decide(const QSMC_Bias higher_tf=QSMC_BIAS_NEUTRAL){
QSMC_DecisionState d;
d.output=QSMC_DECISION_NO_CLEAR_SETUP;
d.bias=QSMC_BIAS_NEUTRAL;
d.score=0;
d.reason="";
if(!QSMC_ValidBias(higher_tf)){d.reason="invalid higher-timeframe bias";return d;}
int verdict=QSMC_Decision::Assemble(m_bias,m_liq_bias,m_zone_bias,higher_tf,d.score);
if(verdict>0){
d.output=QSMC_DECISION_BUY_BIAS;
d.bias=QSMC_BIAS_BULL;
d.reason="bullish confluence (structure"+(m_liq_bias==QSMC_BIAS_BULL?"+liquidity":"")+(m_zone_bias==QSMC_BIAS_BULL?"+zones":"")+(higher_tf==QSMC_BIAS_BULL?"+htf":"")+") score "+IntegerToString(d.score);
return d;
}
if(verdict<0){
d.output=QSMC_DECISION_SELL_BIAS;
d.bias=QSMC_BIAS_BEAR;
d.reason="bearish confluence (structure"+(m_liq_bias==QSMC_BIAS_BEAR?"+liquidity":"")+(m_zone_bias==QSMC_BIAS_BEAR?"+zones":"")+(higher_tf==QSMC_BIAS_BEAR?"+htf":"")+") score "+IntegerToString(d.score);
return d;
}
// Local structure contradicts the higher timeframe and the tally is not
// conclusive: wait for agreement instead of reporting a bare level wait.
if(higher_tf!=QSMC_BIAS_NEUTRAL&&m_bias!=QSMC_BIAS_NEUTRAL&&higher_tf!=m_bias){
d.output=QSMC_DECISION_WATCH;
d.reason="waiting for higher-timeframe agreement: local "+(m_bias==QSMC_BIAS_BULL?"bullish":"bearish")+" vs higher-timeframe "+(higher_tf==QSMC_BIAS_BULL?"bullish":"bearish");
return d;
}
// Insufficient confluence: explain exactly what the engine is waiting for.
if(m_last_high>0){
d.output=QSMC_DECISION_WATCH;
d.reason="waiting for close above swing high "+DoubleToString(m_last_high,_Digits);
return d;
}
if(m_last_low>0){
d.output=QSMC_DECISION_WATCH;
d.reason="waiting for close below swing low "+DoubleToString(m_last_low,_Digits);
return d;
}
int pending=0;
for(int i=0;i<m_signals.Count();i++)if(m_signals.Get(i).state<QSMC_SIGNAL_INVALIDATED)pending++;
if(pending>0){
d.output=QSMC_DECISION_WATCH;
d.reason="waiting for confirmation on "+IntegerToString(pending)+" active signal(s), confluence score "+IntegerToString(d.score);
return d;
}
d.output=QSMC_DECISION_NO_CLEAR_SETUP;
d.reason="no pending structure, no active signals, confluence score "+IntegerToString(d.score);
return d;
}
};
#endif
