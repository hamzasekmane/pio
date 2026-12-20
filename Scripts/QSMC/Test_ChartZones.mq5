// Run on a MetaTrader chart. Creates and deletes only uniquely prefixed
// test objects; does not alter the engine or existing indicator objects.
#include <QSMC/QSMC_SvpChart.mqh>
void Expect(bool condition,string label){Print(condition?"PASS ":"FAIL ",label);}
void OnStart(){
QSMC_Zone z;ZeroMemory(z);
z.id=1;z.available_time=D'2026.12.20 10:00';z.validation_time=z.available_time;
z.low=100;z.high=110;z.state=QSMC_ZONE_ACTIVE;
datetime asof=z.available_time+600;
Expect(QSMC_Chart::IsLiveZone(z),"active zone is live");
Expect(QSMC_Chart::ZoneEnd(z,asof,300,12)==asof+3600,"live extension uses chart period");
Expect(QSMC_Chart::ZoneEnd(z,z.available_time,300,0)==z.available_time+300,"new zone has nonzero width");
z.state=QSMC_ZONE_TOUCHED;
Expect(QSMC_Chart::IsLiveZone(z),"touched zone remains live");
z.state=QSMC_ZONE_MITIGATED;z.validation_time=z.available_time+300;
Expect(!QSMC_Chart::IsLiveZone(z),"mitigated zone is historical");
Expect(QSMC_Chart::ZoneEnd(z,asof,300,12)==z.validation_time,"historical zone stops at transition");
z.state=QSMC_ZONE_INVALID;
Expect(!QSMC_Chart::IsLiveZone(z),"invalid zone is historical");
z.state=QSMC_ZONE_EXPIRED;
Expect(!QSMC_Chart::IsLiveZone(z),"expired zone is historical");
CQSMCChart chart,other;
string prefix="QSMC_CHART_TEST_"+(string)GetMicrosecondCount()+"_";
chart.SetPrefix(prefix+"A_");other.SetPrefix(prefix+"B_");
Expect(chart.DrawZone(1,z.available_time,z.low,asof,z.high,clrDodgerBlue,false,"LIVE AOI"),"live rectangle created");
Expect(chart.DrawZone(2,z.available_time,z.low,z.validation_time,z.high,clrDimGray,true,"HISTORICAL - NOT ACTIVE"),"historical rectangle created");
string live=prefix+"A_Z_1",history=prefix+"A_Z_2";
Expect(ObjectGetInteger(0,live,OBJPROP_FILL)!=0,"live rectangle is filled");
Expect(ObjectGetInteger(0,history,OBJPROP_FILL)==0,"historical rectangle is not filled");
Expect(ObjectGetInteger(0,history,OBJPROP_STYLE)==STYLE_DASH,"historical border is dashed");
Expect(ObjectGetString(0,history,OBJPROP_TOOLTIP)=="HISTORICAL - NOT ACTIVE","historical status is explicit");
Expect(other.DrawZone(1,z.available_time,z.low,asof,z.high,clrOrangeRed),"second owner created");
chart.Clear();
Expect(ObjectFind(0,live)<0&&ObjectFind(0,history)<0,"owned rectangles cleaned up");
Expect(ObjectFind(0,prefix+"B_Z_1")>=0,"cleanup preserves other owner");
other.Clear();ChartRedraw(0);
Print("Test_ChartZones complete");
}
