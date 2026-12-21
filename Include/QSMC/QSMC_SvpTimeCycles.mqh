#ifndef QSMC_SVPTIMECYCLES_MQH
#define QSMC_SVPTIMECYCLES_MQH
#include "QSMC_RatesValidation.mqh"
struct QSMC_TimeBucket {int hour;int samples;double mean_range;double mean_tick_volume;};
namespace QSMC_TimeCycles {
// Builds broker-server hour-of-day averages from chronological closed bars.
int Build(const MqlRates &r[],int n,QSMC_TimeBucket &result[]){QSMC_TimeBucket out[24];if(!QSMC_ValidateRates(r,n))return 0;for(int h=0;h<24;h++){out[h].hour=h;out[h].samples=0;out[h].mean_range=0;out[h].mean_tick_volume=0;}for(int i=0;i<n;i++){MqlDateTime dt;if(!TimeToStruct(r[i].time,dt)||dt.hour<0||dt.hour>23)return 0;int h=dt.hour;if(!MathIsValidNumber(out[h].mean_range+(r[i].high-r[i].low)))return 0;out[h].samples++;out[h].mean_range+=r[i].high-r[i].low;out[h].mean_tick_volume+=(double)r[i].tick_volume;}for(int h=0;h<24;h++)if(out[h].samples>0){out[h].mean_range/=out[h].samples;out[h].mean_tick_volume/=out[h].samples;}if(ArrayResize(result,24)!=24)return 0;for(int h=0;h<24;h++)result[h]=out[h];return 24;}
bool Get(const QSMC_TimeBucket &buckets[],int hour,QSMC_TimeBucket &out){if(hour<0||hour>23||hour>=ArraySize(buckets)||buckets[hour].samples<=0||!MathIsValidNumber(buckets[hour].mean_range)||buckets[hour].mean_range<0||!MathIsValidNumber(buckets[hour].mean_tick_volume)||buckets[hour].mean_tick_volume<0)return false;out=buckets[hour];return true;}
}
#endif
