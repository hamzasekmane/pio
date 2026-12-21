#ifndef QSMC_BUFFER_MQH
#define QSMC_BUFFER_MQH
#include "QSMC_Types.mqh"
#include "QSMC_Math.mqh"
class CQSMCIntegrity {
private: QSMC_BarStamp m_tail[];int m_capacity,m_count;datetime m_last_time;bool m_ready;
bool SameBar(const QSMC_BarStamp &a,const QSMC_BarStamp &b){return a.time==b.time&&a.open==b.open&&a.high==b.high&&a.low==b.low&&a.close==b.close&&a.tick_volume==b.tick_volume&&a.volume==b.volume&&a.spread==b.spread;}
void SaveTail(const QSMC_BarStamp &bars[],int n){int from=MathMax(0,n-m_capacity);m_count=n-from;for(int i=0;i<m_count;i++)m_tail[i]=bars[from+i];m_last_time=bars[n-1].time;m_ready=true;}
public:CQSMCIntegrity(){m_capacity=96;m_count=0;m_last_time=0;m_ready=false;ArrayResize(m_tail,m_capacity);}void Reset(){m_count=0;m_last_time=0;m_ready=false;}
bool CanCopyFrom(CQSMCIntegrity &other){return m_capacity==96&&other.m_capacity==96&&ArraySize(m_tail)>=96&&ArraySize(other.m_tail)>=96&&m_count>=0&&m_count<=96&&other.m_count>=0&&other.m_count<=96;}
bool CopyFrom(CQSMCIntegrity &other){
if(!CanCopyFrom(other))return false;
for(int i=0;i<other.m_count;i++)m_tail[i]=other.m_tail[i];m_count=other.m_count;m_last_time=other.m_last_time;m_ready=other.m_ready;return true;
}
// Chronological closed bars. Compare only actual shared timestamps. Retained window eviction is expected. Gap heuristic: flag short intraday multiples, but exempt long session/weekend closures.
bool Observe(const QSMC_BarStamp &bars[],const int n,bool &reset_required,const int expected_period_seconds=0){if(n<1||n>ArraySize(bars)||expected_period_seconds<0||ArraySize(m_tail)<m_capacity)return false;
for(int i=0;i<n;i++){MqlRates b;ZeroMemory(b);b.time=bars[i].time;b.open=bars[i].open;b.high=bars[i].high;b.low=bars[i].low;b.close=bars[i].close;b.tick_volume=bars[i].tick_volume;b.real_volume=bars[i].volume;b.spread=bars[i].spread;if(!QSMC_ValidRate(b)||(i>0&&b.time<=bars[i-1].time))return false;}
reset_required=false;int new_from=MathMax(0,n-m_capacity);if(m_ready){datetime new_last=bars[n-1].time;if(new_last<m_last_time)reset_required=true;
 datetime overlap_start=(m_tail[0].time>bars[new_from].time?m_tail[0].time:bars[new_from].time);datetime overlap_end=(m_last_time<bars[n-1].time?m_last_time:bars[n-1].time);if(overlap_start<=overlap_end){int old_i=0,new_i=new_from;while(old_i<m_count&&m_tail[old_i].time<overlap_start)old_i++;while(new_i<n&&bars[new_i].time<overlap_start)new_i++;while(old_i<m_count&&new_i<n&&m_tail[old_i].time<=overlap_end&&bars[new_i].time<=overlap_end&&!reset_required){if(m_tail[old_i].time!=bars[new_i].time)reset_required=true;else if(!SameBar(m_tail[old_i],bars[new_i]))reset_required=true;old_i++;new_i++;}if(!reset_required&&((old_i<m_count&&m_tail[old_i].time<=overlap_end)||(new_i<n&&bars[new_i].time<=overlap_end)))reset_required=true;}
 if(!reset_required&&new_last>m_last_time){int prev=-1;for(int j=n-1;j>=new_from;j--)if(bars[j].time<=m_last_time){prev=j;break;}int sec=(expected_period_seconds>0?expected_period_seconds:PeriodSeconds(_Period));if(prev>=0){for(int j=prev+1;j<n;j++){long dt=(long)(bars[j].time-bars[j-1].time);if(sec>0&&dt>(long)sec*3/2&&dt<=21600&&QSMC_Math::DayStart(bars[j].time)==QSMC_Math::DayStart(bars[j-1].time)){reset_required=true;break;}}}else{/* L-2: the old endpoint fell outside the new bounded tail - this was silent, leaving non-overlapping history replacement undetectable. Now: (a) cross-boundary grid continuity (a jump that is not an exact multiple of the expected period is a splice/rebase, not advancement); (b) the normal gap heuristic over the whole unseen window (never checked before, same exemptions). Grid-aligned forward advancement stays silent (Test_IntegrityRolling96 contract); a fully grid-aligned replacement remains observationally equivalent to advancement without out-of-band evidence - documented residual. */long dtc=(long)(bars[0].time-m_last_time);if(sec>0&&dtc%sec!=0)reset_required=true;if(!reset_required){for(int j=1;j<n&&!reset_required;j++){long dt=(long)(bars[j].time-bars[j-1].time);if(sec>0&&dt>(long)sec*3/2&&dt<=21600&&QSMC_Math::DayStart(bars[j].time)==QSMC_Math::DayStart(bars[j-1].time))reset_required=true;}}}}
 }
 if(reset_required)Reset();SaveTail(bars,n);return true;}
datetime LastTime(){return m_last_time;}};
// Resource ceiling for this auxiliary utility (512 KiB), not an analytical
// input/default. Invalid/oversized requests never alter a committed ring.
#define QSMC_MAX_RING_CAPACITY 65536
class CQSMCRingDouble {
private:double m_v[];int m_cap,m_head,m_count;
public:
CQSMCRingDouble(){m_cap=0;m_head=0;m_count=0;}
// Structural validation only; unused slots have no record semantics.
bool ValidState(){
if(m_cap==0)return ArraySize(m_v)==0&&m_head==0&&m_count==0;
if(m_cap<1||m_cap>QSMC_MAX_RING_CAPACITY||ArraySize(m_v)!=m_cap||m_head<0||m_head>=m_cap||m_count<0||m_count>m_cap)return false;
// Prior to the first wrap there cannot be gaps between accepted records.
return m_count==m_cap||m_head==m_count;
}
bool TryInit(int capacity){
if(capacity<1||capacity>QSMC_MAX_RING_CAPACITY)return false;
double next[];if(ArrayResize(next,capacity)!=capacity)return false;ArrayInitialize(next,0);
if(!ArraySwap(m_v,next))return false;
m_cap=capacity;m_head=0;m_count=0;return true;
}
void Init(int capacity){TryInit(capacity);}
bool TryPush(double value){
if(!MathIsValidNumber(value)||!ValidState())return false;
if(m_cap==0&&!TryInit(64))return false;
m_v[m_head]=value;
if(m_head==m_cap-1)m_head=0;else m_head++;
if(m_count<m_cap)m_count++;
return true;
}
void Push(double value){TryPush(value);}
int Size(){return ValidState()?m_count:0;}
bool TryAt(int i,double &out){
if(!ValidState()||i<0||i>=m_count)return false;
// Difference and a single wrap avoid head-count+i+cap signed overflow.
int first=m_head-m_count;if(first<0)first+=m_cap;
int until_wrap=m_cap-first;int index=i<until_wrap?first+i:i-until_wrap;
if(index<0||index>=m_cap||!MathIsValidNumber(m_v[index]))return false;
out=m_v[index];return true;
}
double At(int i){double out=0;TryAt(i,out);return out;}
};
#endif
