#ifndef QSMC_SVPMTF_MQH
#define QSMC_SVPMTF_MQH
#include "QSMC_Types.mqh"
#include "QSMC_ContextOutcome.mqh"
#include "QSMC_SvpCore.mqh"
// Multi-timeframe context (spec 4): D1 major context, H4 primary directional
// structure, H1 intermediate structure. All frames use the SAME causal
// structure rules as the chart engine (QSMC_Core swing confirmation and
// close-cross break evaluation) so timeframes can never contradict each
// other because of different calculation logic - only because of data.
struct QSMC_MTFLevel {QSMC_Bias bias;bool ready;datetime asof;int bars;};
// F6: five frames - D1 major, H4 primary, H1 intermediate, M15 intraday
// structure, M5 trigger frame. All frames share the same causal rules.
struct QSMC_MTFSnapshot {QSMC_MTFLevel d1;QSMC_MTFLevel h4;QSMC_MTFLevel h1;QSMC_MTFLevel m15;QSMC_MTFLevel m5;QSMC_Bias bias;bool conflict;datetime asof;};
namespace QSMC_MTF {
bool Valid(const QSMC_MTFSnapshot &o){
if(!QSMC_ValidBias(o.bias)||o.asof<0)return false;
QSMC_MTFLevel lv[5];lv[0]=o.d1;lv[1]=o.h4;lv[2]=o.h1;lv[3]=o.m15;lv[4]=o.m5;
for(int i=0;i<5;i++)if(!QSMC_ValidBias(lv[i].bias)||lv[i].asof<0||lv[i].bars<0)return false;
return true;
}
// Causal structure-only pass over closed bars (index 0 oldest, n-1 newest
// closed bar). Returns false when too few bars exist to confirm any swing
// (out stays unchanged); returns true with NEUTRAL when there is simply no
// structural opinion yet. Reads only bars <= i, so appending future bars
// cannot change a past result.
bool StructureBias(const MqlRates &r[],const int n,const int swing_left,const int swing_right,QSMC_Bias &result){
if(!QSMC_ValidateRates(r,n)||swing_left<0||swing_right<0||(long)n<(long)swing_left+(long)swing_right+1||(long)swing_left+swing_right+1>2147483647)return false;
QSMC_Bias out=QSMC_BIAS_NEUTRAL;
double last_high=0,last_low=0;
datetime high_event=0,low_event=0;
for(int i=0;i<n;i++){
int pivot=i-swing_right;
if(pivot>=swing_left){QSMC_Swing sw;if(QSMC_Core::ConfirmSwing(r,pivot,swing_left,swing_right,sw)){if(sw.is_high){last_high=sw.price;high_event=sw.event_time;}else{last_low=sw.price;low_event=sw.event_time;}}}
bool crossH=last_high>0&&i>0&&r[i-1].close<=last_high&&r[i].close>last_high;
bool crossL=last_low>0&&i>0&&r[i-1].close>=last_low&&r[i].close<last_low;
if(crossH||crossL){QSMC_StructureEvidence ev=QSMC_Core::EvaluateBreaks(r[i],crossH?last_high:0,high_event,crossL?last_low:0,low_event,out);if(ev.selected.event!=QSMC_EVENT_NONE){out=ev.selected.bias;if(crossH)last_high=0;if(crossL)last_low=0;}}
}
result=out;return true;
}
// Only READY replaces a caller's existing level; absence and rejection are
// distinct outcomes. Aggregate scratch starts empty, never with stale votes.
QSMC_ContextOutcome BuildLevel(const MqlRates &r[],const int n,const int swing_left,const int swing_right,QSMC_MTFLevel &result){
if(n<0||n>ArraySize(r)||swing_left<0||swing_right<0||(long)swing_left+swing_right+1>2147483647)return QSMC_CONTEXT_REJECTED;
if(n>0&&!QSMC_ValidateRates(r,n))return QSMC_CONTEXT_REJECTED;
if((long)n<(long)swing_left+swing_right+1)return QSMC_CONTEXT_UNAVAILABLE;
QSMC_MTFLevel next;ZeroMemory(next);next.bars=n;next.asof=r[n-1].time;
QSMC_Bias bias=QSMC_BIAS_NEUTRAL;
if(!StructureBias(r,n,swing_left,swing_right,bias))return QSMC_CONTEXT_REJECTED;
next.ready=true;next.bias=bias;result=next;return QSMC_CONTEXT_READY;
}
// Legacy void adapter. Use BuildLevel when rejection/absence must be observed.
void SetLevel(QSMC_MTFLevel &l,const MqlRates &r[],const int n,const int swing_left,const int swing_right){
if(n<0||n>ArraySize(r))return;
BuildLevel(r,n,swing_left,swing_right,l);
}
// Higher-timeframe bias = unanimous non-neutral agreement among ready frames.
// Neutral ready frames abstain; missing frames never contribute a stale vote.
QSMC_ContextOutcome AggregateOutcome(QSMC_MTFSnapshot &result){
if(!Valid(result))return QSMC_CONTEXT_REJECTED;
QSMC_MTFSnapshot o=result;o.bias=QSMC_BIAS_NEUTRAL;o.conflict=false;o.asof=0;
QSMC_MTFLevel lv[5];lv[0]=o.d1;lv[1]=o.h4;lv[2]=o.h1;lv[3]=o.m15;lv[4]=o.m5;
int votes=0;bool any_ready=false;QSMC_Bias v=QSMC_BIAS_NEUTRAL;
for(int i=0;i<5;i++){
if(!lv[i].ready)continue;any_ready=true;
if(lv[i].asof>o.asof)o.asof=lv[i].asof;
if(lv[i].bias==QSMC_BIAS_NEUTRAL)continue;
votes++;if(v==QSMC_BIAS_NEUTRAL)v=lv[i].bias;else if(v!=lv[i].bias)o.conflict=true;
}
if(!any_ready)return QSMC_CONTEXT_UNAVAILABLE;
if(!o.conflict&&votes>0)o.bias=v;
result=o;return QSMC_CONTEXT_READY;
}
// Stricter than the diagnostic Valid(): a publication needs coherent aggregate
// metadata, canonical missing levels, and no future facts. Never infer outcome
// from retained ready flags. UNAVAILABLE must be a fresh empty snapshot.
bool PublicationValid(const QSMC_MTFSnapshot &o,const QSMC_ContextOutcome outcome,const datetime cutoff=0){
if(!QSMC_PublicationEligible(outcome)||!Valid(o))return false;
QSMC_MTFLevel lv[5];lv[0]=o.d1;lv[1]=o.h4;lv[2]=o.h1;lv[3]=o.m15;lv[4]=o.m5;
for(int i=0;i<5;i++){
if(lv[i].ready){if(outcome!=QSMC_CONTEXT_READY||lv[i].bars<1||lv[i].asof<=0||(cutoff>0&&lv[i].asof>cutoff))return false;}
else if(lv[i].bias!=QSMC_BIAS_NEUTRAL||lv[i].bars!=0||lv[i].asof!=0)return false;
}
if(outcome==QSMC_CONTEXT_UNAVAILABLE)return o.bias==QSMC_BIAS_NEUTRAL&&!o.conflict&&o.asof==0;
QSMC_MTFSnapshot check=o;
return AggregateOutcome(check)==QSMC_CONTEXT_READY&&check.bias==o.bias&&check.conflict==o.conflict&&check.asof==o.asof;
}
bool Aggregate(QSMC_MTFSnapshot &o){return AggregateOutcome(o)==QSMC_CONTEXT_READY;}
QSMC_ContextOutcome Evaluate5Outcome(const MqlRates &d1[],const int nd1,const MqlRates &h4[],const int nh4,const MqlRates &h1[],const int nh1,const MqlRates &m15[],const int nm15,const MqlRates &m5v[],const int nm5,const int swing_left,const int swing_right,QSMC_MTFSnapshot &result){
QSMC_MTFSnapshot o;ZeroMemory(o);
if(BuildLevel(d1,nd1,swing_left,swing_right,o.d1)==QSMC_CONTEXT_REJECTED
||BuildLevel(h4,nh4,swing_left,swing_right,o.h4)==QSMC_CONTEXT_REJECTED
||BuildLevel(h1,nh1,swing_left,swing_right,o.h1)==QSMC_CONTEXT_REJECTED
||BuildLevel(m15,nm15,swing_left,swing_right,o.m15)==QSMC_CONTEXT_REJECTED
||BuildLevel(m5v,nm5,swing_left,swing_right,o.m5)==QSMC_CONTEXT_REJECTED)return QSMC_CONTEXT_REJECTED;
QSMC_ContextOutcome outcome=AggregateOutcome(o);if(outcome!=QSMC_CONTEXT_READY)return outcome;
result=o;return QSMC_CONTEXT_READY;
}
QSMC_ContextOutcome EvaluateOutcome(const MqlRates &d1[],const int nd1,const MqlRates &h4[],const int nh4,const MqlRates &h1[],const int nh1,const int swing_left,const int swing_right,QSMC_MTFSnapshot &result){
MqlRates absent[];return Evaluate5Outcome(d1,nd1,h4,nh4,h1,nh1,absent,0,absent,0,swing_left,swing_right,result);
}
bool Evaluate(const MqlRates &d1[],const int nd1,const MqlRates &h4[],const int nh4,const MqlRates &h1[],const int nh1,const int swing_left,const int swing_right,QSMC_MTFSnapshot &o){return EvaluateOutcome(d1,nd1,h4,nh4,h1,nh1,swing_left,swing_right,o)==QSMC_CONTEXT_READY;}
bool Evaluate5(const MqlRates &d1[],const int nd1,const MqlRates &h4[],const int nh4,const MqlRates &h1[],const int nh1,const MqlRates &m15[],const int nm15,const MqlRates &m5v[],const int nm5,const int swing_left,const int swing_right,QSMC_MTFSnapshot &o){return Evaluate5Outcome(d1,nd1,h4,nh4,h1,nh1,m15,nm15,m5v,nm5,swing_left,swing_right,o)==QSMC_CONTEXT_READY;}
}
#endif
