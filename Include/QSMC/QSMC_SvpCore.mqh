#ifndef QSMC_SVPCORE_MQH
#define QSMC_SVPCORE_MQH
#include "QSMC_Types.mqh"
#include "QSMC_Math.mqh"
struct QSMC_StructureEvidence {bool broke_high;bool broke_low;QSMC_Structure high_event;QSMC_Structure low_event;QSMC_Structure selected;};
namespace QSMC_Core {
bool ConfirmSwing(const MqlRates &r[],int i,int left,int right,QSMC_Swing &out){int n=ArraySize(r);if(i<left||right<0||i+right>=n)return false;bool hi=true,lo=true;for(int k=i-left;k<=i+right;k++){if(k==i)continue;if(r[k].high>=r[i].high)hi=false;if(r[k].low<=r[i].low)lo=false;}if(!hi&&!lo)return false;out.event_time=r[i].time;out.available_time=r[i+right].time;out.price=hi?r[i].high:r[i].low;out.is_high=hi;out.kind=QSMC_SWING_NONE;return true;}
QSMC_SwingKind ClassifySwing(const QSMC_Swing &now,const QSMC_Swing &prev){if(now.is_high!=prev.is_high)return QSMC_SWING_NONE;if(now.is_high)return now.price>prev.price?QSMC_SWING_HH:QSMC_SWING_LH;return now.price>prev.price?QSMC_SWING_HL:QSMC_SWING_LL;}
QSMC_Structure BreakAt(const MqlRates &bar,double level,bool high_side,QSMC_Bias prior,datetime event_time){QSMC_Structure s;s.bias=prior;s.event=QSMC_EVENT_NONE;s.event_time=event_time;s.available_time=bar.time;s.level=level;if((high_side&&bar.close>level)||(!high_side&&bar.close<level)){QSMC_Bias next=high_side?QSMC_BIAS_BULL:QSMC_BIAS_BEAR;s.bias=next;s.event=(prior==QSMC_BIAS_NEUTRAL?QSMC_EVENT_CHOCH:(prior==next?QSMC_EVENT_BOS:QSMC_EVENT_MSS));}return s;}
// Evaluate both levels against the same prior bias before choosing. If both break, a close outside only one level resolves to that side; a close between/at levels is ambiguous and emits no selected event. Both evidence records remain available.
QSMC_StructureEvidence EvaluateBreaks(const MqlRates &bar,double high_level,datetime high_event,double low_level,datetime low_event,QSMC_Bias prior){QSMC_StructureEvidence e;e.broke_high=high_level>0&&bar.high>high_level;e.broke_low=low_level>0&&bar.low<low_level;e.high_event=BreakAt(bar,high_level,true,prior,high_event);e.low_event=BreakAt(bar,low_level,false,prior,low_event);e.selected.event=QSMC_EVENT_NONE;e.selected.bias=prior;e.selected.event_time=bar.time;e.selected.available_time=bar.time;e.selected.level=0;if(e.broke_high&&!e.broke_low)e.selected=e.high_event;else if(e.broke_low&&!e.broke_high)e.selected=e.low_event;return e;}
QSMC_Structure StructureBreak(const MqlRates &bar,double level,bool high_level,QSMC_Bias prior){return BreakAt(bar,level,high_level,prior,bar.time);}
}
#endif
