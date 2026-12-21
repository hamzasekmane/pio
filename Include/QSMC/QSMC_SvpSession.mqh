#ifndef QSMC_SVPSESSION_MQH
#define QSMC_SVPSESSION_MQH
#include "QSMC_Types.mqh"
#include "QSMC_Math.mqh"
struct QSMC_SessionLevels {datetime day_start;double asia_high,asia_low,london_high,london_low,ny_high,ny_low,pdh,pdl;bool asia_ready,london_ready,ny_ready,prior_day_ready;};
namespace QSMC_Session {
// Hour ranges are broker-server time, start-inclusive/end-exclusive; overnight ranges supported.
bool InHours(int h,int start,int end){if(h<0||h>23||!QSMC_ValidHourWindow(start,end))return false;if(start==end)return true;if(start<end)return h>=start&&h<end;return h>=start||h<end;}
// M-3/M-7: the one prior-day scan, shared by Session::Build and
// QSMC_Liquidity::PDH_PDL (the copy inside PDH_PDL is deleted). Writes
// pdh/pdl ONLY on success - a failed scan leaves the caller's previous
// values untouched (no +-DBL_MAX side-effect); callers decide how to
// represent "no prior day" (Build keeps sentinels + prior_day_ready flag).
bool PriorDay(const MqlRates &r[],int n,double &pdh,double &pdl){
if(!QSMC_ValidateRates(r,n,2))return false;
datetime day=QSMC_Math::DayStart(r[n-1].time);
double h=-DBL_MAX,l=DBL_MAX;bool found=false;
for(int i=n-2;i>=0;i--)if(r[i].time<day){
datetime d=QSMC_Math::DayStart(r[i].time);
for(int j=i;j>=0;j--){if(QSMC_Math::DayStart(r[j].time)!=d)break;h=MathMax(h,r[j].high);l=MathMin(l,r[j].low);}
found=true;break;}
if(!found)return false;
pdh=h;pdl=l;return true;}
bool Build(const MqlRates &r[],int n,int asia_start,int asia_end,int london_start,int london_end,int ny_start,int ny_end,QSMC_SessionLevels &result){QSMC_SessionLevels o;ZeroMemory(o);if(!QSMC_ValidateRates(r,n,2))return false;if(!QSMC_ValidHourWindow(asia_start,asia_end)||!QSMC_ValidHourWindow(london_start,london_end)||!QSMC_ValidHourWindow(ny_start,ny_end))return false;ZeroMemory(o);datetime day=QSMC_Math::DayStart(r[n-1].time);o.day_start=day;o.asia_high=o.london_high=o.ny_high=-DBL_MAX;o.asia_low=o.london_low=o.ny_low=DBL_MAX;o.pdh=-DBL_MAX;o.pdl=DBL_MAX;for(int i=0;i<n;i++){if(r[i].time<day)continue;MqlDateTime dt;if(!TimeToStruct(r[i].time,dt)||dt.hour<0||dt.hour>23)return false;if(InHours(dt.hour,asia_start,asia_end)){o.asia_high=MathMax(o.asia_high,r[i].high);o.asia_low=MathMin(o.asia_low,r[i].low);o.asia_ready=true;}if(InHours(dt.hour,london_start,london_end)){o.london_high=MathMax(o.london_high,r[i].high);o.london_low=MathMin(o.london_low,r[i].low);o.london_ready=true;}if(InHours(dt.hour,ny_start,ny_end)){o.ny_high=MathMax(o.ny_high,r[i].high);o.ny_low=MathMin(o.ny_low,r[i].low);o.ny_ready=true;}}o.prior_day_ready=PriorDay(r,n,o.pdh,o.pdl);
if(!o.prior_day_ready){o.pdh=-DBL_MAX;o.pdl=DBL_MAX;}result=o;return true;}
}
#endif
