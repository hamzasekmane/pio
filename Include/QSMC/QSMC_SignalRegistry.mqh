#ifndef QSMC_SIGNALREGISTRY_MQH
#define QSMC_SIGNALREGISTRY_MQH
#include "QSMC_Types.mqh"
class CQSMCSignalRegistry {private:QSMC_Signal s[];int count;ulong seq;
void Transition(QSMC_Signal &x,QSMC_SignalState st,datetime t){x.state=st;if(st==QSMC_SIGNAL_ZONE_TOUCHED)x.touch_time=t;if(st==QSMC_SIGNAL_CONFIRMED)x.confirmation_time=t;if(st==QSMC_SIGNAL_INVALIDATED||st==QSMC_SIGNAL_EXPIRED||st==QSMC_SIGNAL_COMPLETED)x.termination_time=t;}
// Reclaim capacity from terminal entries only. Surviving ids are untouched and seq stays monotonic, so identities remain unique and replay-stable.
void CompactTerminal(){int w=0;for(int i=0;i<count;i++)if(s[i].state<QSMC_SIGNAL_INVALIDATED){if(w!=i)s[w]=s[i];w++;}count=w;}
public:CQSMCSignalRegistry(){count=0;seq=0;ArrayResize(s,QSMC_MAX_SIGNALS);}int Count(){return count;}void Clear(){count=0;seq=0;}QSMC_Signal Get(int i){if(i>=0&&i<count)return s[i];QSMC_Signal x;x.id=0;x.state=QSMC_SIGNAL_INVALIDATED;x.direction=QSMC_BIAS_NEUTRAL;x.event_time=0;x.available_time=0;x.touch_time=0;x.confirmation_time=0;x.termination_time=0;x.last_update_time=0;x.level=0;x.distance=0;x.invalidation=0;x.target=0;x.expiry_time=0;return x;}
// Stable within deterministic replay: identical event time, direction, level and available time returns existing identity.
ulong Register(QSMC_Bias dir,datetime event_t,datetime available_t,double level,double invalidation,datetime expiry,double target=0){if(dir==QSMC_BIAS_NEUTRAL)return 0;for(int i=0;i<count;i++)if(s[i].event_time==event_t&&s[i].direction==dir&&s[i].level==level&&s[i].available_time==available_t)return s[i].id;if(count>=QSMC_MAX_SIGNALS){CompactTerminal();if(count>=QSMC_MAX_SIGNALS)return 0;}QSMC_Signal x;x.id=++seq;x.state=QSMC_SIGNAL_DETECTED;x.direction=dir;x.event_time=event_t;x.available_time=available_t;x.touch_time=0;x.confirmation_time=0;x.termination_time=0;x.last_update_time=available_t;x.level=level;x.distance=DBL_MAX;x.invalidation=invalidation;x.expiry_time=expiry;x.target=target;s[count++]=x;return x.id;}
// Transition rules (at most one transition per update; never on the creation candle because bar.time<=available_time is guarded):
// touch = bar trades into level±touch_distance AND closes at/beyond the level in the signal direction (a wick-only pierce is an approach, not a touch).
// DETECTED/WATCHING: touch wins; otherwise within approach distance -> APPROACHING, else WATCHING. APPROACHING->ZONE_TOUCHED on touch.
// ZONE_TOUCHED -> WAITING_CONFIRMATION on a later bar; a later bar closing beyond the level and the prior bar extreme confirms.
// Target touch after confirmation completes. Invalidation is checked before completion; deadline expires. Terminal states are immutable.
void Update(const MqlRates &bar,const MqlRates &previous,double approach_distance,double touch_distance){
for(int i=0;i<count;i++){
if(bar.time<=s[i].available_time||bar.time<=s[i].last_update_time)continue;
if(s[i].state>=QSMC_SIGNAL_INVALIDATED)continue;
s[i].last_update_time=bar.time;
bool invalidated=(s[i].invalidation!=0&&(s[i].direction==QSMC_BIAS_BULL?bar.low<=s[i].invalidation:bar.high>=s[i].invalidation));
bool target_hit=s[i].target>0&&(s[i].direction==QSMC_BIAS_BULL?bar.high>=s[i].target:bar.low<=s[i].target);
if(invalidated){Transition(s[i],QSMC_SIGNAL_INVALIDATED,bar.time);continue;}
if(s[i].expiry_time>0&&bar.time>=s[i].expiry_time){Transition(s[i],QSMC_SIGNAL_EXPIRED,bar.time);continue;}
if(s[i].state==QSMC_SIGNAL_CONFIRMED){if(target_hit)Transition(s[i],QSMC_SIGNAL_COMPLETED,bar.time);continue;}
s[i].distance=MathAbs(bar.close-s[i].level);
bool touched=(bar.low<=s[i].level+touch_distance&&bar.high>=s[i].level-touch_distance&&(s[i].direction==QSMC_BIAS_BULL?bar.close>=s[i].level:bar.close<=s[i].level));
if(s[i].state==QSMC_SIGNAL_DETECTED){if(touched)Transition(s[i],QSMC_SIGNAL_ZONE_TOUCHED,bar.time);else if(s[i].distance<=approach_distance)Transition(s[i],QSMC_SIGNAL_APPROACHING,bar.time);else Transition(s[i],QSMC_SIGNAL_WATCHING,bar.time);continue;}
if(s[i].state==QSMC_SIGNAL_WATCHING){if(touched)Transition(s[i],QSMC_SIGNAL_ZONE_TOUCHED,bar.time);else if(s[i].distance<=approach_distance)Transition(s[i],QSMC_SIGNAL_APPROACHING,bar.time);continue;}
if(s[i].state==QSMC_SIGNAL_APPROACHING){if(touched)Transition(s[i],QSMC_SIGNAL_ZONE_TOUCHED,bar.time);continue;}
if(s[i].state==QSMC_SIGNAL_ZONE_TOUCHED){Transition(s[i],QSMC_SIGNAL_WAITING_CONFIRMATION,bar.time);continue;}
if(s[i].state==QSMC_SIGNAL_WAITING_CONFIRMATION){bool confirm=s[i].direction==QSMC_BIAS_BULL?(bar.close>s[i].level&&bar.close>previous.high):(bar.close<s[i].level&&bar.close<previous.low);if(confirm)Transition(s[i],QSMC_SIGNAL_CONFIRMED,bar.time);}
}
}
};
#endif
