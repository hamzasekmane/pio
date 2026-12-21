#ifndef QSMC_ANALYSIS_MQH
#define QSMC_ANALYSIS_MQH
#include "QSMC_AnalysisSnapshot.mqh"
#include "QSMC_SvpEngine.mqh"
#include "QSMC_SvpV170.mqh"
#include "QSMC_SvpNarrative.mqh"
namespace QSMC_Analysis {
// The ONLY publication boundary. It copies engine-owned causal state and
// calls Engine.Decide exactly once. Missing context is labeled, not scored.
// The MTF aggregate retains its existing neutral-abstention policy.
bool Build(CQSMCEngine &engine,const QSMC_MTFSnapshot &mtf,const QSMC_V170Snapshot &v170,
const MqlRates &tail[],const int n,const int atr_period,const QSMC_EngineParams &p,
const string symbol,const int digits,const double point,SAnalysisSnapshot &result,
const QSMC_ContextOutcome mtf_outcome,const QSMC_ContextOutcome v170_outcome){
// Outcomes are mandatory. Retained inputs are read ONLY for READY. Expected
// optional absence publishes fresh labeled absence; rejection preserves result.
if(!QSMC_PublicationEligible(mtf_outcome)||!QSMC_PublicationEligible(v170_outcome))return false;
QSMC_MTFSnapshot current_mtf;ZeroMemory(current_mtf);
QSMC_V170Snapshot current_v170;ZeroMemory(current_v170);
if(mtf_outcome==QSMC_CONTEXT_READY)current_mtf=mtf;
if(v170_outcome==QSMC_CONTEXT_READY){if(!v170.valid||!QSMC_V170::Finite(v170))return false;current_v170=v170;}
SAnalysisSnapshot o;QSMC_ResetAnalysisSnapshot(o);
o.mtf_outcome=mtf_outcome;o.v170_outcome=v170_outcome;
o.history_start=result.history_start;o.peer_requested=result.peer_requested;
// Requested feed is input intent; readiness is a CURRENT derived fact, never
// inherited from a retained result after an unavailable/rejected attempt.
o.peer_ready=!o.peer_requested||(v170_outcome==QSMC_CONTEXT_READY&&current_v170.smt.available);
o.published=false;o.valid=false;
if(n<2||n>ArraySize(tail)||atr_period<1||digits<0||digits>16||!MathIsValidNumber(point)||point<=0||p.period_seconds<=0){QSMC_ResetAnalysisSnapshot(o);o.unavailable_reason="invalid evaluation inputs";return false;}
if(!QSMC_ValidateRates(tail,n,2)){QSMC_ResetAnalysisSnapshot(o);o.unavailable_reason="invalid closed price data";return false;}
if(!QSMC_ValidateEngineParams(p)||!QSMC_MTF::PublicationValid(current_mtf,mtf_outcome,tail[n-1].time)||(current_v170.valid&&!QSMC_V170::Finite(current_v170))||tail[n-1].time>9223372036854775807-p.period_seconds)return false;
o.symbol=symbol;o.digits=digits;o.point=point;o.period_seconds=p.period_seconds;
o.bar=tail[n-1];o.previous=tail[n-2];o.asof=o.bar.time;o.available_at=o.asof+p.period_seconds;
if(o.history_start==0)o.history_start=tail[0].time;
o.price=o.bar.close;o.price_source="LAST_CLOSED_CLOSE";
o.evaluation_id=symbol+"|"+IntegerToString(p.period_seconds)+"|"+(string)o.asof;
o.approach_distance=p.approach_distance;o.touch_distance=p.equal_tolerance;
o.atr=0;o.atr_ready=false;
if((long)n>(long)atr_period+1)o.atr_ready=QSMC_Math::ATR_SMA(tail,n-atr_period,atr_period,o.atr)&&MathIsValidNumber(o.atr)&&o.atr>0;
if(!o.atr_ready)o.atr=0;
o.mtf=current_mtf;
o.mtf_ready=current_mtf.d1.ready&&current_mtf.h4.ready&&current_mtf.h1.ready&&current_mtf.m15.ready&&current_mtf.m5.ready;
// Preserve approved Engine policy, including neutral/missing HTF semantics.
o.decision=engine.Decide(current_mtf.bias);
o.structure_bias=engine.StructureBias();o.zone_bias=engine.ZoneBias();o.liquidity_bias=engine.LiquidityBias();
o.contrib_structure=2*(int)o.structure_bias;o.contrib_zone=(int)o.zone_bias;o.contrib_liquidity=(int)o.liquidity_bias;o.contrib_htf=(int)current_mtf.bias;
o.confirmed_trigger_score=0;o.readiness=engine.Readiness();
o.last_event=engine.LastStructureEvent();o.last_event_time=engine.LastStructureTime();
o.confirmed_high=engine.LastConfirmedHigh();o.confirmed_low=engine.LastConfirmedLow();
o.active_high=engine.ActiveHigh();o.active_low=engine.ActiveLow();o.high_class=engine.HighClass();o.low_class=engine.LowClass();
o.pdh=engine.PriorDayHigh();o.pdl=engine.PriorDayLow();
int nz=engine.ZoneCount(),ns=engine.SignalCount(),nl=engine.LevelCount();
if(ArrayResize(o.zones,nz)!=nz)return false;for(int i=0;i<nz;i++)o.zones[i]=engine.ZoneAt(i);
if(ArrayResize(o.signals,ns)!=ns||ArrayResize(o.signal_distances,ns)!=ns)return false;
for(int i=0;i<ns;i++){o.signals[i]=engine.SignalAt(i);QSMC_ReferenceDistances(o.signals[i],o.price,o.signal_distances[i]);}
if(ArrayResize(o.levels,nl)!=nl)return false;for(int i=0;i<nl;i++)o.levels[i]=engine.LevelAt(i);
// Never reuse context subfields when Evaluate returned false. Local analysis
// may still be valid; optional context/ATR readiness is separate and visible.
o.context_ready=current_v170.valid;ZeroMemory(o.sessions);ZeroMemory(o.volume_profile);
o.regime=QSMC_REGIME_UNKNOWN;o.regime_ratio=0;o.diagnostic_tree_ready=false;o.diagnostic_tree_bias=QSMC_BIAS_NEUTRAL;
if(o.context_ready){o.features=current_v170.features;o.sessions=current_v170.sessions;o.volume_profile=current_v170.volume_profile;o.regime=current_v170.regime;o.regime_ratio=current_v170.regime_ratio;o.diagnostic_tree_ready=true;o.diagnostic_tree_bias=current_v170.tree_bias;}
o.context_pending=!o.context_ready||!o.mtf_ready||(o.peer_requested&&!o.peer_ready);
o.unavailable_reason="";
if(!o.context_ready)o.unavailable_reason="optional V170 context unavailable";
if(!o.atr_ready)o.unavailable_reason=o.unavailable_reason+(StringLen(o.unavailable_reason)>0?"; ":"")+"ATR unavailable";
if(!o.mtf_ready)o.unavailable_reason=o.unavailable_reason+(StringLen(o.unavailable_reason)>0?"; ":"")+"MTF context incomplete (neutral abstention for missing frames)";
if(o.peer_requested&&!o.peer_ready)o.unavailable_reason=o.unavailable_reason+(StringLen(o.unavailable_reason)>0?"; ":"")+"peer context unavailable";
// Preserve legacy AOI fallback scaling until the separately tested distance
// mode migration. It does not affect the authoritative decision score.
bool active_zone=false;for(int i=0;i<nz;i++)if(o.zones[i].state<QSMC_ZONE_MITIGATED)active_zone=true;
if(!QSMC_AOI::Nearest(o.zones,nz,o.price,o.atr_ready?o.atr:1.0,o.aoi)&&active_zone)return false;
o.valid=true;if(!QSMC_ValidSnapshotFacts(o)||!QSMC_TX_ALLOW("snapshot_constructed"))return false;
o.narrative=QSMC_Narrative::Build(o);if(StringLen(o.narrative)==0)return false;
o.published=true;result=o;return true;
}
// Removed publication authority from the payload-only legacy API. Its signature
// remains source-compatible, but false means NO new publication and NO mutation.
// Migrate to the overload with explicit outcomes; never guess from valid/ready.
bool Build(CQSMCEngine &engine,const QSMC_MTFSnapshot &mtf,const QSMC_V170Snapshot &v170,
const MqlRates &tail[],const int n,const int atr_period,const QSMC_EngineParams &p,
const string symbol,const int digits,const double point,SAnalysisSnapshot &result){return false;}
}
#endif
