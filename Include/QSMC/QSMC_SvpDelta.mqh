#ifndef QSMC_SVPDELTA_MQH
#define QSMC_SVPDELTA_MQH
#include "QSMC_RatesValidation.mqh"
struct QSMC_DeltaResult {double estimated_delta;double cumulative_delta;double absorption_score;int bars;};
namespace QSMC_Delta {
// Tick-volume proxy only: allocate each bar's tick volume by close location in range. Not exchange bid/ask delta.
bool Estimate(const MqlRates &r[],int start,int count,QSMC_DeltaResult &result){QSMC_DeltaResult o;ZeroMemory(o);int n=ArraySize(r);if(count<1||start<0||start>n||count>n-start||!QSMC_ValidateRates(r,start+count)||!QSMC_ExactTickVolumes(r,start+count))return false;o.estimated_delta=0;o.cumulative_delta=0;o.absorption_score=0;o.bars=0;double absorbed=0,total=0;for(int i=start;i<start+count;i++){double range=r[i].high-r[i].low;if(range<=0)continue;double signed_fraction=2.0*((r[i].close-r[i].low)/range)-1.0;double d=signed_fraction*(double)r[i].tick_volume;o.estimated_delta+=d;o.cumulative_delta+=d;total+=(double)r[i].tick_volume;if(MathAbs(r[i].close-r[i].open)<=range*0.2)absorbed+=(double)r[i].tick_volume;}o.absorption_score=total>0?absorbed/total:0;o.bars=count;if(!MathIsValidNumber(o.estimated_delta)||!MathIsValidNumber(o.absorption_score))return false;result=o;return true;}
}
#endif
