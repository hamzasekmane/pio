#ifndef QSMC_SVPCHART_MQH
#define QSMC_SVPCHART_MQH
#include "QSMC_Types.mqh"
#include "QSMC_AnalysisSnapshot.mqh"
#include "QSMC_SvpZones.mqh"
namespace QSMC_Chart {
bool IsLiveZone(const QSMC_Zone &zone){return zone.state==QSMC_ZONE_ACTIVE||zone.state==QSMC_ZONE_TOUCHED;}
// Live zones extend into the chart's right margin. Historical zones stop at
// their last lifecycle transition; they must never look like live setups.
datetime ZoneEnd(const QSMC_Zone &zone,const datetime asof,const int period_seconds,const int extend_bars){
if(!QSMC_ValidZoneFacts(zone)||asof<zone.available_time||period_seconds<=0||extend_bars<0)return 0;
datetime end=zone.validation_time;int seconds=period_seconds;
if(IsLiveZone(zone)){
long delta=(long)seconds*(long)extend_bars;
if(asof>9223372036854775807-delta)return 0;
// The guarded sum is representable; make the MQL5 type conversion explicit.
end=(datetime)(asof+delta);
}
if(end<=zone.available_time){if(zone.available_time>9223372036854775807-seconds)return 0;end=zone.available_time+seconds;}
return end;}
}
class CQSMCChart {
private:
string prefix;
public:
CQSMCChart(){prefix="QSMC170_";}
void SetPrefix(string p){if(StringLen(p)>0)prefix=p;}
bool DrawZone(ulong id,datetime t1,double p1,datetime t2,double p2,color c,bool historical=false,string tooltip=""){
if(id==0||t1<=0||t2<=t1||!MathIsValidNumber(p1)||!MathIsValidNumber(p2)||p1>=p2)return false;
string name=prefix+"Z_"+(string)id;
if(ObjectFind(0,name)<0){if(!ObjectCreate(0,name,OBJ_RECTANGLE,0,t1,p1,t2,p2))return false;}
else{ObjectMove(0,name,0,t1,p1);ObjectMove(0,name,1,t2,p2);}
ObjectSetInteger(0,name,OBJPROP_COLOR,c);
ObjectSetInteger(0,name,OBJPROP_BACK,true);
ObjectSetInteger(0,name,OBJPROP_FILL,!historical);
ObjectSetInteger(0,name,OBJPROP_STYLE,historical?STYLE_DASH:STYLE_SOLID);
ObjectSetInteger(0,name,OBJPROP_WIDTH,1);
ObjectSetInteger(0,name,OBJPROP_SELECTABLE,false);
ObjectSetString(0,name,OBJPROP_TOOLTIP,tooltip);
return true;}
// Liquidity level / PDH-PDL marker (two-point trend line, no ray).
bool DrawLevel(const string tag,datetime t1,double p1,datetime t2,double p2,color c){if(StringLen(tag)<1||t1<=0||t2<t1||!MathIsValidNumber(p1)||!MathIsValidNumber(p2))return false;string name=prefix+"L_"+tag;if(ObjectFind(0,name)<0){if(!ObjectCreate(0,name,OBJ_TREND,0,t1,p1,t2,p2))return false;}else{ObjectMove(0,name,0,t1,p1);ObjectMove(0,name,1,t2,p2);}ObjectSetInteger(0,name,OBJPROP_COLOR,c);ObjectSetInteger(0,name,OBJPROP_RAY_RIGHT,false);ObjectSetInteger(0,name,OBJPROP_BACK,true);return true;}
// Snapshot-only view. Incremental object reconciliation is a separate
// rendering upgrade; this first migration preserves the previous drawings.
bool Render(const SAnalysisSnapshot &snapshot,const bool show_historical,const int max_historical,const int extend_bars){
if(!snapshot.published||!QSMC_ValidSnapshotFacts(snapshot)||max_historical<0||extend_bars<0)return false;
// Complete numeric/time preflight before removing or creating any object.
for(int i=0;i<ArraySize(snapshot.zones);i++)if(QSMC_Chart::ZoneEnd(snapshot.zones[i],snapshot.asof,snapshot.period_seconds,extend_bars)==0)return false;
Clear();
int historical_drawn=0;
if(show_historical&&max_historical>0){
for(int zi=ArraySize(snapshot.zones)-1;zi>=0&&historical_drawn<max_historical;zi--){
QSMC_Zone zz=snapshot.zones[zi];
if(QSMC_Chart::IsLiveZone(zz))continue;
if(DrawZone(zz.id,zz.available_time,zz.low,QSMC_Chart::ZoneEnd(zz,snapshot.asof,snapshot.period_seconds,0),zz.high,clrDimGray,true,"HISTORICAL - NOT ACTIVE | "+QSMC_ExplainZone(zz)))historical_drawn++;
else Print("QSMC: historical AOI draw failed #",zz.id," error=",GetLastError());
}}
for(int zi=0;zi<ArraySize(snapshot.zones);zi++){
QSMC_Zone zz=snapshot.zones[zi];
if(!QSMC_Chart::IsLiveZone(zz))continue;
if(!DrawZone(zz.id,zz.available_time,zz.low,QSMC_Chart::ZoneEnd(zz,snapshot.asof,snapshot.period_seconds,extend_bars),zz.high,zz.direction==QSMC_BIAS_BULL?clrDodgerBlue:clrOrangeRed,false,"LIVE AOI | "+QSMC_ExplainZone(zz)))
Print("QSMC: live AOI draw failed #",zz.id," error=",GetLastError());
}
for(int li=0;li<ArraySize(snapshot.levels);li++){QSMC_LiquidityLevel ll=snapshot.levels[li];
if(ll.state!=QSMC_LIQ_ACTIVE)continue;
DrawLevel("L"+IntegerToString((long)ll.id),ll.event_time,ll.price,snapshot.asof,ll.price,clrGray);}
if(snapshot.pdh>0){
DrawLevel("PDH",snapshot.history_start,snapshot.pdh,snapshot.asof,snapshot.pdh,clrGold);
DrawLevel("PDL",snapshot.history_start,snapshot.pdl,snapshot.asof,snapshot.pdl,clrGold);}
ChartRedraw(0);
return true;}
void Clear(){if(StringLen(prefix)>0)ObjectsDeleteAll(0,prefix);}
};
#endif
