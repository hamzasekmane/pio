#ifndef QSMC_SVPDASHBOARD_MQH
#define QSMC_SVPDASHBOARD_MQH
#include "QSMC_Types.mqh"
#include "QSMC_Analysis.mqh"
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
bool published;QSMC_ContextOutcome mtf_outcome,v170_outcome;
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
if(o==QSMC_DECISION_BUY_BIAS)return "Bullish Scenario";
if(o==QSMC_DECISION_SELL_BIAS)return "Bearish Scenario";
if(o==QSMC_DECISION_WATCH)return "WATCH";
return "NO CLEAR SETUP";}
// Copy the engine's zones into a contiguous array for QSMC_AOI::Nearest
// (data copy only - the scoring formula stays single-sourced).
bool CopyZones(CQSMCEngine &engine,QSMC_Zone &out[]){
int n=engine.ZoneCount();QSMC_Zone next[];
if(n<0||n>QSMC_MAX_ZONES||ArrayResize(next,n)!=n)return false;
for(int i=0;i<n;i++)next[i]=engine.ZoneAt(i);
return ArraySwap(out,next);
}
// Pure view adapter: no engine getters, context acquisition or re-decision.
bool Build(const SAnalysisSnapshot &snapshot,QSMC_DashboardSnapshot &result){
QSMC_DashboardSnapshot o;ZeroMemory(o);
if(!snapshot.valid||!snapshot.published||!QSMC_ValidSnapshotFacts(snapshot))return false;
if(ArraySize(snapshot.signals)!=ArraySize(snapshot.signal_distances))return false;
for(int i=0;i<ArraySize(snapshot.signals);i++)if(snapshot.signals[i].id!=snapshot.signal_distances[i].signal_id)return false;
o.asof=snapshot.asof;o.price=snapshot.price;o.atr=snapshot.atr;
o.published=true;o.mtf_outcome=snapshot.mtf_outcome;o.v170_outcome=snapshot.v170_outcome;
o.decision_output=(int)snapshot.decision.output;o.decision_score=snapshot.decision.score;o.decision_reason=snapshot.decision.reason;
o.higher_tf=(int)snapshot.mtf.bias;
// 2 market bias
o.structure_bias=(int)snapshot.structure_bias;
o.zone_bias=(int)snapshot.zone_bias;
o.liquidity_bias=(int)snapshot.liquidity_bias;
// 3 setup quality: actual contributions (structure counts twice, per Assemble)
o.contrib_structure=snapshot.contrib_structure;
o.contrib_liquidity=snapshot.contrib_liquidity;
o.contrib_zone=snapshot.contrib_zone;
o.contrib_htf=snapshot.contrib_htf;
// 4 multi-timeframe
o.mtf=snapshot.mtf;
// 5 entry readiness
o.readiness=snapshot.readiness;
// 6 confirmation + 7 invalidation + 11 triggers: one pass over signals
o.waiting_count=0;o.waiting_more=0;
o.invalidation_count=0;o.invalidation_more=0;
o.active_signals=0;o.signal_more=0;
int wi=0,ii=0,si=0;
for(int i=ArraySize(snapshot.signals)-1;i>=0;i--){   // newest first for triggers
QSMC_Signal x=snapshot.signals[i];
bool active=x.state<QSMC_SIGNAL_INVALIDATED;
if(active){
o.active_signals++;
if(si<QSMC_DASH_MAX_LINES){
string line=QSMC_ExplainSignal(x,snapshot.signal_distances[i],snapshot.digits);
o.signal_lines[si]=line;si++;}else o.signal_more++;
if(x.state==QSMC_SIGNAL_WAITING_CONFIRMATION){
o.waiting_count++;
if(wi<QSMC_DASH_MAX_LINES){o.waiting_lines[wi]="#"+IntegerToString((long)x.id)+" "+QSMC_DetectionKindText(x.kind)+" "+QSMC_RequiredConfirmationText(x);wi++;}else o.waiting_more++;}
if(x.invalidation!=0){
o.invalidation_count++;
if(ii<QSMC_DASH_MAX_LINES){o.invalidation_lines[ii]="#"+IntegerToString((long)x.id)+" "+(x.direction==QSMC_BIAS_BULL?"BULL":"BEAR")+" inv="+DoubleToString(x.invalidation,_Digits)+" invalidation_distance="+(snapshot.signal_distances[i].invalidation_ready?DoubleToString(snapshot.signal_distances[i].invalidation,snapshot.digits):"n/a");ii++;}else o.invalidation_more++;}}}
// 8 structure
o.last_event=(int)snapshot.last_event;
o.last_event_time=snapshot.last_event_time;
o.confirmed_high=snapshot.confirmed_high;
o.confirmed_low=snapshot.confirmed_low;
o.high_class=(int)snapshot.high_class;
o.low_class=(int)snapshot.low_class;
o.active_high=snapshot.active_high;
o.active_low=snapshot.active_low;
// 9 liquidity & session levels
o.active_levels=0;o.level_more=0;
o.pdh=snapshot.pdh;
o.pdl=snapshot.pdl;
o.asia_high=snapshot.sessions.asia_high;o.asia_low=snapshot.sessions.asia_low;
o.london_high=snapshot.sessions.london_high;o.london_low=snapshot.sessions.london_low;
o.ny_high=snapshot.sessions.ny_high;o.ny_low=snapshot.sessions.ny_low;
o.asia_ready=snapshot.sessions.asia_ready;
o.london_ready=snapshot.sessions.london_ready;
o.ny_ready=snapshot.sessions.ny_ready;
int shown_levels=0;
for(int i=0;i<ArraySize(snapshot.levels);i++){
QSMC_LiquidityLevel lv=snapshot.levels[i];
if(lv.state!=QSMC_LIQ_ACTIVE)continue;
o.active_levels++;
if(shown_levels<QSMC_DASH_MAX_LINES){
o.level_lines[shown_levels]=DoubleToString(lv.price,_Digits)+" "+(lv.is_high?"HIGH":"LOW")
+" touches="+IntegerToString(lv.touches);
shown_levels++;}else o.level_more++;}
// 10 strongest AOIs: nearest by the existing AOI score (scale = ATR)
QSMC_AOIResult aoi=snapshot.aoi;
o.aoi_found=aoi.found;o.aoi_index=aoi.zone_index;o.aoi_distance=aoi.distance;o.aoi_score=aoi.score;
o.active_zones=0;
for(int i=0;i<ArraySize(snapshot.zones);i++)if(snapshot.zones[i].state<QSMC_ZONE_MITIGATED)o.active_zones++;
// 12 regime & volume profile (from the V170 snapshot - single source)
o.regime=(int)snapshot.regime;
o.regime_ratio=snapshot.regime_ratio;
o.poc=snapshot.volume_profile.poc;
o.vah=snapshot.volume_profile.value_area_high;
o.val=snapshot.volume_profile.value_area_low;
o.vp_valid=snapshot.volume_profile.valid;
if(!QSMC_TX_ALLOW("dashboard_validated"))return false;
result=o;return true;}
// Outcome-aware direct adapter: all construction flows through Analysis.
bool Build(CQSMCEngine &engine,const QSMC_MTFSnapshot &mtf,const QSMC_V170Snapshot &v170,
const MqlRates &tail[],const int tail_n,const int atr_period,QSMC_DashboardSnapshot &o,
const QSMC_ContextOutcome mtf_outcome,const QSMC_ContextOutcome v170_outcome){
SAnalysisSnapshot snapshot;QSMC_ResetAnalysisSnapshot(snapshot);QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
if(!QSMC_Analysis::Build(engine,mtf,v170,tail,tail_n,atr_period,p,_Symbol,_Digits,_Point,snapshot,mtf_outcome,v170_outcome))return false;
return Build(snapshot,o);
}
// Payload-only compatibility calls have no publication eligibility evidence.
bool Build(CQSMCEngine &engine,const QSMC_MTFSnapshot &mtf,const QSMC_V170Snapshot &v170,
const MqlRates &tail[],const int tail_n,const int atr_period,QSMC_DashboardSnapshot &o){return false;}
bool ValidView(const QSMC_DashboardSnapshot &o){
// Duplicate display facts may not reintroduce a retained HTF vote after
// the canonical MTF payload has abstained (or disagree with a ready vote).
if(o.higher_tf!=(int)o.mtf.bias||o.contrib_htf!=(int)o.mtf.bias)return false;
if(!o.published||!QSMC_PublicationEligible(o.mtf_outcome)||!QSMC_PublicationEligible(o.v170_outcome)||!QSMC_MTF::PublicationValid(o.mtf,o.mtf_outcome,o.asof))return false;
if(o.v170_outcome==QSMC_CONTEXT_UNAVAILABLE&&(o.asia_ready||o.london_ready||o.ny_ready||o.asia_high!=0||o.asia_low!=0||o.london_high!=0||o.london_low!=0||o.ny_high!=0||o.ny_low!=0||o.vp_valid||o.poc!=0||o.vah!=0||o.val!=0||o.regime!=QSMC_REGIME_UNKNOWN||o.regime_ratio!=0))return false;
if((o.asia_ready&&o.asia_low>o.asia_high)||(o.london_ready&&o.london_low>o.london_high)||(o.ny_ready&&o.ny_low>o.ny_high)||o.regime<QSMC_REGIME_UNKNOWN||o.regime>QSMC_REGIME_EXPANSION||o.regime_ratio<0)return false;
if(o.vp_valid&&(o.val>=o.vah||o.poc<o.val||o.poc>o.vah||!MathIsValidNumber(o.vah-o.val)))return false;
if(!o.vp_valid&&(o.poc!=0||o.vah!=0||o.val!=0))return false;
if(o.asof<=0||o.decision_output<0||o.decision_output>3||o.decision_score< -5||o.decision_score>5)return false;
if(!MathIsValidNumber(o.price))return false;
if(!MathIsValidNumber(o.atr))return false;
if(!MathIsValidNumber(o.confirmed_high))return false;
if(!MathIsValidNumber(o.confirmed_low))return false;
if(!MathIsValidNumber(o.active_high))return false;
if(!MathIsValidNumber(o.active_low))return false;
if(!MathIsValidNumber(o.pdh))return false;
if(!MathIsValidNumber(o.pdl))return false;
if(!MathIsValidNumber(o.asia_high))return false;
if(!MathIsValidNumber(o.asia_low))return false;
if(!MathIsValidNumber(o.london_high))return false;
if(!MathIsValidNumber(o.london_low))return false;
if(!MathIsValidNumber(o.ny_high))return false;
if(!MathIsValidNumber(o.ny_low))return false;
if(!MathIsValidNumber(o.aoi_distance))return false;
if(!MathIsValidNumber(o.aoi_score))return false;
if(!MathIsValidNumber(o.regime_ratio))return false;
if(!MathIsValidNumber(o.poc))return false;
if(!MathIsValidNumber(o.vah))return false;
if(!MathIsValidNumber(o.val))return false;
return true;
}
string Render(const QSMC_DashboardSnapshot &o){
if(!ValidView(o))return "QSMC: analysis unavailable";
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
s=s+"11. SIGNAL TRIGGERS (NOT SCORED): active="+IntegerToString(o.active_signals)+"\n";
for(int i=0;i<QSMC_DASH_MAX_LINES&&i<o.active_signals;i++)s=s+"   "+o.signal_lines[i]+"\n";
if(o.signal_more>0)s=s+"   +"+IntegerToString(o.signal_more)+" more\n";
s=s+"12. REGIME & VOLUME: regime="+RegimeText((QSMC_Regime)o.regime)
+" ratio="+DoubleToString(o.regime_ratio,2)
+" | POC="+DoubleToString(o.poc,_Digits)
+" VAH="+DoubleToString(o.vah,_Digits)
+" VAL="+DoubleToString(o.val,_Digits)
+(o.vp_valid?"":" (vp n/a)")+"\n";
return s;}
// Bound the live Comment to MT5's 2045-character display budget. The complete
// diagnostic Render(view) remains available for logs; never bury availability
// or authoritative scenario below unbounded per-signal explanations.
string Clip(const string text,const int limit){if(limit<4)return "";return StringLen(text)<=limit?text:StringSubstr(text,0,limit-3)+"...";}
string Frame(const string label,const QSMC_MTFLevel &level){return label+"="+(level.ready?BiasText(level.bias):"unavailable");}
// Presentation of the same immutable publication used by chart/narrative.
bool TryRender(const SAnalysisSnapshot &snapshot,string &result){
QSMC_DashboardSnapshot view;if(!Build(snapshot,view)||!ValidView(view))return false;
string next="QSMC "+Clip(snapshot.symbol,32)+" | "+OutputText(view.decision_output)+" | score="+IntegerToString(view.decision_score)+"\n"
+Clip(view.decision_reason,140)+"\n"
+"CLOSED asof="+(string)snapshot.asof+" available_at="+(string)snapshot.available_at+" price="+DoubleToString(snapshot.price,snapshot.digits)+"\n"
+"Context pending="+(snapshot.context_pending?"yes":"no")+" | "+Clip(snapshot.unavailable_reason,140)+"\n"
+Frame("D1",snapshot.mtf.d1)+" "+Frame("H4",snapshot.mtf.h4)+" "+Frame("H1",snapshot.mtf.h1)+" "+Frame("M15",snapshot.mtf.m15)+" "+Frame("M5",snapshot.mtf.m5)+" conflict="+(snapshot.mtf.conflict?"yes":"no")+"\n"
+"Regime="+(snapshot.context_ready?RegimeText(snapshot.regime):"unavailable")+" range ratio="+DoubleToString(snapshot.regime_ratio,2)+"\n"
+Clip(QSMC_Narrative::ReferenceLine(snapshot,QSMC_BIAS_BULL),275)+"\n"
+Clip(QSMC_Narrative::ReferenceLine(snapshot,QSMC_BIAS_BEAR),275)+"\n"
+Clip(QSMC_Narrative::LiquidityReferences(snapshot),170)+"\n"
+"Evidence S/Z/L/HTF="+BiasText(snapshot.structure_bias)+"/"+BiasText(snapshot.zone_bias)+"/"+BiasText(snapshot.liquidity_bias)+"/"+BiasText(snapshot.mtf.bias)+"; Tree diagnostic only\n"
+"Lifecycle observed="+IntegerToString(view.readiness.detected)+" watching="+IntegerToString(view.readiness.watching)+" approaching="+IntegerToString(view.readiness.approaching)+" touched="+IntegerToString(view.readiness.zone_touched)+" waiting="+IntegerToString(view.readiness.awaiting_confirmation)+" local-confirmed="+IntegerToString(view.readiness.confirmed_active)+"; NOT SCORED\n";
if(view.active_signals>0)next+=Clip(view.signal_lines[0],160)+"\n";
next+=snapshot.volume_profile.valid?"Tick-volume POC="+DoubleToString(snapshot.volume_profile.poc,snapshot.digits)+" VA=["+DoubleToString(snapshot.volume_profile.value_area_low,snapshot.digits)+","+DoubleToString(snapshot.volume_profile.value_area_high,snapshot.digits)+"]\n":"Tick-volume profile unavailable\n";
if(snapshot.context_ready)next+="Return/ATR="+DoubleToString(snapshot.features.return_atr,2)+" acceleration/ATR="+DoubleToString(snapshot.features.acceleration_atr,2)+" pressure="+IntegerToString(snapshot.features.pressure_bars)+" efficiency="+DoubleToString(snapshot.features.efficiency,2)+"\n";
next=Clip(next,2000);
if(StringLen(next)==0||!QSMC_TX_ALLOW("dashboard_rendered"))return false;
result=next;return true;
}
string Render(const SAnalysisSnapshot &snapshot){string text="";if(!TryRender(snapshot,text))return "QSMC: analysis unavailable";return text;}

}
#endif
