#ifndef QSMC_SVPZONES_MQH
#define QSMC_SVPZONES_MQH
#include "QSMC_Types.mqh"
#include "QSMC_RatesValidation.mqh"
#include "QSMC_SvpTemporalOB.mqh"
// Explanation payload for zones (spec 5/7): kind, state, touch history and
// transition stamps, composed on demand from stored fields.
string QSMC_ZoneKindText(QSMC_ZoneKind k){
switch(k){
case QSMC_ZONE_OB:return "order block";
case QSMC_ZONE_FVG:return "FVG";
}
return "unknown";}
string QSMC_ZoneStateText(QSMC_ZoneState st){
switch(st){
case QSMC_ZONE_ACTIVE:return "ACTIVE";
case QSMC_ZONE_TOUCHED:return "TOUCHED";
case QSMC_ZONE_MITIGATED:return "MITIGATED";
case QSMC_ZONE_INVALID:return "INVALIDATED";
case QSMC_ZONE_EXPIRED:return "EXPIRED";
}
return "UNKNOWN";}
string QSMC_ExplainZone(const QSMC_Zone &x){
if(!QSMC_ValidZoneFacts(x))return "";
return "#"+IntegerToString((long)x.id)+" "+QSMC_ZoneKindText(x.kind)
+" "+QSMC_ZoneStateText(x.state)
+" "+(x.direction==QSMC_BIAS_BULL?"bullish":"bearish")
+" ["+DoubleToString(x.low,_Digits)+","+DoubleToString(x.high,_Digits)+"]"
+" invalidation="+DoubleToString(x.invalidation,_Digits)
+" event="+(string)x.event_time
+" available="+(string)x.available_time
+" touches="+IntegerToString(x.touch_count)
+" first_touch="+(string)x.first_touch_time
+" mitigated="+(string)x.mitigated_time
+" invalidated="+(string)x.invalidated_time
+" expired="+(string)x.expired_time;}
class CQSMCZones {private:QSMC_Zone z[];int count;ulong seq;datetime last_evaluation_time,last_decay_time;
// Reclaim capacity from terminal (mitigated/invalid/expired) zones only; surviving ids stay stable and seq stays monotonic.
void CompactTerminal(){int w=0;for(int i=0;i<count;i++)if(z[i].state<QSMC_ZONE_MITIGATED){if(w!=i)z[w]=z[i];w++;}count=w;}
public:CQSMCZones(){count=0;seq=0;last_evaluation_time=0;last_decay_time=0;ArrayResize(z,QSMC_MAX_ZONES);}int Count(){return count;}void Clear(){count=0;seq=0;last_evaluation_time=0;last_decay_time=0;}QSMC_Zone Get(int i){if(i>=0&&i<count)return z[i];QSMC_Zone empty;ZeroMemory(empty);empty.state=QSMC_ZONE_INVALID;return empty;}
// Bounded owned-state copy for transactional evaluation. No resize or raw
// external payload is accepted; capacity checks precede every write.
bool StorageReady(){return count>=0&&count<=QSMC_MAX_ZONES&&ArraySize(z)>=QSMC_MAX_ZONES;}
bool CopyFrom(CQSMCZones &other){
if(!StorageReady()||!other.StorageReady())return false;
for(int i=0;i<other.count;i++)z[i]=other.z[i];
count=other.count;seq=other.seq;last_evaluation_time=other.last_evaluation_time;last_decay_time=other.last_decay_time;return true;
}
// M-4a: apply the temporal-decay weight to every live zone for this bar
// (half_life_seconds<=0 is a no-op, so zero-init params keep legacy
// strength==1.0 behaviour).
bool CanDecay(const datetime asof,const double half_life_seconds){
if(!MathIsValidNumber(half_life_seconds)||half_life_seconds<=0||asof<=0||asof<last_evaluation_time||asof<last_decay_time)return false;
for(int i=0;i<count;i++){double value=0;if(asof<z[i].available_time||!QSMC_TemporalOB::TryAgeWeight(z[i].event_time,asof,half_life_seconds,value))return false;}
return true;
}
void Decay(const datetime asof,const double half_life_seconds){
if(!CanDecay(asof,half_life_seconds))return;
for(int i=0;i<count;i++)QSMC_TemporalOB::ApplyDecay(z[i],asof,half_life_seconds);
last_decay_time=asof;
}
// expiry<=0 means the zone never expires (direct/unit use); the engine passes
// available + signal_expiry_bars*period, mirroring signal expiry semantics.
bool Add(QSMC_ZoneKind kind,QSMC_Bias dir,datetime event_t,datetime available_t,double low,double high,double invalid,datetime expiry=0){
if((kind!=QSMC_ZONE_OB&&kind!=QSMC_ZONE_FVG)||(dir!=QSMC_BIAS_BULL&&dir!=QSMC_BIAS_BEAR))return false;
if(event_t<=0||available_t<event_t||(expiry>0&&expiry<=available_t))return false;
if(!MathIsValidNumber(low)||!MathIsValidNumber(high)||!MathIsValidNumber(invalid)||low>=high||!MathIsValidNumber(high-low))return false;
for(int i=0;i<count;i++)if(z[i].kind==kind&&z[i].event_time==event_t&&z[i].direction==dir)return true;
if(available_t<last_evaluation_time||available_t<last_decay_time)return false;
if(seq>=9223372036854775807)return false;
if(count>=QSMC_MAX_ZONES){CompactTerminal();if(count>=QSMC_MAX_ZONES)return false;}QSMC_Zone a;a.id=++seq;a.kind=kind;a.state=QSMC_ZONE_ACTIVE;a.direction=dir;a.event_time=event_t;a.available_time=available_t;a.validation_time=available_t;a.low=low;a.high=high;a.invalidation=invalid;a.temporal_strength=1.0;a.touch_count=0;a.first_touch_time=0;a.mitigated_time=0;a.invalidated_time=0;a.expired_time=0;a.expiry_time=expiry;z[count++]=a;return true;}
// Called once per confirmed closed bar, chronologically after zone availability. The creation bar (bar.time==available_time) never transitions its own zone; the first later overlapping bar touches it.
// Transition order is conservative: invalidation beats expiry, expiry beats touch. Touch history counts every overlapping bar (first touch stamps first_touch_time; a later overlap mitigates and stamps mitigated_time).
// Reject duplicate/stale/invalid evaluations before counting any touches.
void Update(const MqlRates &bar){if(!QSMC_ValidRate(bar)||bar.time<=last_evaluation_time||bar.time<last_decay_time)return;last_evaluation_time=bar.time;for(int i=0;i<count;i++){if(z[i].state>=QSMC_ZONE_MITIGATED||bar.time<=z[i].available_time)continue;if((z[i].direction==QSMC_BIAS_BULL&&bar.close<z[i].invalidation)||(z[i].direction==QSMC_BIAS_BEAR&&bar.close>z[i].invalidation)){z[i].state=QSMC_ZONE_INVALID;z[i].invalidated_time=bar.time;z[i].validation_time=bar.time;continue;}if(z[i].expiry_time>0&&bar.time>=z[i].expiry_time){z[i].state=QSMC_ZONE_EXPIRED;z[i].expired_time=bar.time;z[i].validation_time=bar.time;continue;}bool overlap=bar.low<=z[i].high&&bar.high>=z[i].low;if(overlap){z[i].touch_count++;if(z[i].first_touch_time==0)z[i].first_touch_time=bar.time;z[i].state=(z[i].state==QSMC_ZONE_ACTIVE?QSMC_ZONE_TOUCHED:QSMC_ZONE_MITIGATED);if(z[i].state==QSMC_ZONE_MITIGATED)z[i].mitigated_time=bar.time;z[i].validation_time=bar.time;}}}
};
namespace QSMC_Zones {
// Bullish/bearish three-candle imbalance, discovered at current closed candle only.
bool DetectFVG(const MqlRates &r[],int i,QSMC_Zone &o){if(i<2||i>=ArraySize(r)||!QSMC_ValidateRates(r,i+1))return false;bool bull=r[i].low>r[i-2].high,bear=r[i].high<r[i-2].low;if(!bull&&!bear)return false;
double gap=bull?r[i].low-r[i-2].high:r[i-2].low-r[i].high;if(!MathIsValidNumber(gap))return false;
ZeroMemory(o);o.temporal_strength=1;o.kind=QSMC_ZONE_FVG;o.direction=bull?QSMC_BIAS_BULL:QSMC_BIAS_BEAR;o.low=bull?r[i-2].high:r[i].high;o.high=bull?r[i].low:r[i-2].low;o.event_time=r[i-2].time;o.available_time=r[i].time;o.validation_time=r[i].time;o.invalidation=bull?r[i-2].low:r[i-2].high;o.state=QSMC_ZONE_ACTIVE;return true;}
// Order block: last opposite candle before displacement close beyond lookback extreme; validated at displacement close.
bool DetectOB(const MqlRates &r[],int i,int lookback,QSMC_Zone &o){if(lookback<1||i<0||i>=ArraySize(r)||lookback>=i||!QSMC_ValidateRates(r,i+1))return false;double hh=-DBL_MAX,ll=DBL_MAX;for(int k=i-lookback;k<i;k++){hh=MathMax(hh,r[k].high);ll=MathMin(ll,r[k].low);}bool bull=r[i].close>hh,bear=r[i].close<ll;if(!bull&&!bear)return false;for(int k=i-1;k>=i-lookback;k--){bool opposite=bull?r[k].close<r[k].open:r[k].close>r[k].open;if(opposite){if(r[k].high<=r[k].low)return false;ZeroMemory(o);o.temporal_strength=1;o.kind=QSMC_ZONE_OB;o.direction=bull?QSMC_BIAS_BULL:QSMC_BIAS_BEAR;o.low=r[k].low;o.high=r[k].high;o.event_time=r[k].time;o.available_time=r[i].time;o.validation_time=r[i].time;o.invalidation=bull?r[k].low:r[k].high;o.state=QSMC_ZONE_ACTIVE;return true;}}return false;}
}
#endif
