#ifndef QSMC_SVPV170_MQH
#define QSMC_SVPV170_MQH
#include "QSMC_Types.mqh"
#include "QSMC_ContextOutcome.mqh"
#include "QSMC_Math.mqh"
#include "QSMC_SvpSession.mqh"
#include "QSMC_SvpRegime.mqh"
#include "QSMC_SvpDelta.mqh"
#include "QSMC_SvpAuction.mqh"
#include "QSMC_SvpWyckoff.mqh"
#include "QSMC_SvpSMT.mqh"
#include "QSMC_SvpTimeCycles.mqh"
#include "QSMC_SvpNodes.mqh"
#include "QSMC_SvpMO.mqh"
#include "QSMC_SvpCtx.mqh"
#include "QSMC_SvpSmcX.mqh"
#include "QSMC_SvpConfluence.mqh"
#include "QSMC_SvpNarrative.mqh"
#include "QSMC_SvpFund.mqh"
#include "QSMC_SvpStrong.mqh"
#include "QSMC_SvpVolumeProfile.mqh"
#include "QSMC_SvpDecision.mqh"
#include "QSMC_SvpTree.mqh"
struct QSMC_V170Snapshot {QSMC_SessionLevels sessions;QSMC_Regime regime;double regime_ratio;QSMC_AuctionState auction;double auction_range_atr;QSMC_WyckoffResult wyckoff;QSMC_DeltaResult delta;QSMC_SMTResult smt;QSMC_TimeBucket hours[24];QSMC_NodeResult nodes;QSMC_VolumeProfile volume_profile;int decision;QSMC_MOResult midnight;QSMC_ContextResult context;QSMC_Features features;QSMC_Confluence confluence;QSMC_Bias tree_bias;double strength;string narrative;bool valid;};
// All opinions below are diagnostic context. The final scenario is copied
// only from Engine.Decide into SAnalysisSnapshot by QSMC_Analysis::Build.
namespace QSMC_V170 {
bool Finite(const QSMC_V170Snapshot &o){
if(!QSMC_SmcX::Valid(o.features))return false;
if(!MathIsValidNumber(o.regime_ratio))return false;
if(!MathIsValidNumber(o.auction_range_atr))return false;
if(!MathIsValidNumber(o.wyckoff.range_position))return false;
if(!MathIsValidNumber(o.delta.estimated_delta))return false;
if(!MathIsValidNumber(o.delta.cumulative_delta))return false;
if(!MathIsValidNumber(o.delta.absorption_score))return false;
if(!MathIsValidNumber(o.smt.primary_change))return false;
if(!MathIsValidNumber(o.smt.peer_change))return false;
if(!MathIsValidNumber(o.nodes.poc))return false;
if(!MathIsValidNumber(o.nodes.hvn))return false;
if(!MathIsValidNumber(o.nodes.lvn))return false;
if(!MathIsValidNumber(o.volume_profile.poc))return false;
if(!MathIsValidNumber(o.volume_profile.value_area_high))return false;
if(!MathIsValidNumber(o.volume_profile.value_area_low))return false;
if(!MathIsValidNumber(o.volume_profile.total_volume))return false;
if(!MathIsValidNumber(o.midnight.midnight_open))return false;
if(!MathIsValidNumber(o.midnight.distance))return false;
if(!MathIsValidNumber(o.context.avwap))return false;
if(!MathIsValidNumber(o.features.return_atr))return false;
if(!MathIsValidNumber(o.features.close_location))return false;
if(!MathIsValidNumber(o.features.range_percentile))return false;
if(!MathIsValidNumber(o.features.body_ratio))return false;
if(!MathIsValidNumber(o.confluence.score))return false;
if(!MathIsValidNumber(o.strength))return false;
if(!MathIsValidNumber(o.sessions.asia_high))return false;
if(!MathIsValidNumber(o.sessions.asia_low))return false;
if(!MathIsValidNumber(o.sessions.london_high))return false;
if(!MathIsValidNumber(o.sessions.london_low))return false;
if(!MathIsValidNumber(o.sessions.ny_high))return false;
if(!MathIsValidNumber(o.sessions.ny_low))return false;
if(!MathIsValidNumber(o.sessions.pdh))return false;
if(!MathIsValidNumber(o.sessions.pdl))return false;
for(int i=0;i<24;i++)if(!MathIsValidNumber(o.hours[i].mean_range)||!MathIsValidNumber(o.hours[i].mean_tick_volume))return false;
return QSMC_ValidBias(o.tree_bias)&&QSMC_ValidBias(o.confluence.bias)&&o.regime>=QSMC_REGIME_UNKNOWN&&o.regime<=QSMC_REGIME_EXPANSION;
}
// READY publishes a complete diagnostic result. Expected history/flat-range
// absence remains unavailable; eligible leaf rejection must never become0 facts.
QSMC_ContextOutcome EvaluateOutcome(const MqlRates &r[],const MqlRates &peer[],int n,int peer_n,int atr_period,QSMC_Bias structure_bias,QSMC_Bias zone_bias,QSMC_Bias liquidity_bias,QSMC_V170Snapshot &result){
if(!QSMC_ValidBias(structure_bias)||!QSMC_ValidBias(zone_bias)||!QSMC_ValidBias(liquidity_bias)||atr_period<1||n<0||n>ArraySize(r)||peer_n<0||peer_n>ArraySize(peer))return QSMC_CONTEXT_REJECTED;
if((n>0&&(!QSMC_ValidateRates(r,n)||!QSMC_ExactTickVolumes(r,n)))||(peer_n>0&&!QSMC_ValidateRates(peer,peer_n)))return QSMC_CONTEXT_REJECTED;
if((long)n<(long)atr_period+2||n<20)return QSMC_CONTEXT_UNAVAILABLE;
QSMC_V170Snapshot o;ZeroMemory(o);double atr=0;
if(!QSMC_Math::ATR_SMA(r,n-atr_period,atr_period,atr))return QSMC_CONTEXT_REJECTED;
if(atr<=0)return QSMC_CONTEXT_UNAVAILABLE;
if(!QSMC_Session::Build(r,n,0,8,8,13,13,21,o.sessions))return QSMC_CONTEXT_REJECTED;
bool baseline_range=false;for(int i=MathMax(0,n-32);i<n;i++)if(r[i].high>r[i].low)baseline_range=true;
if(n>32&&baseline_range){o.regime=QSMC_RegimeDetector::Detect(r,n,8,32,0.65,1.35,o.regime_ratio);if(o.regime==QSMC_REGIME_UNKNOWN)return QSMC_CONTEXT_REJECTED;}
double hi=-DBL_MAX,lo=DBL_MAX;
for(int i=MathMax(0,n-20);i<n-1;i++){hi=MathMax(hi,r[i].high);lo=MathMin(lo,r[i].low);}
// UNKNOWN can be a legitimate inconclusive auction after a valid ratio.
// The leaf writes its nonnegative ratio only on successful computation.
if(n>20&&hi>lo){double ratio=-1;o.auction=QSMC_Auction::Classify(r,n,20,2.0,ratio);if(ratio<0)return QSMC_CONTEXT_REJECTED;o.auction_range_atr=ratio;}
hi=-DBL_MAX;lo=DBL_MAX;
for(int i=MathMax(0,n-40);i<n-1;i++){hi=MathMax(hi,r[i].high);lo=MathMin(lo,r[i].low);}
if(n>40&&hi>lo&&!QSMC_Wyckoff::Detect(r,n,40,atr*0.1,o.wyckoff))return QSMC_CONTEXT_REJECTED;
if(!QSMC_Delta::Estimate(r,n-20,20,o.delta))return QSMC_CONTEXT_REJECTED;
if(peer_n>0){
MqlRates primary_prefix[],peer_prefix[];
if(ArrayResize(primary_prefix,n)!=n||ArrayResize(peer_prefix,peer_n)!=peer_n)return QSMC_CONTEXT_REJECTED;
if(ArrayCopy(primary_prefix,r,0,0,n)!=n||ArrayCopy(peer_prefix,peer,0,0,peer_n)!=peer_n)return QSMC_CONTEXT_REJECTED;
// Preserve the existing alignment model. No matching endpoint/anchor is
// optional absence; rejection with all existing prerequisites met is an error.
int q=-1;for(int j=peer_n-1;j>=0;j--)if(peer[j].time==r[n-1].time){q=j;break;}
bool eligible=n>5&&q>=5&&r[n-6].close!=0&&peer[q-5].close!=0;
if(!QSMC_SMT::Compare(primary_prefix,peer_prefix,5,o.smt)&&eligible)return QSMC_CONTEXT_REJECTED;
}
if(QSMC_TimeCycles::Build(r,n,o.hours)!=24)return QSMC_CONTEXT_REJECTED;
hi=-DBL_MAX;lo=DBL_MAX;bool positive_volume=false;
for(int i=0;i<n;i++){hi=MathMax(hi,r[i].high);lo=MathMin(lo,r[i].low);if(r[i].tick_volume>0)positive_volume=true;}
if(!MathIsValidNumber(hi-lo))return QSMC_CONTEXT_REJECTED;
if(hi>lo&&positive_volume){if(!QSMC_Nodes::Build(r,n,32,o.nodes)||!QSMC_VolumeProfileEngine::Build(r,n,32,0.70,o.volume_profile))return QSMC_CONTEXT_REJECTED;}
int decision_score=0;o.decision=QSMC_Decision::Assemble(structure_bias,liquidity_bias,zone_bias,QSMC_BIAS_NEUTRAL,decision_score);
datetime day=QSMC_Math::DayStart(r[n-1].time);bool prior_day=false;
for(int i=0;i<n-1;i++)if(r[i].time<day)prior_day=true;
if(prior_day&&!QSMC_MO::Get(r,n,o.midnight))return QSMC_CONTEXT_REJECTED;
if(!QSMC_Context::Evaluate(r,n,day,7,10,o.context)||!QSMC_SmcX::Extract(r,n,atr,o.features))return QSMC_CONTEXT_REJECTED;
QSMC_Bias b[];double w[];
if(ArrayResize(b,3)!=3||ArrayResize(w,3)!=3)return QSMC_CONTEXT_REJECTED;
b[0]=structure_bias;b[1]=zone_bias;b[2]=liquidity_bias;w[0]=2;w[1]=1;w[2]=1;
// An all-neutral diagnostic has no vote denominator; this is absence, not
// failed arithmetic. Approved neutral-abstention/final Engine policy is intact.
if((structure_bias!=QSMC_BIAS_NEUTRAL||zone_bias!=QSMC_BIAS_NEUTRAL||liquidity_bias!=QSMC_BIAS_NEUTRAL)&&!QSMC_ConfluenceMatrix::Evaluate(b,w,3,o.confluence))return QSMC_CONTEXT_REJECTED;
QSMC_TreeInput ti;ti.structure_bias=structure_bias;ti.zone_bias=zone_bias;ti.liquidity_bias=liquidity_bias;ti.regime_expanding=(o.regime==QSMC_REGIME_EXPANSION);
int tree_score=0;o.tree_bias=QSMC_Tree::Decide(ti,tree_score);o.strength=QSMC_Strong::Score(MathAbs(o.features.return_atr),0,true);
o.narrative=QSMC_Narrative::Build(o.confluence.bias,QSMC_EVENT_NONE,false,false,o.regime==QSMC_REGIME_EXPANSION);
if(!Finite(o)||StringLen(o.narrative)==0)return QSMC_CONTEXT_REJECTED;
o.valid=true;result=o;return QSMC_CONTEXT_READY;
}
// Compatibility adapter only. Live publication uses the explicit outcome.
bool Evaluate(const MqlRates &r[],const MqlRates &peer[],int n,int peer_n,int atr_period,QSMC_Bias structure_bias,QSMC_Bias zone_bias,QSMC_Bias liquidity_bias,QSMC_V170Snapshot &result){return EvaluateOutcome(r,peer,n,peer_n,atr_period,structure_bias,zone_bias,liquidity_bias,result)==QSMC_CONTEXT_READY;}
}
#endif
