#ifndef QSMC_SVPNARRATIVE_MQH
#define QSMC_SVPNARRATIVE_MQH
#include "QSMC_Types.mqh"
#include "QSMC_TransactionGuard.mqh"
#include "QSMC_AnalysisSnapshot.mqh"
namespace QSMC_Narrative {
// Reference ranking is deterministic relevance, not confidence or probability.
string ReferenceLine(const SAnalysisSnapshot &o,const QSMC_Bias direction){
if(!QSMC_ValidSnapshotFacts(o))return "";
QSMC_AOIResult ref;
if(!QSMC_AOI::Reference(o.zones,ArraySize(o.zones),o.price,direction,o.asof,ref))return "";
string label=direction==QSMC_BIAS_BULL?"Bullish reference":"Bearish reference";
if(!ref.found)return label+": unavailable";
QSMC_Zone z=o.zones[ref.zone_index];
return label+" #"+IntegerToString((long)z.id)+" ["+DoubleToString(z.low,o.digits)+","+DoubleToString(z.high,o.digits)+"]"
+" distance="+DoubleToString(ref.distance,o.digits)+" invalidation="+DoubleToString(z.invalidation,o.digits)
+" visits="+IntegerToString(z.touch_count)+" age_s="+IntegerToString((long)(o.asof-z.available_time))
+" source="+IntegerToString(o.period_seconds)+"s; nearest eligible, not a probability";
}
string LiquidityReferences(const SAnalysisSnapshot &o){
if(!QSMC_ValidSnapshotFacts(o))return "";
bool upper=false,lower=false;double high=0,low=0;
for(int i=0;i<ArraySize(o.levels);i++){
QSMC_LiquidityLevel level=o.levels[i];if(level.state!=QSMC_LIQ_ACTIVE)continue;
if(level.is_high&&level.price>o.price&&(!upper||level.price<high)){high=level.price;upper=true;}
if(!level.is_high&&level.price<o.price&&(!lower||level.price>low)){low=level.price;lower=true;}}
return "Liquidity references above="+(upper?DoubleToString(high,o.digits):"unavailable")
+" below="+(lower?DoubleToString(low,o.digits):"unavailable")+"; reach/reaction not guaranteed";
}
// Final-scenario narrative is a view of the authoritative Engine decision.
// Legacy scalar overload below remains a diagnostic context description.
string Build(const SAnalysisSnapshot &o){
if(!QSMC_ValidSnapshotFacts(o)||!QSMC_TX_ALLOW("narrative_constructing"))return "";
string title=o.decision.output==QSMC_DECISION_BUY_BIAS?"Bullish Scenario":(o.decision.output==QSMC_DECISION_SELL_BIAS?"Bearish Scenario":(o.decision.output==QSMC_DECISION_WATCH?"WATCH":"NO CLEAR SETUP"));
string bull=ReferenceLine(o,QSMC_BIAS_BULL),bear=ReferenceLine(o,QSMC_BIAS_BEAR);
if(StringLen(bull)==0||StringLen(bear)==0)return "";
int supporting=0,conflicting=0,neutral=0;
int facts[4];facts[0]=(int)o.structure_bias;facts[1]=(int)o.zone_bias;facts[2]=(int)o.liquidity_bias;facts[3]=(int)o.mtf.bias;
for(int i=0;i<4;i++){if(facts[i]==0||o.decision.bias==QSMC_BIAS_NEUTRAL)neutral++;else if(facts[i]==(int)o.decision.bias)supporting++;else conflicting++;}
string evidence="Evidence groups supporting="+IntegerToString(supporting)+" contradicting="+IntegerToString(conflicting)+" neutral/unresolved="+IntegerToString(neutral)+" (descriptive groups, not independent probabilities)";
string behavior="Price behavior: unavailable";
if(o.context_ready)behavior="Closed-bar behavior return/ATR="+DoubleToString(o.features.return_atr,2)
+" acceleration/ATR="+DoubleToString(o.features.acceleration_atr,2)+" pressure_bars="+IntegerToString(o.features.pressure_bars)
+" efficiency="+DoubleToString(o.features.efficiency,2)+" wick_upper/lower="+DoubleToString(o.features.upper_wick_ratio,2)+"/"+DoubleToString(o.features.lower_wick_ratio,2);
string value=o.volume_profile.valid?"Tick-volume value references POC="+DoubleToString(o.volume_profile.poc,o.digits)+" VA=["+DoubleToString(o.volume_profile.value_area_low,o.digits)+","+DoubleToString(o.volume_profile.value_area_high,o.digits)+"]":"Tick-volume profile: unavailable";
return title+" | "+o.decision.reason+" | confirmed triggers NOT SCORED (0) | Tree diagnostic only"+(o.context_ready?"":" | context unavailable")
+"\n"+evidence+"\n"+bull+"\n"+bear+"\n"+LiquidityReferences(o)+"\n"+value+"\n"+behavior
+"\nExpected reaction is conditional: observe rejection versus acceptance; no calibrated probability. Local trigger confirmation is not MTF validation.";
}
// Concise explainable text from computed evidence; does not create or execute trades.
string Build(QSMC_Bias bias,QSMC_StructureEvent structure,bool liquidity_sweep,bool near_zone,bool expanding){if(!QSMC_ValidBias(bias)||structure<QSMC_EVENT_NONE||structure>QSMC_EVENT_MSS)return "";string s=(bias==QSMC_BIAS_BULL?"Bullish context":(bias==QSMC_BIAS_BEAR?"Bearish context":"Neutral context"));if(structure==QSMC_EVENT_BOS)s+="; structure BOS";else if(structure==QSMC_EVENT_CHOCH)s+="; structure CHoCH";else if(structure==QSMC_EVENT_MSS)s+="; structure MSS";if(liquidity_sweep)s+="; liquidity event";if(near_zone)s+="; price near active zone";s+=(expanding?"; expansion regime":"; no confirmed expansion");return s;}
}
#endif
