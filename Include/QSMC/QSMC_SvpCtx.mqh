#ifndef QSMC_SVPCTX_MQH
#define QSMC_SVPCTX_MQH
struct QSMC_ContextResult {bool kill_zone;int server_hour;double avwap;bool avwap_ready;};
namespace QSMC_Context {
bool InWindow(int h,int start,int end){if(start==end)return true;if(start<end)return h>=start&&h<end;return h>=start||h<end;}
// VWAP anchored to the first closed bar at/after anchor; tick volume is used as weight.
bool Evaluate(const MqlRates &r[],int n,datetime anchor,int start_hour,int end_hour,QSMC_ContextResult &o){o.kill_zone=false;o.server_hour=0;o.avwap=0;o.avwap_ready=false;if(n<1)return false;MqlDateTime dt;TimeToStruct(r[n-1].time,dt);o.server_hour=dt.hour;o.kill_zone=InWindow(dt.hour,start_hour,end_hour);double pv=0,v=0;for(int i=0;i<n;i++)if(r[i].time>=anchor){double typ=(r[i].high+r[i].low+r[i].close)/3.0;pv+=typ*(double)r[i].tick_volume;v+=(double)r[i].tick_volume;}if(v>0){o.avwap=pv/v;o.avwap_ready=true;}return true;}
}
#endif
