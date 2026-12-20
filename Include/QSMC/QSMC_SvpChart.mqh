#ifndef QSMC_SVPCHART_MQH
#define QSMC_SVPCHART_MQH
#include "QSMC_Types.mqh"
namespace QSMC_Chart {
bool IsLiveZone(const QSMC_Zone &zone){return zone.state==QSMC_ZONE_ACTIVE||zone.state==QSMC_ZONE_TOUCHED;}
// Live zones extend into the chart's right margin. Historical zones stop at
// their last lifecycle transition; they must never look like live setups.
datetime ZoneEnd(const QSMC_Zone &zone,const datetime asof,const int period_seconds,const int extend_bars){
datetime end=zone.validation_time;
int seconds=(int)MathMax(1,period_seconds);
if(IsLiveZone(zone))end=(datetime)(asof+(long)seconds*(long)MathMax(0,extend_bars));
// A newly created zone still needs a nonzero-width rectangle.
if(end<=zone.available_time)end=(datetime)(zone.available_time+seconds);
return end;}
}
class CQSMCChart {
private:
string prefix;
public:
CQSMCChart(){prefix="QSMC170_";}
void SetPrefix(string p){prefix=p;}
bool DrawZone(ulong id,datetime t1,double p1,datetime t2,double p2,color c,bool historical=false,string tooltip=""){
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
bool DrawLevel(const string tag,datetime t1,double p1,datetime t2,double p2,color c){string name=prefix+"L_"+tag;if(ObjectFind(0,name)<0){if(!ObjectCreate(0,name,OBJ_TREND,0,t1,p1,t2,p2))return false;}else{ObjectMove(0,name,0,t1,p1);ObjectMove(0,name,1,t2,p2);}ObjectSetInteger(0,name,OBJPROP_COLOR,c);ObjectSetInteger(0,name,OBJPROP_RAY_RIGHT,false);ObjectSetInteger(0,name,OBJPROP_BACK,true);return true;}
void Clear(){if(StringLen(prefix)>0)ObjectsDeleteAll(0,prefix);}
};
#endif
