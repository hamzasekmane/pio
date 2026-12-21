#ifndef QSMC_SIGNALREGISTRY_MQH
#define QSMC_SIGNALREGISTRY_MQH
#include "QSMC_Types.mqh"
#include "QSMC_AnalysisSnapshot.mqh"
#include "QSMC_RatesValidation.mqh"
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
if(!QSMC_ValidSignalFacts(x))return "";
return x.direction==QSMC_BIAS_BULL
?"close above level and above prior bar high"
:"close below level and below prior bar low";}
string QSMC_ExplainSignal(const QSMC_Signal &x){
if(!QSMC_ValidSignalFacts(x))return "";
return "#"+IntegerToString((long)x.id)+" "+QSMC_DetectionKindText(x.kind)
+" "+QSMC_SignalStateText(x.state)
+" level="+DoubleToString(x.level,_Digits)
// R1: never-before-updated signals carry distance=DBL_MAX; print n/a instead
// of a 309-digit sentinel (rendering concern lived in the dashboard only).
+" distance="+(x.distance>=DBL_MAX?"n/a":DoubleToString(x.distance,_Digits))
+" invalidation="+DoubleToString(x.invalidation,_Digits)
+" target="+DoubleToString(x.target,_Digits)
+" detected="+(string)x.event_time
+" required: "+QSMC_RequiredConfirmationText(x);}
// Published explanation: numerical references come only from the snapshot.
// Legacy one-argument explanation above remains a causal-state diagnostic.
string QSMC_ExplainSignal(const QSMC_Signal &x,const QSMC_SignalDistances &d,const int digits){
if(!QSMC_ValidSignalFacts(x)||digits<0||digits>16||d.signal_id!=x.id||!MathIsValidNumber(d.trigger)||!MathIsValidNumber(d.invalidation))return "";
return "#"+IntegerToString((long)x.id)+" "+QSMC_DetectionKindText(x.kind)+" "+QSMC_SignalStateText(x.state)
+" level="+DoubleToString(x.level,digits)
+" trigger_distance="+(d.trigger_ready?DoubleToString(d.trigger,digits):"n/a")
+" invalidation="+DoubleToString(x.invalidation,digits)
+" invalidation_distance="+(d.invalidation_ready?DoubleToString(d.invalidation,digits):"n/a")
+" target="+DoubleToString(x.target,digits)+" detected="+(string)x.event_time
+" last_confirmation="+(string)x.confirmation_time
+" required: "+QSMC_RequiredConfirmationText(x);
}
class CQSMCSignalRegistry {private:QSMC_Signal s[];int count;ulong seq;datetime last_evaluation_time;
void Transition(QSMC_Signal &x,QSMC_SignalState st,datetime t){x.state=st;
if(st==QSMC_SIGNAL_WATCHING)x.watching_time=t;
if(st==QSMC_SIGNAL_APPROACHING)x.approaching_time=t;
if(st==QSMC_SIGNAL_ZONE_TOUCHED)x.touch_time=t;
if(st==QSMC_SIGNAL_WAITING_CONFIRMATION)x.waiting_time=t;
if(st==QSMC_SIGNAL_CONFIRMED)x.confirmation_time=t;
if(st==QSMC_SIGNAL_INVALIDATED||st==QSMC_SIGNAL_EXPIRED||st==QSMC_SIGNAL_COMPLETED)x.termination_time=t;}
// Reclaim capacity from terminal entries only. Surviving ids are untouched and seq stays monotonic, so identities remain unique and replay-stable.
void CompactTerminal(){int w=0;for(int i=0;i<count;i++)if(s[i].state<QSMC_SIGNAL_INVALIDATED){if(w!=i)s[w]=s[i];w++;}count=w;}
public:CQSMCSignalRegistry(){count=0;seq=0;last_evaluation_time=0;ArrayResize(s,QSMC_MAX_SIGNALS);}int Count(){return count;}void Clear(){count=0;seq=0;last_evaluation_time=0;}QSMC_Signal Get(int i){if(i>=0&&i<count)return s[i];QSMC_Signal x;x.id=0;x.state=QSMC_SIGNAL_INVALIDATED;x.direction=QSMC_BIAS_NEUTRAL;x.event_time=0;x.available_time=0;x.touch_time=0;x.confirmation_time=0;x.termination_time=0;x.last_update_time=0;x.level=0;x.distance=0;x.invalidation=0;x.target=0;x.expiry_time=0;x.kind=QSMC_DETECT_NONE;x.zone_low=0;x.zone_high=0;x.watching_time=0;x.approaching_time=0;x.waiting_time=0;return x;}
// Bounded owned-state copy for transactional evaluation. No resize or raw
// external payload is accepted; capacity checks precede every write.
bool StorageReady(){return count>=0&&count<=QSMC_MAX_SIGNALS&&ArraySize(s)>=QSMC_MAX_SIGNALS;}
bool CopyFrom(CQSMCSignalRegistry &other){
if(!StorageReady()||!other.StorageReady())return false;
for(int i=0;i<other.count;i++)s[i]=other.s[i];
count=other.count;seq=other.seq;last_evaluation_time=other.last_evaluation_time;return true;
}
// Stable within deterministic replay: identical event time, direction, level and available time returns existing identity.
ulong Register(QSMC_Bias dir,datetime event_t,datetime available_t,double level,double invalidation,datetime expiry,double target=0,QSMC_DetectionKind kind=QSMC_DETECT_NONE,const double zone_low=0,const double zone_high=0){
// Reject before duplicate lookup, compaction, or identity allocation. Zero
// expiry/invalidation/target and the (0,0) absent zone remain legacy sentinels.
if(dir!=QSMC_BIAS_BULL&&dir!=QSMC_BIAS_BEAR)return 0;
if(kind<QSMC_DETECT_NONE||kind>QSMC_DETECT_OB)return 0;
if(event_t<=0||available_t<event_t||expiry<0||(expiry!=0&&expiry<=available_t))return 0;
if(!MathIsValidNumber(level)||!MathIsValidNumber(invalidation)||!MathIsValidNumber(target)||!MathIsValidNumber(zone_low)||!MathIsValidNumber(zone_high))return 0;
if((zone_low!=0||zone_high!=0)&&(zone_high<=zone_low||level<zone_low||level>zone_high||!MathIsValidNumber(zone_high-zone_low)))return 0;
if(invalidation!=0&&(dir==QSMC_BIAS_BULL?invalidation>level:invalidation<level))return 0;
if(target!=0&&(dir==QSMC_BIAS_BULL?target<=level:target>=level))return 0;
for(int i=0;i<count;i++)if(s[i].event_time==event_t&&s[i].direction==dir&&s[i].level==level&&s[i].available_time==available_t)return s[i].id;
// Repeated identities remain replay-safe; a new event cannot enter the past.
if(available_t<last_evaluation_time)return 0;
if(seq>=9223372036854775807)return 0;
if(count>=QSMC_MAX_SIGNALS){CompactTerminal();if(count>=QSMC_MAX_SIGNALS)return 0;}QSMC_Signal x;x.id=++seq;x.state=QSMC_SIGNAL_DETECTED;x.direction=dir;x.event_time=event_t;x.available_time=available_t;x.touch_time=0;x.confirmation_time=0;x.termination_time=0;x.last_update_time=available_t;x.level=level;x.distance=DBL_MAX;x.invalidation=invalidation;x.expiry_time=expiry;x.target=target;x.kind=kind;x.zone_low=zone_low;x.zone_high=zone_high;x.watching_time=0;x.approaching_time=0;x.waiting_time=0;s[count++]=x;return x.id;}
// Transition rules (at most one transition per update; never on the creation candle because bar.time<=available_time is guarded):
// touch = bar trades into level±touch_distance AND closes at/beyond the level in the signal direction (a wick-only pierce is an approach, not a touch).
// DETECTED/WATCHING: touch wins; otherwise within approach distance -> APPROACHING, else WATCHING. APPROACHING->ZONE_TOUCHED on touch.
// ZONE_TOUCHED -> WAITING_CONFIRMATION on a later bar; a later bar closing beyond the level and the prior bar extreme confirms.
// Retreat resets approach/pending sequences. Confirmed closes back through the
// reference retract to WATCHING; new touch/wait/close reconfirms the same id.
// Target touch after continuing confirmation completes. Invalidation precedes
// expiry, retraction and completion. Terminal states are immutable. Local price
// confirmation is NOT MTF/scenario validation and is NEVER added to the score.
// Compatibility wrapper; new evaluation path passes the shared snapshot.
void Update(const MqlRates &bar,const MqlRates &previous,double approach_distance,double touch_distance){
SAnalysisSnapshot evaluation;QSMC_ResetAnalysisSnapshot(evaluation);evaluation.bar=bar;evaluation.previous=previous;
evaluation.approach_distance=approach_distance;evaluation.touch_distance=touch_distance;Update(evaluation);
}
bool CanUpdate(const SAnalysisSnapshot &evaluation){
// Published evaluations are immutable; never mutate causal state from a view.
if(evaluation.published)return false;
MqlRates bar=evaluation.bar;MqlRates previous=evaluation.previous;
double approach_distance=evaluation.approach_distance,touch_distance=evaluation.touch_distance;
MqlRates pair[2];pair[0]=previous;pair[1]=bar;
if(!QSMC_ValidateRates(pair,2,2)||bar.time<last_evaluation_time)return false;
if(!MathIsValidNumber(approach_distance)||approach_distance<0||!MathIsValidNumber(touch_distance)||touch_distance<0)return false;
// Two-pass transaction: reject every unrepresentable derived reference before
// advancing ANY signal or the evaluation clock. Same-time corrected retry is safe.
for(int i=0;i<count;i++){
if(bar.time<=s[i].available_time||bar.time<=s[i].last_update_time||s[i].state>=QSMC_SIGNAL_INVALIDATED)continue;
if(!MathIsValidNumber(bar.close-s[i].level))return false;
if(s[i].zone_high<=s[i].zone_low&&(!MathIsValidNumber(s[i].level-touch_distance)||!MathIsValidNumber(s[i].level+touch_distance)))return false;
}
return true;
}
void Update(const SAnalysisSnapshot &evaluation){
if(!CanUpdate(evaluation))return;
MqlRates bar=evaluation.bar;MqlRates previous=evaluation.previous;
double approach_distance=evaluation.approach_distance,touch_distance=evaluation.touch_distance;
last_evaluation_time=bar.time;
for(int i=0;i<count;i++){
if(bar.time<=s[i].available_time||bar.time<=s[i].last_update_time)continue;
if(s[i].state>=QSMC_SIGNAL_INVALIDATED)continue;
s[i].last_update_time=bar.time;
// Active references refresh even after confirmation, before terminal checks.
s[i].distance=MathAbs(bar.close-s[i].level);
if(!MathIsValidNumber(s[i].distance))s[i].distance=DBL_MAX;
bool invalidated=(s[i].invalidation!=0&&(s[i].direction==QSMC_BIAS_BULL?bar.low<=s[i].invalidation:bar.high>=s[i].invalidation));
bool target_hit=s[i].target>0&&(s[i].direction==QSMC_BIAS_BULL?bar.high>=s[i].target:bar.low<=s[i].target);
if(invalidated){Transition(s[i],QSMC_SIGNAL_INVALIDATED,bar.time);continue;}
if(s[i].expiry_time>0&&bar.time>=s[i].expiry_time){Transition(s[i],QSMC_SIGNAL_EXPIRED,bar.time);continue;}
// Confirmation is a current local price fact, not a permanent endorsement.
// A close back through the reference retracts it without destroying identity
// or the last historical confirmation timestamp. A new touch/wait is required.
if(s[i].state==QSMC_SIGNAL_CONFIRMED){
bool lost=s[i].direction==QSMC_BIAS_BULL?bar.close<=s[i].level:bar.close>=s[i].level;
if(lost)Transition(s[i],QSMC_SIGNAL_WATCHING,bar.time);
else if(target_hit)Transition(s[i],QSMC_SIGNAL_COMPLETED,bar.time);
continue;
}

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
if(s[i].state==QSMC_SIGNAL_APPROACHING){if(touched)Transition(s[i],QSMC_SIGNAL_ZONE_TOUCHED,bar.time);else if(s[i].distance>approach_distance)Transition(s[i],QSMC_SIGNAL_WATCHING,bar.time);continue;}
// Retreat invalidates the pending confirmation sequence, not the event.
if((s[i].state==QSMC_SIGNAL_ZONE_TOUCHED||s[i].state==QSMC_SIGNAL_WAITING_CONFIRMATION)
&&(s[i].direction==QSMC_BIAS_BULL?bar.close<s[i].level:bar.close>s[i].level)
&&s[i].distance>approach_distance){Transition(s[i],QSMC_SIGNAL_WATCHING,bar.time);continue;}
if(s[i].state==QSMC_SIGNAL_ZONE_TOUCHED){Transition(s[i],QSMC_SIGNAL_WAITING_CONFIRMATION,bar.time);continue;}
if(s[i].state==QSMC_SIGNAL_WAITING_CONFIRMATION){bool confirm=s[i].direction==QSMC_BIAS_BULL?(bar.close>s[i].level&&bar.close>previous.high):(bar.close<s[i].level&&bar.close<previous.low);if(confirm)Transition(s[i],QSMC_SIGNAL_CONFIRMED,bar.time);}
}
}
};
#endif
