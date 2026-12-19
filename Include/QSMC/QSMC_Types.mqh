#ifndef QSMC_TYPES_MQH
#define QSMC_TYPES_MQH
#define QSMC_VERSION "1.70-phase3"
#define QSMC_MAX_ZONES 256
#define QSMC_MAX_SIGNALS 128
#define QSMC_MAX_LIQUIDITY 256
enum QSMC_Bias { QSMC_BIAS_BEAR=-1,QSMC_BIAS_NEUTRAL=0,QSMC_BIAS_BULL=1 };
enum QSMC_StructureEvent { QSMC_EVENT_NONE=0,QSMC_EVENT_BOS=1,QSMC_EVENT_CHOCH=2,QSMC_EVENT_MSS=3 };
enum QSMC_SwingKind { QSMC_SWING_NONE=0,QSMC_SWING_HH,QSMC_SWING_HL,QSMC_SWING_LH,QSMC_SWING_LL };
enum QSMC_ZoneKind { QSMC_ZONE_OB=1,QSMC_ZONE_FVG=2 };
// EXPIRED is terminal and must stay >= QSMC_ZONE_MITIGATED: every guard in
// the codebase is relative (state>=MITIGATED skips, state<MITIGATED keeps).
enum QSMC_ZoneState { QSMC_ZONE_ACTIVE=0,QSMC_ZONE_TOUCHED=1,QSMC_ZONE_MITIGATED=2,QSMC_ZONE_INVALID=3,QSMC_ZONE_EXPIRED=4 };
enum QSMC_SignalState { QSMC_SIGNAL_DETECTED=0,QSMC_SIGNAL_WATCHING=1,QSMC_SIGNAL_APPROACHING=2,QSMC_SIGNAL_ZONE_TOUCHED=3,QSMC_SIGNAL_WAITING_CONFIRMATION=4,QSMC_SIGNAL_CONFIRMED=5,QSMC_SIGNAL_INVALIDATED=6,QSMC_SIGNAL_EXPIRED=7,QSMC_SIGNAL_COMPLETED=8 };
// Why a signal was detected (spec 7: every signal must explain its detection
// reason). Stored on the signal so explanations are replay-stable.
enum QSMC_DetectionKind { QSMC_DETECT_NONE=0,QSMC_DETECT_BOS=1,QSMC_DETECT_CHOCH=2,QSMC_DETECT_MSS=3,QSMC_DETECT_EQUAL_LEVEL=4,QSMC_DETECT_SWEEP_REJECTION=5,QSMC_DETECT_SWEEP_ACCEPTANCE=6,QSMC_DETECT_PDH=7,QSMC_DETECT_PDL=8,QSMC_DETECT_FVG=9,QSMC_DETECT_OB=10 };
enum QSMC_SweepResult { QSMC_SWEEP_NONE=0,QSMC_SWEEP_REJECTION=1,QSMC_SWEEP_ACCEPTANCE=2 };
enum QSMC_LiquidityState { QSMC_LIQ_ACTIVE=0,QSMC_LIQ_SWEPT=1,QSMC_LIQ_ACCEPTED=2,QSMC_LIQ_INVALIDATED=3 };
struct QSMC_Swing {datetime event_time;datetime available_time;double price;bool is_high;QSMC_SwingKind kind;};
struct QSMC_Structure {QSMC_Bias bias;QSMC_StructureEvent event;datetime event_time;datetime available_time;double level;};
struct QSMC_LiquidityLevel {ulong id;double price;datetime event_time;datetime available_time;datetime transition_time;int touches;bool is_high;QSMC_LiquidityState state;};
struct QSMC_Zone {ulong id;QSMC_ZoneKind kind;QSMC_ZoneState state;QSMC_Bias direction;datetime event_time;datetime available_time;datetime validation_time;double low;double high;double invalidation;double temporal_strength;int touch_count;datetime first_touch_time;datetime mitigated_time;datetime invalidated_time;datetime expired_time;datetime expiry_time;};
struct QSMC_Signal {ulong id;QSMC_SignalState state;QSMC_Bias direction;datetime event_time;datetime available_time;datetime touch_time;datetime confirmation_time;datetime termination_time;datetime last_update_time;double level;double distance;double invalidation;double target;datetime expiry_time;QSMC_DetectionKind kind;datetime watching_time;datetime approaching_time;datetime waiting_time;
// M-5: zone bounds when the signal was born from an AOI (FVG/OB). Both zero
// = level-only signal (structure/liquidity/PDH/PDL/equal-level), which keeps
// the level+-touch_distance band. Touch for zone signals uses the bounds.
double zone_low,zone_high;};
struct QSMC_BarStamp {datetime time;double open;double high;double low;double close;long tick_volume;long volume;int spread;};
#endif
