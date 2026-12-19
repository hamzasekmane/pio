#ifndef QSMC_SVPV170_MQH
#define QSMC_SVPV170_MQH
#include "QSMC_Types.mqh"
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
namespace QSMC_V170 {
bool Evaluate(const MqlRates &r[],const MqlRates &peer[],int n,int peer_n,int atr_period,QSMC_Bias structure_bias,QSMC_Bias zone_bias,QSMC_Bias liquidity_bias,QSMC_V170Snapshot &o){o.valid=false;if(n<MathMax(atr_period+2,20))return false;double atr=0;if(!QSMC_Math::ATR_SMA(r,n-atr_period,atr_period,atr))return false;QSMC_Session::Build(r,n,0,8,8,13,13,21,o.sessions);o.regime=QSMC_RegimeDetector::Detect(r,n,8,32,0.65,1.35,o.regime_ratio);o.auction=QSMC_Auction::Classify(r,n,20,2.0,o.auction_range_atr);QSMC_Wyckoff::Detect(r,n,40,atr*0.1,o.wyckoff);QSMC_Delta::Estimate(r,n-20,20,o.delta);if(peer_n>0)QSMC_SMT::Compare(r,peer,5,o.smt);else{o.smt.available=false;o.smt.bullish_divergence=false;o.smt.bearish_divergence=false;o.smt.event_time=0;o.smt.primary_change=0;o.smt.peer_change=0;}QSMC_TimeCycles::Build(r,n,o.hours);QSMC_Nodes::Build(r,n,32,o.nodes);QSMC_VolumeProfileEngine::Build(r,n,32,0.70,o.volume_profile);int decision_score=0;o.decision=QSMC_Decision::Assemble(structure_bias,liquidity_bias,zone_bias,QSMC_BIAS_NEUTRAL,decision_score);QSMC_MO::Get(r,n,o.midnight);QSMC_Context::Evaluate(r,n,QSMC_Math::DayStart(r[n-1].time),7,10,o.context);QSMC_SmcX::Extract(r,n,atr,o.features);QSMC_Bias b[];double w[];ArrayResize(b,3);ArrayResize(w,3);b[0]=structure_bias;b[1]=zone_bias;b[2]=liquidity_bias;w[0]=2;w[1]=1;w[2]=1;QSMC_ConfluenceMatrix::Evaluate(b,w,3,o.confluence);QSMC_TreeInput ti;ti.structure_bias=structure_bias;ti.zone_bias=zone_bias;ti.liquidity_bias=liquidity_bias;ti.regime_expanding=(o.regime==QSMC_REGIME_EXPANSION);int tree_score=0;o.tree_bias=QSMC_Tree::Decide(ti,tree_score);o.strength=QSMC_Strong::Score(MathAbs(o.features.return_atr),0,true);o.narrative=QSMC_Narrative::Build(o.confluence.bias,QSMC_EVENT_NONE,false,false,o.regime==QSMC_REGIME_EXPANSION);o.valid=true;return true;}
}
#endif
