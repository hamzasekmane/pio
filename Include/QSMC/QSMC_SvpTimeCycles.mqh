#ifndef QSMC_SVPTIMECYCLES_MQH
#define QSMC_SVPTIMECYCLES_MQH
struct QSMC_TimeBucket {int hour;int samples;double mean_range;double mean_tick_volume;};
namespace QSMC_TimeCycles {
// Builds broker-server hour-of-day averages from chronological closed bars.
int Build(const MqlRates &r[],int n,QSMC_TimeBucket &out[]){ArrayResize(out,24);for(int h=0;h<24;h++){out[h].hour=h;out[h].samples=0;out[h].mean_range=0;out[h].mean_tick_volume=0;}for(int i=0;i<n;i++){MqlDateTime dt;TimeToStruct(r[i].time,dt);int h=dt.hour;out[h].samples++;out[h].mean_range+=r[i].high-r[i].low;out[h].mean_tick_volume+=(double)r[i].tick_volume;}for(int h=0;h<24;h++)if(out[h].samples>0){out[h].mean_range/=out[h].samples;out[h].mean_tick_volume/=out[h].samples;}return 24;}
bool Get(const QSMC_TimeBucket &buckets[],int hour,QSMC_TimeBucket &out){if(hour<0||hour>=ArraySize(buckets))return false;out=buckets[hour];return out.samples>0;}
}
#endif
