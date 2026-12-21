// Phase 1.6 MQL5 test: zone lifecycle completeness (spec 5/7) - touch
// history, distinct mitigation/invalidation/expiry stamps, expiry wiring,
// and the zone explanation payload. Mirrors tools/audit/qsmc_reference_
// harness.py scen_zone_explanation + scen_zone_timestamps (ENGINE 58/0
// there). Analysis only: no OrderSend, no trading logic.
#include <QSMC/QSMC_Types.mqh>
#include <QSMC/QSMC_SvpZones.mqh>
#include <QSMC/QSMC_SvpEngine.mqh>
bool g_failed=false;
void Expect(bool ok,string label){
if(!ok){g_failed=true;Print("FAIL: ",label);}else{Print("PASS: ",label);}}
void FillSynth(MqlRates &out[],int n){
ArrayResize(out,n);
double price=2000.0;long t0=1740960000;
for(int i=0;i<n;i++){
double step;
if(i<8)step=0.1;
else if(i<88)step=(((i-8)/8)%2==0?1.25:-1.25);
else if(i==118)step=-4.0;
else if(i==119)step=6.0;
else step=2.0;
double o=price;double c=price+step;
double h,l;
if(c>=o){h=c+0.20;l=o-0.15;}else{h=o+0.15;l=c-0.20;}
out[i].time=(datetime)(t0+i*300);out[i].high=h;out[i].low=l;
out[i].close=c;out[i].open=o;out[i].tick_volume=1;out[i].real_volume=0;out[i].spread=0;price=c;}}
void FillStair(MqlRates &out[],int n,bool bull){
ArrayResize(out,n);
double price=2000.0;long t0=1743552000;
for(int i=0;i<n;i++){
bool pullback=(i%11)>=8;
double step;
if(bull)step=pullback?-0.6:1.0;
else step=pullback?0.6:-1.0;
double o=price;double c=price+step;
double h,l;
if(c>=o){h=c+0.20;l=o-0.15;}else{h=o+0.15;l=c-0.20;}
out[i].time=(datetime)(t0+i*3600);out[i].high=h;out[i].low=l;
out[i].close=c;out[i].open=o;out[i].tick_volume=1;out[i].real_volume=0;out[i].spread=0;price=c;}}
void FillGrind(MqlRates &out[],int n){
ArrayResize(out,n);
double price=2000.0;long t0=1740960000;double top=0;
for(int i=0;i<88;i++){
double step=(i<8?0.1:(((i-8)/8)%2==0?1.25:-1.25));
double o=price;double c=price+step;
double h,l;
if(c>=o){h=c+0.20;l=o-0.15;}else{h=o+0.15;l=c-0.20;}
if(h>top)top=h;
out[i].time=(datetime)(t0+i*300);out[i].high=h;out[i].low=l;
out[i].close=c;out[i].open=o;out[i].tick_volume=1;out[i].real_volume=0;out[i].spread=0;price=c;}
for(int i=88;i<n;i++){
double o=price;double c=price+0.20;
if(price<top-0.25&&top-0.25<=c)c=top-0.25;
else if(price>=top-0.25&&price<top+0.0005)c=top+0.0005;
double h=c+0.20;double l=o-0.15;
out[i].time=(datetime)(t0+i*300);out[i].high=h;out[i].low=l;
out[i].close=c;out[i].open=o;out[i].tick_volume=1;out[i].real_volume=0;out[i].spread=0;price=c;}}
void B(MqlRates &b,datetime t,double h,double l,double c){
b.time=t;b.high=h;b.low=l;b.close=c;b.open=c;}
void TestTextTables(){
Print("--- text tables ---");
Expect(QSMC_ZoneKindText(QSMC_ZONE_OB)=="order block"
&&QSMC_ZoneKindText(QSMC_ZONE_FVG)=="FVG",
"every zone kind has display text");
bool ok=true;
for(int st=(int)QSMC_ZONE_ACTIVE;st<=(int)QSMC_ZONE_EXPIRED;st++)
if(QSMC_ZoneStateText((QSMC_ZoneState)st)=="")ok=false;
Expect(ok&&QSMC_ZoneStateText(QSMC_ZONE_INVALID)=="INVALIDATED"
&&QSMC_ZoneStateText(QSMC_ZONE_EXPIRED)=="EXPIRED",
"every zone state has display text");}
void TestStagedLifecycle(){
Print("--- staged lifecycle with exact stamps ---");
MqlRates b;
CQSMCZones zb;
zb.Add(QSMC_ZONE_OB,QSMC_BIAS_BULL,100,100,10,11,8,1000);
B(b,100,10.5,9.9,10.2);zb.Update(b);
Expect(zb.Get(0).state==QSMC_ZONE_ACTIVE&&zb.Get(0).touch_count==0,
"creation bar never touches its own zone");
B(b,200,10.5,9.9,10.2);zb.Update(b);
Expect(zb.Get(0).state==QSMC_ZONE_TOUCHED&&zb.Get(0).touch_count==1
&&zb.Get(0).first_touch_time==200,
"first touch stamps touch history");
B(b,300,10.5,9.9,10.2);zb.Update(b);
Expect(zb.Get(0).state==QSMC_ZONE_MITIGATED&&zb.Get(0).mitigated_time==300
&&zb.Get(0).touch_count==2,"second touch mitigates with its own stamp");
string text=QSMC_ExplainZone(zb.Get(0));
Expect(StringFind(text,"order block")>=0&&StringFind(text,"MITIGATED")>=0
&&StringFind(text,"bullish")>=0&&StringFind(text,"touches=2")>=0
&&StringFind(text,"first_touch=200")>=0&&StringFind(text,"mitigated=300")>=0
&&StringFind(text,"invalidated=0")>=0,
"explanation names kind, state, geometry and stamps");
CQSMCZones zbe;
zbe.Add(QSMC_ZONE_FVG,QSMC_BIAS_BULL,100,100,10,11,8,500);
B(b,600,10.5,9.9,10.2);zbe.Update(b);
Expect(zbe.Get(0).state==QSMC_ZONE_EXPIRED&&zbe.Get(0).expired_time==600
&&zbe.Get(0).touch_count==0,"expiry is terminal with its own stamp");
CQSMCZones zbi;
zbi.Add(QSMC_ZONE_FVG,QSMC_BIAS_BULL,100,100,10,11,8,500);
B(b,600,10.5,9.9,7.5);zbi.Update(b);
Expect(zbi.Get(0).state==QSMC_ZONE_INVALID
&&zbi.Get(0).invalidated_time==600&&zbi.Get(0).expired_time==0,
"invalidation beats expiry (conservative order)");}
bool HasZoneState(CQSMCEngine &e,QSMC_ZoneState st){
for(int i=0;i<e.ZoneCount();i++)if(e.ZoneAt(i).state==st)return true;
return false;}
void CheckZoneEngine(CQSMCEngine &e,const QSMC_EngineParams &p,
bool &ok_kind,bool &ok_stamps,bool &ok_order,bool &ok_expiry,
bool &all_five){
for(int i=0;i<e.ZoneCount();i++){
QSMC_Zone z=e.ZoneAt(i);
if(z.kind!=QSMC_ZONE_OB&&z.kind!=QSMC_ZONE_FVG)ok_kind=false;
if(QSMC_ExplainZone(z)=="")ok_kind=false;
if((z.touch_count>0)!=(z.first_touch_time>0))ok_stamps=false;
if(z.first_touch_time!=0&&!(z.available_time<z.first_touch_time))ok_order=false;
if(z.mitigated_time!=0&&!(z.first_touch_time!=0&&z.first_touch_time<z.mitigated_time))ok_order=false;
if(z.invalidated_time!=0&&!(z.available_time<z.invalidated_time))ok_order=false;
if(z.expired_time!=0&&!(z.available_time<z.expired_time))ok_order=false;
if(z.state==QSMC_ZONE_ACTIVE&&!(z.touch_count==0&&z.validation_time==z.available_time))ok_stamps=false;
if(z.state==QSMC_ZONE_TOUCHED){all_five=true;
if(!(z.touch_count>=1&&z.first_touch_time>0&&z.mitigated_time==0
&&z.validation_time==z.first_touch_time))ok_stamps=false;}
if(z.state==QSMC_ZONE_MITIGATED){all_five=true;
if(!(z.touch_count>=2&&z.validation_time==z.mitigated_time))ok_stamps=false;}
if(z.state==QSMC_ZONE_INVALID){all_five=true;
if(!(z.invalidated_time>0&&z.validation_time==z.invalidated_time))ok_stamps=false;}
if(z.state==QSMC_ZONE_EXPIRED){all_five=true;
if(!(z.expired_time>0&&z.validation_time==z.expired_time))ok_stamps=false;}
if(!(z.expiry_time>0&&z.expiry_time==z.available_time
+p.period_seconds*p.signal_expiry_bars))ok_expiry=false;}}
void TestEnginePayloads(){
Print("--- engine payloads and timestamp invariants ---");
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
bool ok_kind=true,ok_stamps=true,ok_order=true,ok_expiry=true,all_five=false;
MqlRates r100[];FillSynth(r100,100);
CQSMCEngine e100;e100.Process(r100,100,p);
Expect(e100.ZoneCount()>0,"engine produced zones (n=100)");
CheckZoneEngine(e100,p,ok_kind,ok_stamps,ok_order,ok_expiry,all_five);
MqlRates r400[];FillSynth(r400,400);
CQSMCEngine e400;e400.Process(r400,400,p);
CheckZoneEngine(e400,p,ok_kind,ok_stamps,ok_order,ok_expiry,all_five);
MqlRates rg[];FillGrind(rg,200);
CQSMCEngine eg;eg.Process(rg,200,p);
CheckZoneEngine(eg,p,ok_kind,ok_stamps,ok_order,ok_expiry,all_five);
MqlRates st[];FillStair(st,120,true);
CQSMCEngine es;es.Process(st,120,p);
CheckZoneEngine(es,p,ok_kind,ok_stamps,ok_order,ok_expiry,all_five);
Expect(ok_kind,"engine zones carry a known kind and render explanations");
Expect(ok_order,"touch/mitigation/termination stamps ordered after availability");
Expect(ok_stamps,"current state implies its stamps (validation == last stamp)");
Expect(ok_expiry,"engine zone expiry == available + signal_expiry_bars*period");
Expect(all_five&&HasZoneState(e100,QSMC_ZONE_MITIGATED)
&&HasZoneState(es,QSMC_ZONE_TOUCHED)
&&HasZoneState(es,QSMC_ZONE_INVALID)
&&HasZoneState(e400,QSMC_ZONE_EXPIRED)
&&HasZoneState(e100,QSMC_ZONE_ACTIVE),
"all five zone states observed across fixtures");}
void OnStart(){
TestTextTables();
TestStagedLifecycle();
TestEnginePayloads();
if(g_failed){Print("RESULT: FAIL");return;}
Print("RESULT: PASS");}
