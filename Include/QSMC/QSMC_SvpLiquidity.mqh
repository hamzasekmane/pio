#ifndef QSMC_SVPLIQUIDITY_MQH
#define QSMC_SVPLIQUIDITY_MQH
#include "QSMC_Types.mqh"
#include "QSMC_SvpSession.mqh"
namespace QSMC_Liquidity {
// M-3/M-7: delegates to the shared QSMC_Session::PriorDay scan. The old
// inline copy wrote +-DBL_MAX into the out-params BEFORE deciding the scan
// had failed (audit M-7); the shared scan only writes on success, so a
// failed lookup leaves the engine's previous PDH/PDL untouched.
bool PDH_PDL(const MqlRates &r[],int n,double &pdh,double &pdl){return QSMC_Session::PriorDay(r,n,pdh,pdl);}
QSMC_SweepResult ClassifySweep(const MqlRates &bar,double level,bool high_side){if(!QSMC_ValidRate(bar)||!MathIsValidNumber(level))return QSMC_SWEEP_NONE;if(high_side){if(bar.high<=level)return QSMC_SWEEP_NONE;return bar.close<level?QSMC_SWEEP_REJECTION:QSMC_SWEEP_ACCEPTANCE;}if(bar.low>=level)return QSMC_SWEEP_NONE;return bar.close>level?QSMC_SWEEP_REJECTION:QSMC_SWEEP_ACCEPTANCE;}
bool EqualLevel(double a,double b,double tolerance){return MathIsValidNumber(a)&&MathIsValidNumber(b)&&MathIsValidNumber(tolerance)&&tolerance>=0&&MathIsValidNumber(a-b)&&MathAbs(a-b)<=tolerance;}
}
class CQSMCLiquidityBook {private:QSMC_LiquidityLevel a[];int count;ulong seq;datetime last_evaluation_time;
// Reclaim capacity from terminal (swept/accepted/invalidated) levels only; surviving ids stay stable and seq stays monotonic.
void CompactTerminal(){int w=0;for(int i=0;i<count;i++)if(a[i].state==QSMC_LIQ_ACTIVE){if(w!=i)a[w]=a[i];w++;}count=w;}
public:CQSMCLiquidityBook(){count=0;seq=0;last_evaluation_time=0;ArrayResize(a,QSMC_MAX_LIQUIDITY);}int Count(){return count;}QSMC_LiquidityLevel Get(int i){if(i>=0&&i<count)return a[i];QSMC_LiquidityLevel x;x.id=0;x.price=0;x.event_time=0;x.available_time=0;x.transition_time=0;x.touches=0;x.is_high=false;x.state=QSMC_LIQ_INVALIDATED;return x;}void Clear(){count=0;seq=0;last_evaluation_time=0;}
// Bounded owned-state copy for transactional evaluation. No resize or raw
// external payload is accepted; capacity checks precede every write.
bool StorageReady(){return count>=0&&count<=QSMC_MAX_LIQUIDITY&&ArraySize(a)>=QSMC_MAX_LIQUIDITY;}
bool CopyFrom(CQSMCLiquidityBook &other){
if(!StorageReady()||!other.StorageReady())return false;
for(int i=0;i<other.count;i++)a[i]=other.a[i];
count=other.count;seq=other.seq;last_evaluation_time=other.last_evaluation_time;return true;
}
ulong Add(double price,bool high_side,datetime event_time,datetime available_time,double merge_tolerance=0){
if(!MathIsValidNumber(price)||!MathIsValidNumber(merge_tolerance)||merge_tolerance<0||event_time<=0||available_time<event_time)return 0;
// Repeated observation identity is not another touch. Distinct observations
// may still merge under the legacy tolerance rule.
for(int i=0;i<count;i++)if(a[i].is_high==high_side&&a[i].price==price&&a[i].event_time==event_time&&a[i].available_time==available_time)return a[i].id;
if(available_time<last_evaluation_time)return 0;
for(int i=0;i<count;i++)if(a[i].is_high==high_side&&a[i].state==QSMC_LIQ_ACTIVE&&MathAbs(a[i].price-price)<=merge_tolerance){if(a[i].touches>=2147483647)return 0;a[i].touches++;return a[i].id;}if(seq>=9223372036854775807)return 0;
if(count>=QSMC_MAX_LIQUIDITY){CompactTerminal();if(count>=QSMC_MAX_LIQUIDITY)return 0;}QSMC_LiquidityLevel x;x.id=++seq;x.price=price;x.is_high=high_side;x.event_time=event_time;x.available_time=available_time;x.transition_time=available_time;x.touches=1;x.state=QSMC_LIQ_ACTIVE;a[count++]=x;return x.id;}
// One state transition per stable level. A wick-return is SWEPT; close-through is ACCEPTED. Repeated bars cannot emit another event.
void Invalidate(int index,datetime when){if(index>=0&&index<count&&a[index].state==QSMC_LIQ_ACTIVE&&when>=a[index].available_time&&when>=last_evaluation_time){a[index].state=QSMC_LIQ_INVALIDATED;a[index].transition_time=when;last_evaluation_time=when;}}
bool Process(int index,const MqlRates &bar,QSMC_SweepResult &event){event=QSMC_SWEEP_NONE;if(index<0||index>=count||!QSMC_ValidRate(bar)||bar.time<last_evaluation_time)return false;if(a[index].state!=QSMC_LIQ_ACTIVE||bar.time<a[index].available_time)return false;last_evaluation_time=bar.time;event=QSMC_Liquidity::ClassifySweep(bar,a[index].price,a[index].is_high);if(event==QSMC_SWEEP_NONE)return false;a[index].state=(event==QSMC_SWEEP_REJECTION?QSMC_LIQ_SWEPT:QSMC_LIQ_ACCEPTED);a[index].transition_time=bar.time;return true;}
};
#endif
