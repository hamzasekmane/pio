#ifndef QSMC_SVPENGINE_MQH
#define QSMC_SVPENGINE_MQH
#include "QSMC_Types.mqh"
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
// M-3: single home for the Register target expression. Was inlined at every
// registration site (8 copies, 4 of them through a degenerate constant
// comparison like (QSMC_BIAS_BEAR==QSMC_BIAS_BULL) that happened to evaluate
// to the correct sign). Behaviour is bit-identical to those copies.
double QSMC_TargetFor(const double level,const double invalidation,const QSMC_Bias dir,const double point){return level+(dir==QSMC_BIAS_BULL?1:-1)*MathMax(point,MathAbs(level-invalidation)*2);}
// Entry-readiness / confirmation counts (spec 4/7 keep bias, setup quality,
// entry readiness and confirmation separate - this is the raw lifecycle
// census, no thresholds, no scoring).
struct QSMC_Readiness {int detected;int watching;int approaching;int zone_touched;int awaiting_confirmation;int confirmed_active;int active_total;};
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
datetime m_last_processed;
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
void ResetState(){
m_last_processed=0;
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
if(closed<1)return false;
int first=0;
if(m_last_processed>0)while(first<closed&&r[first].time<=m_last_processed)first++;
bool did=false;
for(int i=first;i<closed;i++){if(r[i].time<=m_last_processed)continue;
int pivot=i-p.swing_right;if(pivot>=p.swing_left){QSMC_Swing sw;if(QSMC_Core::ConfirmSwing(r,pivot,p.swing_left,p.swing_right,sw)){if(sw.is_high){m_high_class=(m_prev_high_sw.event_time>0&&m_prev_high_sw.is_high)?QSMC_Core::ClassifySwing(sw,m_prev_high_sw):QSMC_SWING_NONE;m_prev_high_sw=sw;m_prior_high=m_last_high;m_last_high=sw.price;m_high_event=sw.event_time;m_liquidity.Add(sw.price,true,sw.event_time,sw.available_time,p.equal_tolerance);if(m_prior_high>0&&MathAbs(sw.price-m_prior_high)<=p.equal_tolerance){double mid=(sw.price+m_prior_high)*0.5;m_signals.Register(QSMC_BIAS_BEAR,sw.event_time,sw.available_time,mid,sw.price+p.equal_tolerance,r[i].time+p.period_seconds*p.signal_expiry_bars,QSMC_TargetFor(mid,sw.price+p.equal_tolerance,QSMC_BIAS_BEAR,p.point),QSMC_DETECT_EQUAL_LEVEL);m_liq_bias=QSMC_BIAS_BEAR;}}else{m_low_class=(m_prev_low_sw.event_time>0&&!m_prev_low_sw.is_high)?QSMC_Core::ClassifySwing(sw,m_prev_low_sw):QSMC_SWING_NONE;m_prev_low_sw=sw;m_prior_low=m_last_low;m_last_low=sw.price;m_low_event=sw.event_time;m_liquidity.Add(sw.price,false,sw.event_time,sw.available_time,p.equal_tolerance);if(m_prior_low>0&&MathAbs(sw.price-m_prior_low)<=p.equal_tolerance){double mid=(sw.price+m_prior_low)*0.5;m_signals.Register(QSMC_BIAS_BULL,sw.event_time,sw.available_time,mid,sw.price-p.equal_tolerance,r[i].time+p.period_seconds*p.signal_expiry_bars,QSMC_TargetFor(mid,sw.price-p.equal_tolerance,QSMC_BIAS_BULL,p.point),QSMC_DETECT_EQUAL_LEVEL);m_liq_bias=QSMC_BIAS_BULL;}}}}
// Determine both break evidences against the same prior bias. Only a fresh close-cross can emit; simultaneous breaks are resolved by EvaluateBreaks (ambiguous => no event).
bool crossH=m_last_high>0&&i>0&&r[i-1].close<=m_last_high&&r[i].close>m_last_high;
bool crossL=m_last_low>0&&i>0&&r[i-1].close>=m_last_low&&r[i].close<m_last_low;
QSMC_StructureEvidence ev=QSMC_Core::EvaluateBreaks(r[i],crossH?m_last_high:0,m_high_event,crossL?m_last_low:0,m_low_event,m_bias);
if(ev.selected.event!=QSMC_EVENT_NONE){m_bias=ev.selected.bias;m_last_structure_event=ev.selected.event;m_last_structure_time=ev.selected.event_time;double inv=m_bias==QSMC_BIAS_BULL?m_last_low:m_last_high;m_signals.Register(m_bias,ev.selected.event_time,ev.selected.available_time,ev.selected.level,inv,r[i].time+p.period_seconds*p.signal_expiry_bars,QSMC_TargetFor(ev.selected.level,inv,m_bias,p.point),ev.selected.event==QSMC_EVENT_BOS?QSMC_DETECT_BOS:(ev.selected.event==QSMC_EVENT_CHOCH?QSMC_DETECT_CHOCH:QSMC_DETECT_MSS));if(crossH)m_last_high=0;if(crossL)m_last_low=0;}
// Liquidity levels transition once. Only the transition bar emits a corresponding signal.
for(int li=0;li<m_liquidity.Count();li++){QSMC_SweepResult sr;if(m_liquidity.Process(li,r[i],sr)){QSMC_LiquidityLevel ll=m_liquidity.Get(li);QSMC_Bias d;if(ll.is_high)d=(sr==QSMC_SWEEP_REJECTION?QSMC_BIAS_BEAR:QSMC_BIAS_BULL);else d=(sr==QSMC_SWEEP_REJECTION?QSMC_BIAS_BULL:QSMC_BIAS_BEAR);double inv=ll.price+(d==QSMC_BIAS_BULL?-p.equal_tolerance:p.equal_tolerance);double target=QSMC_TargetFor(ll.price,inv,d,p.point);m_signals.Register(d,r[i].time,r[i].time,ll.price,inv,r[i].time+p.period_seconds*p.signal_expiry_bars,target,sr==QSMC_SWEEP_REJECTION?QSMC_DETECT_SWEEP_REJECTION:QSMC_DETECT_SWEEP_ACCEPTANCE);m_liq_bias=d;}}
// PDH/PDL use broker-server calendar dates (00:00 server time); latest completed prior calendar date found in loaded data.
if(QSMC_Liquidity::PDH_PDL(r,i+1,m_pdh,m_pdl)){if(r[i].high>m_pdh&&r[i].close<m_pdh){m_signals.Register(QSMC_BIAS_BEAR,r[i].time,r[i].time,m_pdh,m_pdh+p.equal_tolerance,r[i].time+p.period_seconds*p.signal_expiry_bars,QSMC_TargetFor(m_pdh,m_pdh+p.equal_tolerance,QSMC_BIAS_BEAR,p.point),QSMC_DETECT_PDH);m_liq_bias=QSMC_BIAS_BEAR;}if(r[i].low<m_pdl&&r[i].close>m_pdl){m_signals.Register(QSMC_BIAS_BULL,r[i].time,r[i].time,m_pdl,m_pdl-p.equal_tolerance,r[i].time+p.period_seconds*p.signal_expiry_bars,QSMC_TargetFor(m_pdl,m_pdl-p.equal_tolerance,QSMC_BIAS_BULL,p.point),QSMC_DETECT_PDL);m_liq_bias=QSMC_BIAS_BULL;}}
QSMC_Zone z;
if(QSMC_Zones::DetectFVG(r,i,z)&&m_zones.Add(z.kind,z.direction,z.event_time,z.available_time,z.low,z.high,z.invalidation,r[i].time+p.period_seconds*p.signal_expiry_bars)){m_signals.Register(z.direction,z.event_time,z.available_time,(z.low+z.high)*0.5,z.invalidation,r[i].time+p.period_seconds*p.signal_expiry_bars,QSMC_TargetFor((z.low+z.high)*0.5,z.invalidation,z.direction,p.point),QSMC_DETECT_FVG,z.low,z.high);m_zone_bias=z.direction;}
if(QSMC_Zones::DetectOB(r,i,MathMax(3,p.swing_left),z)&&m_zones.Add(z.kind,z.direction,z.event_time,z.available_time,z.low,z.high,z.invalidation,r[i].time+p.period_seconds*p.signal_expiry_bars)){m_signals.Register(z.direction,z.event_time,z.available_time,(z.low+z.high)*0.5,z.invalidation,r[i].time+p.period_seconds*p.signal_expiry_bars,QSMC_TargetFor((z.low+z.high)*0.5,z.invalidation,z.direction,p.point),QSMC_DETECT_OB,z.low,z.high);m_zone_bias=z.direction;}
m_zones.Update(r[i]);
if(p.temporal_half_life_seconds>0)m_zones.Decay(r[i].time,p.temporal_half_life_seconds);
if(i>0)m_signals.Update(r[i],r[i-1],p.approach_distance,p.equal_tolerance);
m_last_processed=r[i].time;
did=true;
}
return did;
}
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
