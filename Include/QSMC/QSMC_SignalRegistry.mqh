#ifndef QSMC_SIGNALREGISTRY_MQH
#define QSMC_SIGNALREGISTRY_MQH
#include "QSMC_Types.mqh"
// Explanation payload (spec 7): detection reason, required confirmation and
// lifecycle state as text, composed on demand from stored fields - nothing
// derived is duplicated into the signal itself.
string QSMC_DetectionKindText(QSMC_DetectionKind k){
switch(k){
case QSMC_DETECT_BOS:return "BOS";
case QSMC_DETECT_CHOCH:return "CHoCH";
case QSMC_DETECT_MSS:return "MSS";
case QSMC_DETECT_EQUAL_LEVEL:return "equal level";
case QSMC_DETECT_SWEEP_REJECTION:return "sweep rejection";
case QSMC_DETECT_SWEEP_ACCEPTANCE:return "sweep acceptance";
case QSMC_DETECT_PDH:return "PDH sweep";
case QSMC_DETECT_PDL:return "PDL sweep";
case QSMC_DETECT_FVG:return "FVG";
case QSMC_DETECT_OB:return "order block";
}
return "unknown";}
string QSMC_SignalStateText(QSMC_SignalState st){
switch(st){
case QSMC_SIGNAL_DETECTED:return "DETECTED";
case QSMC_SIGNAL_WATCHING:return "WATCHING";
case QSMC_SIGNAL_APPROACHING:return "APPROACHING";
case QSMC_SIGNAL_ZONE_TOUCHED:return "ZONE_TOUCHED";
case QSMC_SIGNAL_WAITING_CONFIRMATION:return "WAITING_CONFIRMATION";
case QSMC_SIGNAL_CONFIRMED:return "CONFIRMED";
case QSMC_SIGNAL_INVALIDATED:return "INVALIDATED";
case QSMC_SIGNAL_EXPIRED:return "EXPIRED";
case QSMC_SIGNAL_COMPLETED:return "COMPLETED";
}
return "UNKNOWN";}
// The confirmation this signal requires: a close beyond the level in the
// signal direction AND beyond the prior bar's extreme (mirrors the Update
// rule; a wick-only pierce is a touch, never a confirmation).
string QSMC_RequiredConfirmationText(const QSMC_Signal &x){
return x.direction==QSMC_BIAS_BULL
?"close above level and above prior bar high"
:"close below level and below prior bar low";}
string QSMC_ExplainSignal(const QSMC_Signal &x){
return "#"+IntegerToString((int)x.id)+" "+QSMC_DetectionKindText(x.kind)
+" "+QSMC_SignalStateText(x.state)
+" level="+DoubleToString(x.level,_Digits)
// R1: never-before-updated signals carry distance=DBL_MAX; print n/a instead
// of a 309-digit sentinel (rendering concern lived in the dashboard only).
+" distance="+(x.distance>=DBL_MAX?"n/a":DoubleToString(x.distance,_Digits))
+" invalidation="+DoubleToString(x.invalidation,_Digits)
+" target="+DoubleToString(x.target,_Digits)
+" detected="+(string)x.event_time
+" required: "+QSMC_RequiredConfirmationText(x);}
class CQSMCSignalRegistry {private:QSMC_Signal s[];int count;ulong seq;
void Transition(QSMC_Signal &x,QSMC_SignalState st,datetime t){x.state=st;
if(st==QSMC_SIGNAL_WATCHING)x.watching_time=t;
if(st==QSMC_SIGNAL_APPROACHING)x.approaching_time=t;
if(st==QSMC_SIGNAL_ZONE_TOUCHED)x.touch_time=t;
if(st==QSMC_SIGNAL_WAITING_CONFIRMATION)x.waiting_time=t;
if(st==QSMC_SIGNAL_CONFIRMED)x.confirmation_time=t;
if(st==QSMC_SIGNAL_INVALIDATED||st==QSMC_SIGNAL_EXPIRED||st==QSMC_SIGNAL_COMPLETED)x.termination_time=t;}
// Reclaim capacity from terminal entries only. Surviving ids are untouched and seq stays monotonic, so identities remain unique and replay-stable.
void CompactTerminal(){int w=0;for(int i=0;i<count;i++)if(s[i].state<QSMC_SIGNAL_INVALIDATED){if(w!=i)s[w]=s[i];w++;}count=w;}
public:CQSMCSignalRegistry(){count=0;seq=0;ArrayResize(s,QSMC_MAX_SIGNALS);}int Count(){return count;}void Clear(){count=0;seq=0;}QSMC_Signal Get(int i){if(i>=0&&i<count)return s[i];QSMC_Signal x;x.id=0;x.state=QSMC_SIGNAL_INVALIDATED;x.direction=QSMC_BIAS_NEUTRAL;x.event_time=0;x.available_time=0;x.touch_time=0;x.confirmation_time=0;x.termination_time=0;x.last_update_time=0;x.level=0;x.distance=0;x.invalidation=0;x.target=0;x.expiry_time=0;x.kind=QSMC_DETECT_NONE;x.zone_low=0;x.zone_high=0;x.watching_time=0;x.approaching_time=0;x.waiting_time=0;return x;}
// Stable within deterministic replay: identical event time, direction, level and available time returns existing identity.
ulong Register(QSMC_Bias dir,datetime event_t,datetime available_t,double level,double invalidation,datetime expiry,double target=0,QSMC_DetectionKind kind=QSMC_DETECT_NONE,const double zone_low=0,const double zone_high=0){if(dir==QSMC_BIAS_NEUTRAL)return 0;for(int i=0;i<count;i++)if(s[i].event_time==event_t&&s[i].direction==dir&&s[i].level==level&&s[i].available_time==available_t)return s[i].id;if(count>=QSMC_MAX_SIGNALS){CompactTerminal();if(count>=QSMC_MAX_SIGNALS)return 0;}QSMC_Signal x;x.id=++seq;x.state=QSMC_SIGNAL_DETECTED;x.direction=dir;x.event_time=event_t;x.available_time=available_t;x.touch_time=0;x.confirmation_time=0;x.termination_time=0;x.last_update_time=available_t;x.level=level;x.distance=DBL_MAX;x.invalidation=invalidation;x.expiry_time=expiry;x.target=target;x.kind=kind;x.zone_low=zone_low;x.zone_high=zone_high;x.watching_time=0;x.approaching_time=0;x.waiting_time=0;s[count++]=x;return x.id;}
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
// M-5: zone-born signals (FVG/OB, bounds stored at Register) touch when the
// bar trades into the zone bounds; level-only signals keep the
// level+-touch_distance band. The close condition is unchanged (close at/
// beyond the level in the signal direction) so a wick-only pierce is still
// an approach, never a touch.
bool has_zone=s[i].zone_high>s[i].zone_low;
double t_lo=has_zone?s[i].zone_low:s[i].level-touch_distance;
double t_hi=has_zone?s[i].zone_high:s[i].level+touch_distance;
bool touched=(bar.low<=t_hi&&bar.high>=t_lo&&(s[i].direction==QSMC_BIAS_BULL?bar.close>=s[i].level:bar.close<=s[i].level));
if(s[i].state==QSMC_SIGNAL_DETECTED){if(touched)Transition(s[i],QSMC_SIGNAL_ZONE_TOUCHED,bar.time);else if(s[i].distance<=approach_distance)Transition(s[i],QSMC_SIGNAL_APPROACHING,bar.time);else Transition(s[i],QSMC_SIGNAL_WATCHING,bar.time);continue;}
if(s[i].state==QSMC_SIGNAL_WATCHING){if(touched)Transition(s[i],QSMC_SIGNAL_ZONE_TOUCHED,bar.time);else if(s[i].distance<=approach_distance)Transition(s[i],QSMC_SIGNAL_APPROACHING,bar.time);continue;}
if(s[i].state==QSMC_SIGNAL_APPROACHING){if(touched)Transition(s[i],QSMC_SIGNAL_ZONE_TOUCHED,bar.time);continue;}
if(s[i].state==QSMC_SIGNAL_ZONE_TOUCHED){Transition(s[i],QSMC_SIGNAL_WAITING_CONFIRMATION,bar.time);continue;}
if(s[i].state==QSMC_SIGNAL_WAITING_CONFIRMATION){bool confirm=s[i].direction==QSMC_BIAS_BULL?(bar.close>s[i].level&&bar.close>previous.high):(bar.close<s[i].level&&bar.close<previous.low);if(confirm)Transition(s[i],QSMC_SIGNAL_CONFIRMED,bar.time);}
}
}
};
#endif
