#ifndef QSMC_BUFFER_MQH
#define QSMC_BUFFER_MQH
#include "QSMC_Types.mqh"
class CQSMCIntegrity {
private: QSMC_BarStamp m_tail[];int m_capacity,m_count;datetime m_last_time;bool m_ready;
ulong HashBar(const QSMC_BarStamp &b){ulong h=1469598103934665603;h=(h^(ulong)b.time)*1099511628211;h=(h^(ulong)MathRound(b.open*100000000))*1099511628211;h=(h^(ulong)MathRound(b.high*100000000))*1099511628211;h=(h^(ulong)MathRound(b.low*100000000))*1099511628211;h=(h^(ulong)MathRound(b.close*100000000))*1099511628211;h=(h^(ulong)b.tick_volume)*1099511628211;h=(h^(ulong)b.volume)*1099511628211;h=(h^(ulong)b.spread)*1099511628211;return h;}
void SaveTail(const QSMC_BarStamp &bars[],int n){int from=MathMax(0,n-m_capacity);m_count=n-from;for(int i=0;i<m_count;i++)m_tail[i]=bars[from+i];m_last_time=bars[n-1].time;m_ready=true;}
public:CQSMCIntegrity(){m_capacity=96;m_count=0;m_last_time=0;m_ready=false;ArrayResize(m_tail,m_capacity);}void Reset(){m_count=0;m_last_time=0;m_ready=false;}
// Chronological closed bars. Compare only actual shared timestamps. Retained window eviction is expected. Gap heuristic: flag short intraday multiples, but exempt long session/weekend closures.
bool Observe(const QSMC_BarStamp &bars[],const int n,bool &reset_required,const int expected_period_seconds=0){reset_required=false;if(n<1)return false;int new_from=MathMax(0,n-m_capacity);if(m_ready){datetime new_last=bars[n-1].time;if(new_last<m_last_time)reset_required=true;
 datetime overlap_start=(m_tail[0].time>bars[new_from].time?m_tail[0].time:bars[new_from].time);datetime overlap_end=(m_last_time<bars[n-1].time?m_last_time:bars[n-1].time);if(overlap_start<=overlap_end){int old_i=0,new_i=new_from;while(old_i<m_count&&m_tail[old_i].time<overlap_start)old_i++;while(new_i<n&&bars[new_i].time<overlap_start)new_i++;while(old_i<m_count&&new_i<n&&m_tail[old_i].time<=overlap_end&&bars[new_i].time<=overlap_end&&!reset_required){if(m_tail[old_i].time!=bars[new_i].time)reset_required=true;else if(HashBar(m_tail[old_i])!=HashBar(bars[new_i]))reset_required=true;old_i++;new_i++;}if(!reset_required&&((old_i<m_count&&m_tail[old_i].time<=overlap_end)||(new_i<n&&bars[new_i].time<=overlap_end)))reset_required=true;}
 if(!reset_required&&new_last>m_last_time){int prev=-1;for(int j=n-1;j>=new_from;j--)if(bars[j].time<=m_last_time){prev=j;break;}if(prev>=0){int sec=(expected_period_seconds>0?expected_period_seconds:PeriodSeconds(_Period));for(int j=prev+1;j<n;j++){long dt=(long)(bars[j].time-bars[j-1].time);if(sec>0&&dt>sec*3/2&&dt<=21600&&(bars[j].time-(bars[j].time%86400))==(bars[j-1].time-(bars[j-1].time%86400))){reset_required=true;break;}}}else{/* The old endpoint fell outside the new bounded tail. No interval evidence remains; do not infer a gap from window movement alone. */}}
 }
 if(reset_required)Reset();SaveTail(bars,n);return true;}
datetime LastTime(){return m_last_time;}};
class CQSMCRingDouble {private:double m_v[];int m_cap,m_head,m_count;public:CQSMCRingDouble(){m_cap=0;m_head=0;m_count=0;}void Init(int capacity){m_cap=MathMax(1,capacity);ArrayResize(m_v,m_cap);m_head=0;m_count=0;}void Push(double v){if(m_cap<1)Init(64);m_v[m_head]=v;m_head=(m_head+1)%m_cap;m_count=MathMin(m_count+1,m_cap);}int Size(){return m_count;}double At(int i){if(i<0||i>=m_count)return 0;return m_v[(m_head-m_count+i+m_cap)%m_cap];}};
#endif
