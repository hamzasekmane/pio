// REVIEW ONLY: native source checks and numeric records for tree_review.json.
// This file is not an indicator dependency. Run in MT5; do not mistake the
// existence of this script for evidence it has executed.
#include <QSMC/QSMC_SvpTree.mqh>
#include <QSMC/QSMC_SvpEngine.mqh>
#include <QSMC/QSMC_SvpV170.mqh>
#include <QSMC/QSMC_SvpDashboard.mqh>
int failures=0;
void Check(bool ok,string label){Print(ok?"PASS ":"FAIL ",label);if(!ok)failures++;}
void Put(MqlRates &b,datetime t,double h,double l,double c){ZeroMemory(b);b.time=t;b.high=h;b.low=l;b.open=c;b.close=c;b.tick_volume=1;}
void OnStart(){
for(int s=-1;s<=1;s++)for(int z=-1;z<=1;z++)for(int l=-1;l<=1;l++)for(int r=0;r<=1;r++){
QSMC_TreeInput x;x.structure_bias=(QSMC_Bias)s;x.zone_bias=(QSMC_Bias)z;x.liquidity_bias=(QSMC_Bias)l;x.regime_expanding=(r!=0);
int score=0;QSMC_Bias call=QSMC_Tree::Decide(x,score);
int base=2*s+z+l;int expected_score=base+(r!=0?(base>0?1:(base<0?-1:0)):0);
int expected=expected_score>=2?1:(expected_score<=-2?-1:0);
Check((int)call==expected&&score==expected_score,"tree finite-domain formula");
PrintFormat("REVIEW_TREE|s=%d|z=%d|l=%d|r=%d|call=%d|score=%d",s,z,l,r,(int)call,score);
x.structure_bias=(QSMC_Bias)(-s);x.zone_bias=(QSMC_Bias)(-z);x.liquidity_bias=(QSMC_Bias)(-l);
int mirror_score=0;QSMC_Bias mirror=QSMC_Tree::Decide(x,mirror_score);
Check((int)mirror==-(int)call&&mirror_score==-score,"tree mirror symmetry");
}
for(int s=-1;s<=1;s++)for(int l=-1;l<=1;l++)for(int z=-1;z<=1;z++)for(int h=-1;h<=1;h++){
int score=0;int call=QSMC_Decision::Assemble((QSMC_Bias)s,(QSMC_Bias)l,(QSMC_Bias)z,(QSMC_Bias)h,score);
int expected_score=2*s+l+z+h;int expected=expected_score>=3?1:(expected_score<=-3?-1:0);
Check(call==expected&&score==expected_score,"decision finite-domain formula");
PrintFormat("REVIEW_DECISION|s=%d|l=%d|z=%d|h=%d|call=%d|score=%d",s,l,z,h,call,score);
}
// Intended contract: full ACTIVE book must reject without losing levels.
// Expected to expose the current reversed compaction predicate.
CQSMCLiquidityBook book;
for(int i=0;i<QSMC_MAX_LIQUIDITY;i++)book.Add(100+i*2,true,1+i,2+i,0);
ulong extra=book.Add(100000,true,900,901,0);
Check(extra==0&&book.Count()==QSMC_MAX_LIQUIDITY,"liquidity all-active capacity preserves entries");
// Regression probe: confirmation is historical, not a live close condition.
CQSMCSignalRegistry signals;signals.Register(QSMC_BIAS_BULL,90,100,10,5,10000,20,QSMC_DETECT_BOS);
MqlRates b,p;Put(p,100,10,9,9.5);Put(b,160,11.5,9.5,11);signals.Update(b,p,2,0.2);
p=b;Put(b,220,12,10,11.5);signals.Update(b,p,2,0.2);
p=b;Put(b,280,13,11,12.5);signals.Update(b,p,2,0.2);
Check(signals.Get(0).state==QSMC_SIGNAL_CONFIRMED,"fixture reaches confirmed");
p=b;Put(b,340,10,8,9);signals.Update(b,p,2,0.2);
QSMC_Signal signal=signals.Get(0);
PrintFormat("REVIEW_SIGNAL|state=%d|close=%.8f|level=%.8f|invalidation=%.8f|stored_distance=%.8f|level_distance=%.8f|risk_distance=%.8f",(int)signal.state,b.close,signal.level,signal.invalidation,signal.distance,MathAbs(b.close-signal.level),MathAbs(b.close-signal.invalidation));
Check(signal.state==QSMC_SIGNAL_CONFIRMED,"confirmed persists below level above invalidation (current policy)");
// Deliberately expects live distance; should expose stale distance currently.
Check(signal.distance==MathAbs(b.close-signal.level),"confirmed signal distance stays current");
PrintFormat("Test_TreeReview complete failures=%d",failures);
}
