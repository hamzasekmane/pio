// Native counterpart for new continuation behavior. UNVERIFIED until MT5 run.
#include <QSMC/QSMC_SvpDashboard.mqh>
void Check(bool value,string label){Print(value?"PASS ":"FAIL ",label);}
MqlRates ClosedBar(datetime t,double close,double low,double high){MqlRates b;ZeroMemory(b);b.time=t;b.open=b.close=close;b.low=low;b.high=high;b.tick_volume=1;return b;}
void OnStart(){
CQSMCSignalRegistry registry;
ulong id=registry.Register(QSMC_BIAS_BULL,10,20,100,90,1000,120);
registry.Update(ClosedBar(30,101,100.5,101.5),ClosedBar(20,105,104,106),2,.2);
registry.Update(ClosedBar(40,105,104,106),ClosedBar(30,101,100.5,101.5),2,.2);
Check(registry.Get(0).state==QSMC_SIGNAL_WATCHING,"approach retreats");
registry.Update(ClosedBar(50,100.5,99.5,101),ClosedBar(40,105,104,106),2,.2);
registry.Update(ClosedBar(60,101,100.5,101.5),ClosedBar(50,100.5,99.5,101),2,.2);
registry.Update(ClosedBar(70,103,101.5,103.5),ClosedBar(60,101,100.5,101.5),2,.2);
Check(registry.Get(0).state==QSMC_SIGNAL_CONFIRMED,"local confirmation");
registry.Update(ClosedBar(80,99,98,101),ClosedBar(70,103,101.5,103.5),2,.2);
Check(registry.Get(0).state==QSMC_SIGNAL_WATCHING&&registry.Get(0).confirmation_time==70,"retraction retains historical confirmation only");
registry.Update(ClosedBar(90,100.5,99.5,101),ClosedBar(80,99,98,101),2,.2);
registry.Update(ClosedBar(100,101,100.5,101.5),ClosedBar(90,100.5,99.5,101),2,.2);
registry.Update(ClosedBar(110,103,101.5,103.5),ClosedBar(100,101,100.5,101.5),2,.2);
Check(registry.Get(0).state==QSMC_SIGNAL_CONFIRMED&&registry.Get(0).id==id&&registry.Get(0).confirmation_time==110,"same identity reconfirms");
MqlRates bars[];if(ArrayResize(bars,12)!=12){Print("FAIL allocation");return;}
for(int i=0;i<12;i++){bars[i]=ClosedBar(300*(i+1),101+i,99.5+i,101.25+i);bars[i].open=100+i;}
QSMC_Features features;ZeroMemory(features);
Check(QSMC_SmcX::Extract(bars,12,2,features)&&features.efficiency==1&&features.pressure_bars==12,"closed-bar behavior measurements");
CQSMCZones zones;zones.Add(QSMC_ZONE_OB,QSMC_BIAS_BULL,10,20,98,99,97);zones.Add(QSMC_ZONE_FVG,QSMC_BIAS_BEAR,10,20,101,102,103);
QSMC_Zone refs[];if(ArrayResize(refs,2)!=2){Print("FAIL allocation");return;}refs[0]=zones.Get(0);refs[1]=zones.Get(1);
QSMC_AOIResult reference;
Check(QSMC_AOI::Reference(refs,2,100,QSMC_BIAS_BULL,30,reference)&&reference.found&&reference.zone_index==0,"bullish reference");
Check(QSMC_AOI::Reference(refs,2,100,QSMC_BIAS_BEAR,30,reference)&&reference.found&&reference.zone_index==1,"bearish reference");
Print("Complete: local facts only; triggers NOT SCORED; not native proof unless this log is from MT5.");
}
