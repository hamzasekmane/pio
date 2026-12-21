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
bool Check(const bool ok,const string operation,const string name){
if(!ok)Print("QSMC chart: ",operation," ",name," error=",GetLastError());return ok;}
bool Integer(const string name,const ENUM_OBJECT_PROPERTY_INTEGER property,const long value){return Check(ObjectSetInteger(0,name,property,value),"ObjectSetInteger "+IntegerToString((int)property),name);}
public:
CQSMCChart(){prefix="QSMC170_";}
void SetPrefix(string p){if(StringLen(p)>0)prefix=p;}
bool DrawZone(ulong id,datetime t1,double p1,datetime t2,double p2,color c,bool historical=false,string tooltip=""){
if(id==0||t1<=0||t2<=t1||!MathIsValidNumber(p1)||!MathIsValidNumber(p2)||p1>=p2)return false;
string name=prefix+"Z_"+(string)id;
bool ok=true;
if(ObjectFind(0,name)<0){if(!Check(ObjectCreate(0,name,OBJ_RECTANGLE,0,t1,p1,t2,p2),"ObjectCreate",name))return false;}
else{ok=Check(ObjectMove(0,name,0,t1,p1),"ObjectMove 0",name)&&ok;ok=Check(ObjectMove(0,name,1,t2,p2),"ObjectMove 1",name)&&ok;}
ok=Integer(name,OBJPROP_COLOR,c)&&ok;
ok=Integer(name,OBJPROP_BACK,true)&&ok;
ok=Integer(name,OBJPROP_FILL,!historical)&&ok;
ok=Integer(name,OBJPROP_STYLE,historical?STYLE_DASH:STYLE_SOLID)&&ok;
ok=Integer(name,OBJPROP_WIDTH,1)&&ok;
ok=Integer(name,OBJPROP_SELECTABLE,false)&&ok;
ok=Check(ObjectSetString(0,name,OBJPROP_TOOLTIP,tooltip),"ObjectSetString tooltip",name)&&ok;
return ok;}
// Liquidity level / PDH-PDL marker (two-point trend line, no ray).
bool DrawLevel(const string tag,datetime t1,double p1,datetime t2,double p2,color c){
if(StringLen(tag)<1||t1<=0||t2<t1||!MathIsValidNumber(p1)||!MathIsValidNumber(p2))return false;
string name=prefix+"L_"+tag;bool ok=true;
if(ObjectFind(0,name)<0){if(!Check(ObjectCreate(0,name,OBJ_TREND,0,t1,p1,t2,p2),"ObjectCreate",name))return false;}
else{ok=Check(ObjectMove(0,name,0,t1,p1),"ObjectMove 0",name)&&ok;ok=Check(ObjectMove(0,name,1,t2,p2),"ObjectMove 1",name)&&ok;}
ok=Integer(name,OBJPROP_COLOR,c)&&ok;ok=Integer(name,OBJPROP_RAY_RIGHT,false)&&ok;ok=Integer(name,OBJPROP_BACK,true)&&ok;return ok;}
// Snapshot-only view. Incremental object reconciliation is a separate
// rendering upgrade; this first migration preserves the previous drawings.
bool Render(const SAnalysisSnapshot &snapshot,const bool show_historical,const int max_historical,const int extend_bars){
if(!snapshot.published||!QSMC_ValidSnapshotFacts(snapshot)||max_historical<0||extend_bars<0)return false;
// Complete numeric/time preflight before removing or creating any object.
for(int i=0;i<ArraySize(snapshot.zones);i++)if(QSMC_Chart::ZoneEnd(snapshot.zones[i],snapshot.asof,snapshot.period_seconds,extend_bars)==0)return false;
bool ok=Clear();
int historical_drawn=0;
if(show_historical&&max_historical>0){
for(int zi=ArraySize(snapshot.zones)-1;zi>=0&&historical_drawn<max_historical;zi--){
QSMC_Zone zz=snapshot.zones[zi];
if(QSMC_Chart::IsLiveZone(zz))continue;
if(DrawZone(zz.id,zz.available_time,zz.low,QSMC_Chart::ZoneEnd(zz,snapshot.asof,snapshot.period_seconds,0),zz.high,clrDimGray,true,"HISTORICAL - NOT ACTIVE | "+QSMC_ExplainZone(zz)))historical_drawn++;
else{ok=false;Print("QSMC: historical AOI draw failed #",zz.id," error=",GetLastError());}
}}
for(int zi=0;zi<ArraySize(snapshot.zones);zi++){
QSMC_Zone zz=snapshot.zones[zi];
if(!QSMC_Chart::IsLiveZone(zz))continue;
if(!DrawZone(zz.id,zz.available_time,zz.low,QSMC_Chart::ZoneEnd(zz,snapshot.asof,snapshot.period_seconds,extend_bars),zz.high,zz.direction==QSMC_BIAS_BULL?clrDodgerBlue:clrOrangeRed,false,"LIVE AOI | "+QSMC_ExplainZone(zz)))
{ok=false;Print("QSMC: live AOI draw failed #",zz.id," error=",GetLastError());}
}
for(int li=0;li<ArraySize(snapshot.levels);li++){QSMC_LiquidityLevel ll=snapshot.levels[li];
if(ll.state!=QSMC_LIQ_ACTIVE)continue;
ok=DrawLevel("L"+IntegerToString((long)ll.id),ll.event_time,ll.price,snapshot.asof,ll.price,clrGray)&&ok;}
if(snapshot.pdh>0){
ok=DrawLevel("PDH",snapshot.history_start,snapshot.pdh,snapshot.asof,snapshot.pdh,clrGold)&&ok;
ok=DrawLevel("PDL",snapshot.history_start,snapshot.pdl,snapshot.asof,snapshot.pdl,clrGold)&&ok;}
ChartRedraw(0);
return ok;}
bool Clear(){if(StringLen(prefix)==0)return true;return Check(ObjectsDeleteAll(0,prefix)>=0,"ObjectsDeleteAll",prefix);}
};
// Minimal operational diagnostics, NOT an analytical publication/dashboard.
// Separate ownership keeps normal zone reconciliation from deleting the panel.
class CQSMCDisplayStatus {
private:
bool enabled,called;string prefix,rows[8],last_log,last_view;datetime accepted_asof;ulong last_log_at;
void Error(const string operation){Print("QSMC UI: ",operation," error=",GetLastError());}
bool Integer(const string name,const ENUM_OBJECT_PROPERTY_INTEGER property,const long value){
if(ObjectSetInteger(0,name,property,value))return true;Error(name+" integer property "+IntegerToString((int)property));return false;}
bool Text(const string name,const ENUM_OBJECT_PROPERTY_STRING property,const string value){
if(ObjectSetString(0,name,property,value))return true;Error(name+" string property "+IntegerToString((int)property));return false;}
bool Ensure(const string name,const ENUM_OBJECT kind){
if(ObjectFind(0,name)>=0)return true;
ResetLastError();if(ObjectCreate(0,name,kind,0,0,0))return true;Error("ObjectCreate "+name);return false;}
public:
CQSMCDisplayStatus(){enabled=false;called=false;prefix="";last_log="";last_view="";accepted_asof=0;last_log_at=0;}
bool Enabled(){return enabled;}
void Notice(const string message){
if(!enabled)return;ulong now=GetTickCount64();
if(message!=last_log||now-last_log_at>=10000){Print("QSMC STATUS: ",message);last_log=message;last_log_at=now;}}
void Set(const int row,const string text){if(enabled&&row>=0&&row<8)rows[row]=text;}
bool Refresh(const bool force=false){
if(!enabled)return false;
int width=(int)MathMax(1,MathMin(620,ChartGetInteger(0,CHART_WIDTH_IN_PIXELS)-16));
int y=(int)MathMax(0,ChartGetInteger(0,CHART_HEIGHT_IN_PIXELS)-154);
string view=IntegerToString(width)+":"+IntegerToString(y);
for(int ri=0;ri<8;ri++)view+="\n"+rows[ri];
if(!force&&view==last_view)return true;
string bg=prefix+"BG";bool ok=Ensure(bg,OBJ_RECTANGLE_LABEL);
if(ok){ok=Integer(bg,OBJPROP_CORNER,CORNER_LEFT_UPPER)&&ok;
ok=Integer(bg,OBJPROP_XDISTANCE,8)&&ok;ok=Integer(bg,OBJPROP_YDISTANCE,y)&&ok;
ok=Integer(bg,OBJPROP_XSIZE,width)&&ok;ok=Integer(bg,OBJPROP_YSIZE,146)&&ok;
ok=Integer(bg,OBJPROP_BGCOLOR,clrBlack)&&ok;ok=Integer(bg,OBJPROP_COLOR,clrWhite)&&ok;
ok=Integer(bg,OBJPROP_BACK,false)&&ok;ok=Integer(bg,OBJPROP_SELECTABLE,false)&&ok;ok=Integer(bg,OBJPROP_HIDDEN,true)&&ok;}
int chars=MathMax(4,width/7);
for(int i=0;i<8;i++){
string name=prefix+IntegerToString(i);if(!Ensure(name,OBJ_LABEL)){ok=false;continue;}
ok=Integer(name,OBJPROP_CORNER,CORNER_LEFT_UPPER)&&ok;ok=Integer(name,OBJPROP_ANCHOR,ANCHOR_LEFT_UPPER)&&ok;
ok=Integer(name,OBJPROP_XDISTANCE,14)&&ok;ok=Integer(name,OBJPROP_YDISTANCE,y+6+i*17)&&ok;
ok=Integer(name,OBJPROP_COLOR,clrWhite)&&ok;ok=Integer(name,OBJPROP_FONTSIZE,9)&&ok;
ok=Integer(name,OBJPROP_BACK,false)&&ok;ok=Integer(name,OBJPROP_SELECTABLE,false)&&ok;ok=Integer(name,OBJPROP_HIDDEN,true)&&ok;
string line=StringLen(rows[i])<=chars?rows[i]:StringSubstr(rows[i],0,chars-3)+"...";
ok=Text(name,OBJPROP_FONT,"Consolas")&&ok;ok=Text(name,OBJPROP_TEXT,line)&&ok;
}
if(ok)last_view=view;else last_view="";
ChartRedraw(0);return ok;
}
bool Start(const string owner){
prefix=owner+"DIAG_";enabled=true;called=false;accepted_asof=0;last_log="";last_view="";last_log_at=0;
rows[0]="QSMC INITIALIZING";rows[1]="OnCalculate: NOT_CALLED";rows[2]="rates_total=n/a prev_calculated=n/a";
rows[3]="Context: NOT_EVALUATED";rows[4]="Snapshot: NOT_BUILT";rows[5]="Engine decision: NOT_AVAILABLE";
rows[6]="Dashboard: NOT_RENDERED | chart: NOT_RENDERED";rows[7]="Waiting for initialization";
return Refresh();
}
void Initialized(){Set(0,"QSMC INITIALIZED");Set(7,"Waiting for OnCalculate; no analysis published");Refresh();Notice("INITIALIZED: buffer, plot and module storage ready");}
void Begin(const int total,const int previous){
if(!enabled)return;
if(!called){Notice("OnCalculate ENTER rates_total="+IntegerToString(total)+" prev_calculated="+IntegerToString(previous));called=true;}
rows[1]="OnCalculate: CALLED";rows[2]="rates_total="+IntegerToString(total)+" prev_calculated="+IntegerToString(previous);
rows[3]="Context: NOT_EVALUATED";rows[4]="Snapshot: NOT_BUILT";rows[5]="Engine decision: NOT_AVAILABLE";rows[6]="Dashboard: NOT_RENDERED | chart: NOT_RENDERED";
rows[7]="Last accepted asof="+IntegerToString((long)accepted_asof);
}
void Stop(const string stage,const string reason,const int error=0){
if(!enabled)return;rows[1]="OnCalculate: BLOCKED ["+stage+"]";
rows[7]=reason+" | last accepted asof="+IntegerToString((long)accepted_asof);
Refresh();Notice(stage+": "+reason+" error="+IntegerToString(error));}
void InitFailed(const string reason,const int error=0){Set(0,"QSMC INITIALIZATION FAILED");Stop("OnInit",reason,error);}
void Accepted(const datetime asof){if(!enabled)return;accepted_asof=asof;rows[1]="OnCalculate: PUBLISHED";rows[4]="Snapshot: PUBLISHED";rows[7]="Last accepted asof="+IntegerToString((long)asof);}
void Clear(){if(enabled&&StringLen(prefix)>0&&ObjectsDeleteAll(0,prefix)<0)Error("ObjectsDeleteAll "+prefix);enabled=false;}
};
#endif
