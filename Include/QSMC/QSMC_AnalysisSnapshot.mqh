#ifndef QSMC_ANALYSISSNAPSHOT_MQH
#define QSMC_ANALYSISSNAPSHOT_MQH
#include "QSMC_Types.mqh"
#include "QSMC_SvpDecision.mqh"
#include "QSMC_SvpMTF.mqh"
#include "QSMC_SvpSession.mqh"
#include "QSMC_SvpRegime.mqh"
#include "QSMC_SvpVolumeProfile.mqh"
#include "QSMC_SvpAOI.mqh"
#include "QSMC_SvpSmcX.mqh"
// Policy A, approved 2026-12-20. Registry consumes the input stage of this
// SAME evaluation object. Only Engine.Decide supplies the final decision.
// After publication all views take const references; no view re-decides.
// This is an analytical data contract, not an order/execution instruction.
struct QSMC_Readiness {int detected;int watching;int approaching;int zone_touched;int awaiting_confirmation;int confirmed_active;int active_total;};
// Distinct quote-price distances, derived once from this evaluation's
// canonical closed close. Zero invalidation retains the legacy absent sentinel.
struct QSMC_SignalDistances {ulong signal_id;double trigger;double invalidation;bool trigger_ready;bool invalidation_ready;};
void QSMC_ReferenceDistances(const QSMC_Signal &x,const double price,QSMC_SignalDistances &o){
o.signal_id=x.id;o.trigger=0;o.invalidation=0;
o.trigger_ready=MathIsValidNumber(price)&&MathIsValidNumber(x.level)&&MathIsValidNumber(price-x.level);
if(o.trigger_ready)o.trigger=MathAbs(price-x.level);
o.invalidation_ready=x.invalidation!=0&&MathIsValidNumber(price)&&MathIsValidNumber(x.invalidation)&&MathIsValidNumber(price-x.invalidation);
if(o.invalidation_ready)o.invalidation=MathAbs(price-x.invalidation);
}
struct SAnalysisSnapshot {
int schema_version;string evaluation_id;bool published;bool valid;
QSMC_ContextOutcome mtf_outcome,v170_outcome;
string symbol;int digits;double point;int period_seconds;
datetime asof;datetime available_at;datetime history_start;double price;string price_source;
MqlRates bar;MqlRates previous;double approach_distance;double touch_distance;
double atr;bool atr_ready;bool context_ready;string unavailable_reason;
bool mtf_ready;bool peer_requested;bool peer_ready;bool context_pending;
QSMC_DecisionState decision;QSMC_Bias structure_bias,zone_bias,liquidity_bias;
int contrib_structure,contrib_zone,contrib_liquidity,contrib_htf;
// Always0. Counts are lifecycle readiness, NOT additional score factors.
int confirmed_trigger_score;QSMC_Readiness readiness;QSMC_MTFSnapshot mtf;
QSMC_StructureEvent last_event;datetime last_event_time;
double confirmed_high,confirmed_low,active_high,active_low;QSMC_SwingKind high_class,low_class;
double pdh,pdl;QSMC_SessionLevels sessions;QSMC_Regime regime;double regime_ratio;
QSMC_VolumeProfile volume_profile;QSMC_AOIResult aoi;QSMC_Features features;
bool diagnostic_tree_ready;QSMC_Bias diagnostic_tree_bias;
QSMC_Zone zones[];QSMC_Signal signals[];QSMC_SignalDistances signal_distances[];QSMC_LiquidityLevel levels[];
string narrative;
};
// Validate the diagnostic facts actually copied into a publication, in
// addition to the full V170 finite check at the construction boundary.
bool QSMC_ValidPublishedContext(const QSMC_SessionLevels &s,const QSMC_VolumeProfile &v,const QSMC_Regime regime,const double ratio){
if(s.day_start<0||regime<QSMC_REGIME_UNKNOWN||regime>QSMC_REGIME_EXPANSION||!MathIsValidNumber(ratio)||ratio<0)return false;
if(!MathIsValidNumber(s.asia_high)||!MathIsValidNumber(s.asia_low)||!MathIsValidNumber(s.london_high)||!MathIsValidNumber(s.london_low)||!MathIsValidNumber(s.ny_high)||!MathIsValidNumber(s.ny_low)||!MathIsValidNumber(s.pdh)||!MathIsValidNumber(s.pdl))return false;
if((s.asia_ready&&s.asia_low>s.asia_high)||(s.london_ready&&s.london_low>s.london_high)||(s.ny_ready&&s.ny_low>s.ny_high)||(s.prior_day_ready&&s.pdl>s.pdh))return false;
if(!MathIsValidNumber(v.poc)||!MathIsValidNumber(v.value_area_low)||!MathIsValidNumber(v.value_area_high)||!MathIsValidNumber(v.total_volume))return false;
if(!v.valid)return v.poc==0&&v.value_area_low==0&&v.value_area_high==0&&v.total_volume==0&&v.bins==0;
return v.bins>=2&&v.bins<=QSMC_MAX_PROFILE_BINS&&v.total_volume>0&&v.value_area_low<v.value_area_high&&v.poc>=v.value_area_low&&v.poc<=v.value_area_high&&MathIsValidNumber(v.value_area_high-v.value_area_low);
}
// Shared fail-closed view/publication boundary. Finite sentinels remain
// explicit finite values; externally forged typed snapshots are not trusted.
bool QSMC_ValidSnapshotFacts(const SAnalysisSnapshot &o){
if(!QSMC_SmcX::Valid(o.features)||(o.v170_outcome==QSMC_CONTEXT_UNAVAILABLE&&!QSMC_SmcX::Empty(o.features)))return false;
if(!QSMC_PublicationEligible(o.mtf_outcome)||!QSMC_PublicationEligible(o.v170_outcome)||!QSMC_MTF::PublicationValid(o.mtf,o.mtf_outcome,o.asof))return false;
if(o.context_ready!=(o.v170_outcome==QSMC_CONTEXT_READY)||!QSMC_ValidPublishedContext(o.sessions,o.volume_profile,o.regime,o.regime_ratio))return false;
if(o.peer_requested&&o.peer_ready&&o.v170_outcome!=QSMC_CONTEXT_READY)return false;
// This is a derived availability fact, not independent caller metadata.
if(o.context_pending!=(!o.context_ready||!o.mtf_ready||(o.peer_requested&&!o.peer_ready)))return false;
if(o.mtf_ready!=(o.mtf.d1.ready&&o.mtf.h4.ready&&o.mtf.h1.ready&&o.mtf.m15.ready&&o.mtf.m5.ready))return false;
if(o.v170_outcome==QSMC_CONTEXT_UNAVAILABLE&&(o.sessions.asia_ready||o.sessions.london_ready||o.sessions.ny_ready||o.sessions.prior_day_ready||o.sessions.day_start!=0||o.sessions.asia_high!=0||o.sessions.asia_low!=0||o.sessions.london_high!=0||o.sessions.london_low!=0||o.sessions.ny_high!=0||o.sessions.ny_low!=0||o.sessions.pdh!=0||o.sessions.pdl!=0||o.volume_profile.valid||o.volume_profile.poc!=0||o.volume_profile.value_area_high!=0||o.volume_profile.value_area_low!=0||o.volume_profile.total_volume!=0||o.volume_profile.bins!=0||o.regime!=QSMC_REGIME_UNKNOWN||o.regime_ratio!=0||o.diagnostic_tree_ready||o.diagnostic_tree_bias!=QSMC_BIAS_NEUTRAL))return false;
if(!o.valid||o.schema_version!=2||o.digits<0||o.digits>16||o.period_seconds<=0||o.point<=0||o.approach_distance<0||o.touch_distance<0||o.atr<0||!QSMC_ValidRate(o.bar)||!QSMC_ValidRate(o.previous)||o.previous.time>=o.bar.time||o.asof!=o.bar.time||o.price!=o.bar.close||o.available_at<o.asof||!QSMC_MTF::Valid(o.mtf))return false;
if(!MathIsValidNumber(o.point))return false;
if(!MathIsValidNumber(o.price))return false;
if(!MathIsValidNumber(o.approach_distance))return false;
if(!MathIsValidNumber(o.touch_distance))return false;
if(!MathIsValidNumber(o.atr))return false;
if(!MathIsValidNumber(o.confirmed_high))return false;
if(!MathIsValidNumber(o.confirmed_low))return false;
if(!MathIsValidNumber(o.active_high))return false;
if(!MathIsValidNumber(o.active_low))return false;
if(!MathIsValidNumber(o.pdh))return false;
if(!MathIsValidNumber(o.pdl))return false;
if(!MathIsValidNumber(o.regime_ratio))return false;
if(!MathIsValidNumber(o.volume_profile.poc))return false;
if(!MathIsValidNumber(o.volume_profile.value_area_high))return false;
if(!MathIsValidNumber(o.volume_profile.value_area_low))return false;
if(!MathIsValidNumber(o.volume_profile.total_volume))return false;
if(!MathIsValidNumber(o.aoi.distance))return false;
if(!MathIsValidNumber(o.aoi.score))return false;
if(!MathIsValidNumber(o.sessions.asia_high))return false;
if(!MathIsValidNumber(o.sessions.asia_low))return false;
if(!MathIsValidNumber(o.sessions.london_high))return false;
if(!MathIsValidNumber(o.sessions.london_low))return false;
if(!MathIsValidNumber(o.sessions.ny_high))return false;
if(!MathIsValidNumber(o.sessions.ny_low))return false;
if(!MathIsValidNumber(o.sessions.pdh))return false;
if(!MathIsValidNumber(o.sessions.pdl))return false;

if(!QSMC_ValidBias(o.structure_bias)||!QSMC_ValidBias(o.zone_bias)||!QSMC_ValidBias(o.liquidity_bias)||!QSMC_ValidBias(o.decision.bias)||!QSMC_ValidBias(o.diagnostic_tree_bias)||o.decision.output<QSMC_DECISION_NO_CLEAR_SETUP||o.decision.output>QSMC_DECISION_SELL_BIAS||o.decision.score< -5||o.decision.score>5||o.confirmed_trigger_score!=0)return false;
if(o.contrib_structure!=2*(int)o.structure_bias||o.contrib_zone!=(int)o.zone_bias||o.contrib_liquidity!=(int)o.liquidity_bias||o.contrib_htf!=(int)o.mtf.bias)return false;
if(o.aoi.found&&(o.aoi.zone_index<0||o.aoi.zone_index>=ArraySize(o.zones)||o.aoi.score<0||o.aoi.score>1||o.aoi.distance<0))return false;
if(!o.aoi.found&&o.aoi.zone_index!=-1)return false;
if(ArraySize(o.zones)>QSMC_MAX_ZONES||ArraySize(o.signals)>QSMC_MAX_SIGNALS||ArraySize(o.levels)>QSMC_MAX_LIQUIDITY||ArraySize(o.signals)!=ArraySize(o.signal_distances))return false;
for(int i=0;i<ArraySize(o.zones);i++)if(!QSMC_ValidZoneFacts(o.zones[i])||o.zones[i].available_time>o.asof)return false;
for(int i=0;i<ArraySize(o.signals);i++){
if(!QSMC_ValidSignalFacts(o.signals[i])||o.signals[i].available_time>o.asof)return false;
if(o.signal_distances[i].signal_id!=o.signals[i].id||!MathIsValidNumber(o.signal_distances[i].trigger)||o.signal_distances[i].trigger<0||!MathIsValidNumber(o.signal_distances[i].invalidation)||o.signal_distances[i].invalidation<0)return false;
}
for(int i=0;i<ArraySize(o.levels);i++)if(o.levels[i].id==0||!MathIsValidNumber(o.levels[i].price)||o.levels[i].event_time<=0||o.levels[i].available_time<o.levels[i].event_time||o.levels[i].available_time>o.asof||o.levels[i].state<QSMC_LIQ_ACTIVE||o.levels[i].state>QSMC_LIQ_INVALIDATED)return false;
return true;
}
void QSMC_ResetAnalysisSnapshot(SAnalysisSnapshot &o){
o.schema_version=2;o.evaluation_id="";o.published=false;o.valid=false;ZeroMemory(o.features);
o.mtf_outcome=QSMC_CONTEXT_UNAVAILABLE;o.v170_outcome=QSMC_CONTEXT_UNAVAILABLE;
o.symbol="";o.digits=0;o.point=0;o.period_seconds=0;
o.asof=0;o.available_at=0;o.history_start=0;o.price=0;o.price_source="LAST_CLOSED_CLOSE";
ZeroMemory(o.bar);ZeroMemory(o.previous);o.approach_distance=0;o.touch_distance=0;
o.mtf_ready=false;o.peer_requested=false;o.peer_ready=false;o.context_pending=true;
o.atr=0;o.atr_ready=false;o.context_ready=false;o.unavailable_reason="not evaluated";
o.decision.output=QSMC_DECISION_NO_CLEAR_SETUP;o.decision.bias=QSMC_BIAS_NEUTRAL;o.decision.score=0;o.decision.reason="unavailable";
o.structure_bias=QSMC_BIAS_NEUTRAL;o.zone_bias=QSMC_BIAS_NEUTRAL;o.liquidity_bias=QSMC_BIAS_NEUTRAL;
o.contrib_structure=0;o.contrib_zone=0;o.contrib_liquidity=0;o.contrib_htf=0;o.confirmed_trigger_score=0;
ZeroMemory(o.readiness);ZeroMemory(o.mtf);o.last_event=QSMC_EVENT_NONE;o.last_event_time=0;
o.confirmed_high=0;o.confirmed_low=0;o.active_high=0;o.active_low=0;o.high_class=QSMC_SWING_NONE;o.low_class=QSMC_SWING_NONE;
o.pdh=0;o.pdl=0;ZeroMemory(o.sessions);o.regime=QSMC_REGIME_UNKNOWN;o.regime_ratio=0;ZeroMemory(o.volume_profile);
o.aoi.found=false;o.aoi.zone_index=-1;o.aoi.distance=DBL_MAX;o.aoi.score=0;
o.diagnostic_tree_ready=false;o.diagnostic_tree_bias=QSMC_BIAS_NEUTRAL;
ArrayResize(o.zones,0);ArrayResize(o.signals,0);ArrayResize(o.signal_distances,0);ArrayResize(o.levels,0);o.narrative="";
}
#endif
