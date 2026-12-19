#ifndef QSMC_SVPSESSION_MQH
#define QSMC_SVPSESSION_MQH
#include "QSMC_Types.mqh"
struct QSMC_SessionLevels {datetime day_start;double asia_high,asia_low,london_high,london_low,ny_high,ny_low,pdh,pdl;bool asia_ready,london_ready,ny_ready,prior_day_ready;};
namespace QSMC_Session {
// Hour ranges are broker-server time, start-inclusive/end-exclusive; overnight ranges supported.
bool InHours(int h,int start,int end){if(start==end)return true;if(start<end)return h>=start&&h<end;return h>=start||h<end;}
bool Build(const MqlRates &r[],int n,int asia_start,int asia_end,int london_start,int london_end,int ny_start,int ny_end,QSMC_SessionLevels &o){if(n<2)return false;ZeroMemory(o);datetime day=r[n-1].time-(r[n-1].time%86400);o.day_start=day;o.asia_high=o.london_high=o.ny_high=-DBL_MAX;o.asia_low=o.london_low=o.ny_low=DBL_MAX;o.pdh=-DBL_MAX;o.pdl=DBL_MAX;for(int i=0;i<n;i++){if(r[i].time<day)continue;MqlDateTime dt;TimeToStruct(r[i].time,dt);if(InHours(dt.hour,asia_start,asia_end)){o.asia_high=MathMax(o.asia_high,r[i].high);o.asia_low=MathMin(o.asia_low,r[i].low);o.asia_ready=true;}if(InHours(dt.hour,london_start,london_end)){o.london_high=MathMax(o.london_high,r[i].high);o.london_low=MathMin(o.london_low,r[i].low);o.london_ready=true;}if(InHours(dt.hour,ny_start,ny_end)){o.ny_high=MathMax(o.ny_high,r[i].high);o.ny_low=MathMin(o.ny_low,r[i].low);o.ny_ready=true;}}for(int i=n-2;i>=0;i--){if(r[i].time<day){datetime d=r[i].time-(r[i].time%86400);for(int j=i;j>=0;j--){if(r[j].time-(r[j].time%86400)!=d)break;o.pdh=MathMax(o.pdh,r[j].high);o.pdl=MathMin(o.pdl,r[j].low);}o.prior_day_ready=true;break;}}return true;}
}
#endif
