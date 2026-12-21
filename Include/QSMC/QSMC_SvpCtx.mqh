#ifndef QSMC_SVPCTX_MQH
#define QSMC_SVPCTX_MQH
#include "QSMC_RatesValidation.mqh"
struct QSMC_ContextResult {bool kill_zone;int server_hour;double avwap;bool avwap_ready;};
namespace QSMC_Context {
bool InWindow(int h,int start,int end){if(h<0||h>23||!QSMC_ValidHourWindow(start,end))return false;if(start==end)return true;if(start<end)return h>=start&&h<end;return h>=start||h<end;}
// VWAP anchored to the first closed bar at/after anchor; tick volume is used as weight.
bool Evaluate(const MqlRates &r[],int n,datetime anchor,int start_hour,int end_hour,QSMC_ContextResult &result){QSMC_ContextResult o;ZeroMemory(o);if(!QSMC_ValidateRates(r,n)||!QSMC_ExactTickVolumes(r,n))return false;o.kill_zone=false;o.server_hour=0;o.avwap=0;o.avwap_ready=false;if(n<1||anchor<0||!QSMC_ValidHourWindow(start_hour,end_hour))return false;MqlDateTime dt;if(!TimeToStruct(r[n-1].time,dt)||dt.hour<0||dt.hour>23)return false;o.server_hour=dt.hour;o.kill_zone=InWindow(dt.hour,start_hour,end_hour);double pv=0,v=0;for(int i=0;i<n;i++)if(r[i].time>=anchor){double typ=(r[i].high+r[i].low+r[i].close)/3.0;if(!MathIsValidNumber(typ)||!MathIsValidNumber(typ*(double)r[i].tick_volume)||!MathIsValidNumber(pv+typ*(double)r[i].tick_volume))return false;pv+=typ*(double)r[i].tick_volume;v+=(double)r[i].tick_volume;}if(v>0){o.avwap=pv/v;if(!MathIsValidNumber(o.avwap))return false;o.avwap_ready=true;}result=o;return true;}
}
#endif
