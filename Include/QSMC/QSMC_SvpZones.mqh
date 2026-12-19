#ifndef QSMC_SVPZONES_MQH
#define QSMC_SVPZONES_MQH
#include "QSMC_Types.mqh"
class CQSMCZones {private:QSMC_Zone z[];int count;ulong seq;
// Reclaim capacity from terminal (mitigated/invalid) zones only; surviving ids stay stable and seq stays monotonic.
void CompactTerminal(){int w=0;for(int i=0;i<count;i++)if(z[i].state<QSMC_ZONE_MITIGATED){if(w!=i)z[w]=z[i];w++;}count=w;}
public:CQSMCZones(){count=0;seq=0;ArrayResize(z,QSMC_MAX_ZONES);}int Count(){return count;}void Clear(){count=0;seq=0;}QSMC_Zone Get(int i){return z[i];}bool Add(QSMC_ZoneKind kind,QSMC_Bias dir,datetime event_t,datetime available_t,double low,double high,double invalid){if(low>=high)return false;for(int i=0;i<count;i++)if(z[i].kind==kind&&z[i].event_time==event_t&&z[i].direction==dir)return true;if(count>=QSMC_MAX_ZONES){CompactTerminal();if(count>=QSMC_MAX_ZONES)return false;}QSMC_Zone a;a.id=++seq;a.kind=kind;a.state=QSMC_ZONE_ACTIVE;a.direction=dir;a.event_time=event_t;a.available_time=available_t;a.validation_time=available_t;a.low=low;a.high=high;a.invalidation=invalid;a.temporal_strength=1.0;z[count++]=a;return true;}
// Called once per confirmed closed bar, chronologically after zone availability. The creation bar (bar.time==available_time) never transitions its own zone; the first later overlapping bar touches it.
void Update(const MqlRates &bar){for(int i=0;i<count;i++){if(z[i].state>=QSMC_ZONE_MITIGATED||bar.time<=z[i].available_time)continue;if((z[i].direction==QSMC_BIAS_BULL&&bar.close<z[i].invalidation)||(z[i].direction==QSMC_BIAS_BEAR&&bar.close>z[i].invalidation)){z[i].state=QSMC_ZONE_INVALID;z[i].validation_time=bar.time;continue;}bool overlap=bar.low<=z[i].high&&bar.high>=z[i].low;if(overlap){z[i].state=(z[i].state==QSMC_ZONE_ACTIVE?QSMC_ZONE_TOUCHED:QSMC_ZONE_MITIGATED);z[i].validation_time=bar.time;}}}
};
namespace QSMC_Zones {
// Bullish/bearish three-candle imbalance, discovered at current closed candle only.
bool DetectFVG(const MqlRates &r[],int i,QSMC_Zone &o){if(i<2||i>=ArraySize(r))return false;bool bull=r[i].low>r[i-2].high,bear=r[i].high<r[i-2].low;if(!bull&&!bear)return false;o.kind=QSMC_ZONE_FVG;o.direction=bull?QSMC_BIAS_BULL:QSMC_BIAS_BEAR;o.low=bull?r[i-2].high:r[i].high;o.high=bull?r[i].low:r[i-2].low;o.event_time=r[i-2].time;o.available_time=r[i].time;o.validation_time=r[i].time;o.invalidation=bull?r[i-2].low:r[i-2].high;o.state=QSMC_ZONE_ACTIVE;return true;}
// Order block: last opposite candle before displacement close beyond lookback extreme; validated at displacement close.
bool DetectOB(const MqlRates &r[],int i,int lookback,QSMC_Zone &o){if(i<lookback+1||i>=ArraySize(r))return false;double hh=-DBL_MAX,ll=DBL_MAX;for(int k=i-lookback;k<i;k++){hh=MathMax(hh,r[k].high);ll=MathMin(ll,r[k].low);}bool bull=r[i].close>hh,bear=r[i].close<ll;if(!bull&&!bear)return false;for(int k=i-1;k>=i-lookback;k--){bool opposite=bull?r[k].close<r[k].open:r[k].close>r[k].open;if(opposite){o.kind=QSMC_ZONE_OB;o.direction=bull?QSMC_BIAS_BULL:QSMC_BIAS_BEAR;o.low=r[k].low;o.high=r[k].high;o.event_time=r[k].time;o.available_time=r[i].time;o.validation_time=r[i].time;o.invalidation=bull?r[k].low:r[k].high;o.state=QSMC_ZONE_ACTIVE;return true;}}return false;}
}
#endif
