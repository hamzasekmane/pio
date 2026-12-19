#ifndef QSMC_SVPMTF_MQH
#define QSMC_SVPMTF_MQH
#include "QSMC_Types.mqh"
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
// Causal structure-only pass over closed bars (index 0 oldest, n-1 newest
// closed bar). Returns false when too few bars exist to confirm any swing
// (out stays NEUTRAL); returns true with NEUTRAL when there is simply no
// structural opinion yet. Reads only bars <= i, so appending future bars
// cannot change a past result.
bool StructureBias(const MqlRates &r[],const int n,const int swing_left,const int swing_right,QSMC_Bias &out){
out=QSMC_BIAS_NEUTRAL;
if(n<swing_left+swing_right+1)return false;
double last_high=0,last_low=0;
datetime high_event=0,low_event=0;
for(int i=0;i<n;i++){
int pivot=i-swing_right;
if(pivot>=swing_left){QSMC_Swing sw;if(QSMC_Core::ConfirmSwing(r,pivot,swing_left,swing_right,sw)){if(sw.is_high){last_high=sw.price;high_event=sw.event_time;}else{last_low=sw.price;low_event=sw.event_time;}}}
bool crossH=last_high>0&&i>0&&r[i-1].close<=last_high&&r[i].close>last_high;
bool crossL=last_low>0&&i>0&&r[i-1].close>=last_low&&r[i].close<last_low;
if(crossH||crossL){QSMC_StructureEvidence ev=QSMC_Core::EvaluateBreaks(r[i],crossH?last_high:0,high_event,crossL?last_low:0,low_event,out);if(ev.selected.event!=QSMC_EVENT_NONE){out=ev.selected.bias;if(crossH)last_high=0;if(crossL)last_low=0;}}
}
return true;
}
void SetLevel(QSMC_MTFLevel &l,const MqlRates &r[],const int n,const int swing_left,const int swing_right){
l.bars=n;
l.ready=false;
l.bias=QSMC_BIAS_NEUTRAL;
l.asof=0;
if(n<1)return;
l.asof=r[n-1].time;
QSMC_Bias b=QSMC_BIAS_NEUTRAL;
if(StructureBias(r,n,swing_left,swing_right,b)){l.ready=true;l.bias=b;}
}
// Higher-timeframe bias = unanimous non-neutral agreement among ready frames.
// A ready frame with no structural opinion (NEUTRAL) abstains; any
// contradiction sets conflict and the aggregate collapses to NEUTRAL, so a
// bearish D1 vetoes bullish H4/H1 confluence instead of being outvoted.
// Returns true when at least one frame is ready.
// Unanimous non-neutral agreement among the ready frames in o (F6: up to
// five). A ready frame with no structural opinion (NEUTRAL) abstains; any
// contradiction sets conflict and the aggregate collapses to NEUTRAL, so a
// bearish D1 vetoes bullish H4/H1/M15/M5 confluence instead of being
// outvoted. Returns true when at least one frame is ready.
bool Aggregate(QSMC_MTFSnapshot &o){
o.bias=QSMC_BIAS_NEUTRAL;
o.conflict=false;
o.asof=0;
QSMC_MTFLevel lv[5];
lv[0]=o.d1;lv[1]=o.h4;lv[2]=o.h1;lv[3]=o.m15;lv[4]=o.m5;
int votes=0;
QSMC_Bias v=QSMC_BIAS_NEUTRAL;
for(int i=0;i<5;i++){
if(!lv[i].ready)continue;
if(lv[i].asof>o.asof)o.asof=lv[i].asof;
if(lv[i].bias==QSMC_BIAS_NEUTRAL)continue;
votes++;
if(v==QSMC_BIAS_NEUTRAL)v=lv[i].bias;
else if(v!=lv[i].bias)o.conflict=true;
}
if(!o.conflict&&votes>0)o.bias=v;
return o.d1.ready||o.h4.ready||o.h1.ready||o.m15.ready||o.m5.ready;
}
// Legacy three-frame entry point (contract unchanged for existing callers):
// M15/M5 are explicitly not-ready, so the aggregate is identical to the
// pre-F6 behaviour.
bool Evaluate(const MqlRates &d1[],const int nd1,const MqlRates &h4[],const int nh4,const MqlRates &h1[],const int nh1,const int swing_left,const int swing_right,QSMC_MTFSnapshot &o){
SetLevel(o.d1,d1,nd1,swing_left,swing_right);
SetLevel(o.h4,h4,nh4,swing_left,swing_right);
SetLevel(o.h1,h1,nh1,swing_left,swing_right);
o.m15.ready=false;o.m15.bias=QSMC_BIAS_NEUTRAL;o.m15.asof=0;o.m15.bars=0;
o.m5.ready=false;o.m5.bias=QSMC_BIAS_NEUTRAL;o.m5.asof=0;o.m5.bars=0;
return Aggregate(o);
}
// F6: five-frame evaluation - adds M15 intraday structure and the M5
// trigger frame under the same unanimity rule.
bool Evaluate5(const MqlRates &d1[],const int nd1,const MqlRates &h4[],const int nh4,const MqlRates &h1[],const int nh1,const MqlRates &m15[],const int nm15,const MqlRates &m5v[],const int nm5,const int swing_left,const int swing_right,QSMC_MTFSnapshot &o){
SetLevel(o.d1,d1,nd1,swing_left,swing_right);
SetLevel(o.h4,h4,nh4,swing_left,swing_right);
SetLevel(o.h1,h1,nh1,swing_left,swing_right);
SetLevel(o.m15,m15,nm15,swing_left,swing_right);
SetLevel(o.m5,m5v,nm5,swing_left,swing_right);
return Aggregate(o);
}
}
#endif
