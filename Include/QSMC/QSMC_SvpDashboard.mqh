#ifndef QSMC_SVPDASHBOARD_MQH
#define QSMC_SVPDASHBOARD_MQH
#include "QSMC_Types.mqh"
#include "QSMC_SignalRegistry.mqh"
#include "QSMC_SvpZones.mqh"
#include "QSMC_SvpEngine.mqh"
#include "QSMC_SvpMTF.mqh"
#include "QSMC_SvpV170.mqh"
#include "QSMC_SvpAOI.mqh"
#include "QSMC_Math.mqh"
// Dashboard (spec 8): the 12 information groups rendered from data that
// already exists - no new analysis, no probabilities, no thresholds.
// Build copies facts into a snapshot (deterministic, replay-stable);
// Render formats it. Both run only on a new closed bar (never per tick).
#define QSMC_DASH_MAX_LINES 8
struct QSMC_DashboardSnapshot {
datetime asof;double price;double atr;
// 1 decision
int decision_output;int decision_score;string decision_reason;int higher_tf;
// 2 market bias (control)
int structure_bias;int zone_bias;int liquidity_bias;
// 3 setup quality: actual per-factor contributions summing to the score
int contrib_structure;int contrib_liquidity;int contrib_zone;int contrib_htf;
// 4 multi-timeframe context
QSMC_MTFSnapshot mtf;
// 5 entry readiness census
QSMC_Readiness readiness;
// 6 confirmation: signals waiting for confirmation
int waiting_count;string waiting_lines[QSMC_DASH_MAX_LINES];int waiting_more;
// 7 invalidation risk: active signals and their invalidation levels
int invalidation_count;string invalidation_lines[QSMC_DASH_MAX_LINES];int invalidation_more;
// 8 structure
int last_event;datetime last_event_time;double confirmed_high;double confirmed_low;
int high_class;int low_class;double active_high;double active_low;
// 9 liquidity & session levels
int active_levels;string level_lines[QSMC_DASH_MAX_LINES];int level_more;
double pdh;double pdl;
double asia_high,asia_low,london_high,london_low,ny_high,ny_low;
bool asia_ready,london_ready,ny_ready;
// 10 strongest AOIs
bool aoi_found;int aoi_index;double aoi_distance;double aoi_score;int active_zones;
// 11 signal triggers (newest first)
int active_signals;string signal_lines[QSMC_DASH_MAX_LINES];int signal_more;
// 12 regime & volume profile
int regime;double regime_ratio;double poc;double vah;double val;bool vp_valid;
};
namespace QSMC_Dashboard {
string BiasText(QSMC_Bias b){return b==QSMC_BIAS_BULL?"BULL":(b==QSMC_BIAS_BEAR?"BEAR":"NEUTRAL");}
string EventText(QSMC_StructureEvent e){
if(e==QSMC_EVENT_BOS)return "BOS";
if(e==QSMC_EVENT_CHOCH)return "CHoCH";
if(e==QSMC_EVENT_MSS)return "MSS";
return "none";}
string SwingKindText(QSMC_SwingKind k){
switch(k){
case QSMC_SWING_HH:return "HH";
case QSMC_SWING_HL:return "HL";
case QSMC_SWING_LH:return "LH";
case QSMC_SWING_LL:return "LL";
}
return "-";}
string RegimeText(QSMC_Regime r){
switch(r){
case QSMC_REGIME_COMPRESSION:return "COMPRESSION";
case QSMC_REGIME_BALANCED:return "BALANCED";
case QSMC_REGIME_EXPANSION:return "EXPANSION";
}
return "UNKNOWN";}
string OutputText(int o){
if(o==QSMC_DECISION_BUY_BIAS)return "BUY BIAS";
if(o==QSMC_DECISION_SELL_BIAS)return "SELL BIAS";
if(o==QSMC_DECISION_WATCH)return "WATCH";
return "NO CLEAR SETUP";}
// Copy the engine's zones into a contiguous array for QSMC_AOI::Nearest
// (data copy only - the scoring formula stays single-sourced).
void CopyZones(CQSMCEngine &engine,QSMC_Zone &out[]){
int n=engine.ZoneCount();
ArrayResize(out,n);
for(int i=0;i<n;i++)out[i]=engine.ZoneAt(i);}
bool Build(CQSMCEngine &engine,const QSMC_MTFSnapshot &mtf,const QSMC_V170Snapshot &v170,
const MqlRates &tail[],const int tail_n,const int atr_period,QSMC_DashboardSnapshot &o){
if(tail_n<2)return false;
o.asof=tail[tail_n-1].time;
o.price=tail[tail_n-1].close;
o.atr=0;
if(tail_n>atr_period+1)QSMC_Math::ATR_SMA(tail,tail_n-atr_period,atr_period,o.atr);
// 1 decision (higher-TF input = MTF aggregate; same call the indicator uses)
QSMC_DecisionState d=engine.Decide(mtf.bias);
o.decision_output=(int)d.output;o.decision_score=d.score;o.decision_reason=d.reason;
o.higher_tf=(int)mtf.bias;
// 2 market bias
o.structure_bias=(int)engine.StructureBias();
o.zone_bias=(int)engine.ZoneBias();
o.liquidity_bias=(int)engine.LiquidityBias();
// 3 setup quality: actual contributions (structure counts twice, per Assemble)
o.contrib_structure=2*(int)engine.StructureBias();
o.contrib_liquidity=(int)engine.LiquidityBias();
o.contrib_zone=(int)engine.ZoneBias();
o.contrib_htf=(int)mtf.bias;
// 4 multi-timeframe
o.mtf=mtf;
// 5 entry readiness
o.readiness=engine.Readiness();
// 6 confirmation + 7 invalidation + 11 triggers: one pass over signals
o.waiting_count=0;o.waiting_more=0;
o.invalidation_count=0;o.invalidation_more=0;
o.active_signals=0;o.signal_more=0;
int wi=0,ii=0,si=0;
for(int i=engine.SignalCount()-1;i>=0;i--){   // newest first for triggers
QSMC_Signal x=engine.SignalAt(i);
bool active=x.state<QSMC_SIGNAL_INVALIDATED;
if(active){
o.active_signals++;
if(si<QSMC_DASH_MAX_LINES){
// ExplainSignal renders the DBL_MAX (not-yet-approached) distance as a
// 309-digit number; mask it here without touching the core payload.
string line=QSMC_ExplainSignal(x);
StringReplace(line,"distance="+DoubleToString(DBL_MAX,_Digits),"distance=n/a");
o.signal_lines[si]=line;si++;}else o.signal_more++;
if(x.state==QSMC_SIGNAL_WAITING_CONFIRMATION){
o.waiting_count++;
if(wi<QSMC_DASH_MAX_LINES){o.waiting_lines[wi]="#"+IntegerToString((int)x.id)+" "+QSMC_DetectionKindText(x.kind)+" "+QSMC_RequiredConfirmationText(x);wi++;}else o.waiting_more++;}
if(x.invalidation!=0){
o.invalidation_count++;
if(ii<QSMC_DASH_MAX_LINES){o.invalidation_lines[ii]="#"+IntegerToString((int)x.id)+" "+(x.direction==QSMC_BIAS_BULL?"BULL":"BEAR")+" inv="+DoubleToString(x.invalidation,_Digits)+" dist="+(x.distance>1.0e300?"n/a":DoubleToString(x.distance,_Digits));ii++;}else o.invalidation_more++;}}}
// 8 structure
o.last_event=(int)engine.LastStructureEvent();
o.last_event_time=engine.LastStructureTime();
o.confirmed_high=engine.LastConfirmedHigh();
o.confirmed_low=engine.LastConfirmedLow();
o.high_class=(int)engine.HighClass();
o.low_class=(int)engine.LowClass();
o.active_high=engine.ActiveHigh();
o.active_low=engine.ActiveLow();
// 9 liquidity & session levels
o.active_levels=0;o.level_more=0;
o.pdh=engine.PriorDayHigh();
o.pdl=engine.PriorDayLow();
o.asia_high=v170.sessions.asia_high;o.asia_low=v170.sessions.asia_low;
o.london_high=v170.sessions.london_high;o.london_low=v170.sessions.london_low;
o.ny_high=v170.sessions.ny_high;o.ny_low=v170.sessions.ny_low;
o.asia_ready=v170.sessions.asia_ready;
o.london_ready=v170.sessions.london_ready;
o.ny_ready=v170.sessions.ny_ready;
int shown_levels=0;
for(int i=0;i<engine.LevelCount();i++){
QSMC_LiquidityLevel lv=engine.LevelAt(i);
if(lv.state!=QSMC_LIQ_ACTIVE)continue;
o.active_levels++;
if(shown_levels<QSMC_DASH_MAX_LINES){
o.level_lines[shown_levels]=DoubleToString(lv.price,_Digits)+" "+(lv.is_high?"HIGH":"LOW")
+" touches="+IntegerToString(lv.touches);
shown_levels++;}else o.level_more++;}
// 10 strongest AOIs: nearest by the existing AOI score (scale = ATR)
QSMC_Zone zones[];
CopyZones(engine,zones);
QSMC_AOIResult aoi;
QSMC_AOI::Nearest(zones,engine.ZoneCount(),o.price,o.atr>0?o.atr:1.0,aoi);
o.aoi_found=aoi.found;o.aoi_index=aoi.zone_index;o.aoi_distance=aoi.distance;o.aoi_score=aoi.score;
o.active_zones=0;
for(int i=0;i<engine.ZoneCount();i++)if(engine.ZoneAt(i).state<QSMC_ZONE_MITIGATED)o.active_zones++;
// 12 regime & volume profile (from the V170 snapshot - single source)
o.regime=(int)v170.regime;
o.regime_ratio=v170.regime_ratio;
o.poc=v170.volume_profile.poc;
o.vah=v170.volume_profile.value_area_high;
o.val=v170.volume_profile.value_area_low;
o.vp_valid=v170.volume_profile.valid;
return true;}
string Render(const QSMC_DashboardSnapshot &o){
string s="QSMC DASHBOARD asof="+(string)o.asof+" price="+DoubleToString(o.price,_Digits)+"\n";
s=s+"1. DECISION: "+OutputText(o.decision_output)+" score="+IntegerToString(o.decision_score)+" htf="+BiasText((QSMC_Bias)o.higher_tf)+" | "+o.decision_reason+"\n";
s=s+"2. MARKET BIAS: structure="+BiasText((QSMC_Bias)o.structure_bias)+" liquidity="+BiasText((QSMC_Bias)o.liquidity_bias)+" zones="+BiasText((QSMC_Bias)o.zone_bias)+" higher_tf="+BiasText((QSMC_Bias)o.higher_tf)+"\n";
s=s+"3. SETUP QUALITY: score="+IntegerToString(o.decision_score)+" = structure"+IntegerToString(o.contrib_structure)+" + liquidity"+IntegerToString(o.contrib_liquidity)+" + zones"+IntegerToString(o.contrib_zone)+" + htf"+IntegerToString(o.contrib_htf)+"\n";
s=s+"4. MTF CONTEXT: D1="+BiasText(o.mtf.d1.bias)+(o.mtf.d1.ready?"":"(n/a)")+" H4="+BiasText(o.mtf.h4.bias)+(o.mtf.h4.ready?"":"(n/a)")+" H1="+BiasText(o.mtf.h1.bias)+(o.mtf.h1.ready?"":"(n/a)")+" M15="+BiasText(o.mtf.m15.bias)+(o.mtf.m15.ready?"":"(n/a)")+" M5="+BiasText(o.mtf.m5.bias)+(o.mtf.m5.ready?"":"(n/a)")+" -> "+BiasText(o.mtf.bias)+" conflict="+(o.mtf.conflict?"yes":"no")+"\n";
s=s+"5. ENTRY READINESS: detected="+IntegerToString(o.readiness.detected)
+" watching="+IntegerToString(o.readiness.watching)
+" approaching="+IntegerToString(o.readiness.approaching)
+" touched="+IntegerToString(o.readiness.zone_touched)
+" waiting="+IntegerToString(o.readiness.awaiting_confirmation)
+" confirmed="+IntegerToString(o.readiness.confirmed_active)
+" active="+IntegerToString(o.readiness.active_total)+"\n";
s=s+"6. CONFIRMATION: waiting="+IntegerToString(o.waiting_count)+"\n";
for(int i=0;i<QSMC_DASH_MAX_LINES&&i<o.waiting_count;i++)s=s+"   "+o.waiting_lines[i]+"\n";
if(o.waiting_more>0)s=s+"   +"+IntegerToString(o.waiting_more)+" more\n";
s=s+"7. INVALIDATION RISK: active="+IntegerToString(o.invalidation_count)+"\n";
for(int i=0;i<QSMC_DASH_MAX_LINES&&i<o.invalidation_count;i++)s=s+"   "+o.invalidation_lines[i]+"\n";
if(o.invalidation_more>0)s=s+"   +"+IntegerToString(o.invalidation_more)+" more\n";
s=s+"8. STRUCTURE: last="+EventText((QSMC_StructureEvent)o.last_event);
if(o.last_event_time>0)s=s+" @"+(string)o.last_event_time;
s=s+" swingHigh="+(o.confirmed_high>0?DoubleToString(o.confirmed_high,_Digits):"n/a")+"("+SwingKindText((QSMC_SwingKind)o.high_class)+")"
+" swingLow="+(o.confirmed_low>0?DoubleToString(o.confirmed_low,_Digits):"n/a")+"("+SwingKindText((QSMC_SwingKind)o.low_class)+")"
+" active=["+(o.active_high>0?DoubleToString(o.active_high,_Digits):"-")+","+(o.active_low>0?DoubleToString(o.active_low,_Digits):"-")+"]\n";
s=s+"9. LIQUIDITY & SESSION: active="+IntegerToString(o.active_levels);
for(int i=0;i<QSMC_DASH_MAX_LINES&&i<o.active_levels;i++)s=s+" | "+o.level_lines[i];
if(o.level_more>0)s=s+" | +"+IntegerToString(o.level_more)+" more";
s=s+" | PDH="+((o.pdh>0&&o.pdh<1.0e300)?DoubleToString(o.pdh,_Digits):"n/a")
+" PDL="+((o.pdl>0&&o.pdl<1.0e300)?DoubleToString(o.pdl,_Digits):"n/a");
s=s+" | ASIA="+(o.asia_ready?DoubleToString(o.asia_low,_Digits)+"-"+DoubleToString(o.asia_high,_Digits):"n/a");
s=s+" LONDON="+(o.london_ready?DoubleToString(o.london_low,_Digits)+"-"+DoubleToString(o.london_high,_Digits):"n/a");
s=s+" NY="+(o.ny_ready?DoubleToString(o.ny_low,_Digits)+"-"+DoubleToString(o.ny_high,_Digits):"n/a")+"\n";
s=s+"10. STRONGEST AOIs: active_zones="+IntegerToString(o.active_zones);
if(o.aoi_found)s=s+" nearest=#"+IntegerToString(o.aoi_index)+" distance="+DoubleToString(o.aoi_distance,_Digits)+" score="+DoubleToString(o.aoi_score,4);
else s=s+" nearest=none";
s=s+"\n";
s=s+"11. SIGNAL TRIGGERS: active="+IntegerToString(o.active_signals)+"\n";
for(int i=0;i<QSMC_DASH_MAX_LINES&&i<o.active_signals;i++)s=s+"   "+o.signal_lines[i]+"\n";
if(o.signal_more>0)s=s+"   +"+IntegerToString(o.signal_more)+" more\n";
s=s+"12. REGIME & VOLUME: regime="+RegimeText((QSMC_Regime)o.regime)
+" ratio="+DoubleToString(o.regime_ratio,2)
+" | POC="+DoubleToString(o.poc,_Digits)
+" VAH="+DoubleToString(o.vah,_Digits)
+" VAL="+DoubleToString(o.val,_Digits)
+(o.vp_valid?"":" (vp n/a)")+"\n";
return s;}
}
#endif
