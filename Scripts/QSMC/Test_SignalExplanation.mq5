// Phase 1.5 MQL5 test: signal explanation payload and transition timestamps
// (spec 7). Mirrors tools/audit/qsmc_reference_harness.py scen_signal_
// explanation + scen_signal_timestamps (ENGINE 42/0 there), plus direct
// registry unit tests for the kind/state text tables. Analysis only: no
// OrderSend, no trading logic.
#include <QSMC/QSMC_Types.mqh>
#include <QSMC/QSMC_SignalRegistry.mqh>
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
// synth(88) + one wick-pierce bar: high above the active top level, close
// below - the SWEEP_REJECTION detection path.
void FillReject(MqlRates &out[]){
FillSynth(out,89);
out[88].time=out[87].time+300;out[88].high=2011.3;out[88].low=2010.4;
out[88].close=2010.7;out[88].open=2010.5;out[88].tick_volume=1;out[88].real_volume=0;out[88].spread=0;}
bool HasKind(CQSMCEngine &e,QSMC_DetectionKind k){
for(int i=0;i<e.SignalCount();i++)if(e.SignalAt(i).kind==k)return true;
return false;}
void TestTextTables(){
Print("--- text tables ---");
bool ok=true;
for(int k=(int)QSMC_DETECT_NONE;k<=(int)QSMC_DETECT_OB;k++)
if(QSMC_DetectionKindText((QSMC_DetectionKind)k)=="")ok=false;
Expect(ok,"every detection kind has display text");
ok=true;
for(int st=(int)QSMC_SIGNAL_DETECTED;st<=(int)QSMC_SIGNAL_COMPLETED;st++)
if(QSMC_SignalStateText((QSMC_SignalState)st)=="")ok=false;
Expect(ok,"every lifecycle state has display text");
Expect(QSMC_DetectionKindText(QSMC_DETECT_PDH)=="PDH sweep"
&&QSMC_DetectionKindText(QSMC_DETECT_MSS)=="MSS"
&&QSMC_SignalStateText(QSMC_SIGNAL_WAITING_CONFIRMATION)=="WAITING_CONFIRMATION",
"kind/state text content");}
void TestRegistryPayload(){
Print("--- registry payload and staged timestamps ---");
CQSMCSignalRegistry q;
ulong id=q.Register(QSMC_BIAS_BULL,90,100,10,8,1000,12,QSMC_DETECT_EQUAL_LEVEL);
QSMC_Signal x=q.Get(0);
Expect(id!=0&&x.kind==QSMC_DETECT_EQUAL_LEVEL&&x.watching_time==0
&&x.approaching_time==0&&x.waiting_time==0,"kind stored, timestamps start zero");
MqlRates b,p;
b.time=100;b.high=10.2;b.low=9.8;b.close=10;b.open=10;
p.time=40;p.high=10;p.low=9;p.close=9.5;p.open=9.5;
q.Update(b,p,1,0.2);
Expect(q.Get(0).state==QSMC_SIGNAL_DETECTED&&q.Get(0).watching_time==0,
"never transitions on the creation candle");
b.time=160;b.high=9;b.low=8.5;b.close=8.5;b.open=8.6;
q.Update(b,p,1,0.2);
Expect(q.Get(0).state==QSMC_SIGNAL_WATCHING&&q.Get(0).watching_time==160,
"watching transition timestamp recorded");
b.time=200;b.high=9.8;b.low=9.3;b.close=9.5;b.open=9.4;
q.Update(b,p,1,0.2);
Expect(q.Get(0).state==QSMC_SIGNAL_APPROACHING&&q.Get(0).approaching_time==200,
"approaching transition timestamp recorded");
b.time=220;b.high=10.2;b.low=9.8;b.close=10;b.open=10;
q.Update(b,p,1,0.2);
Expect(q.Get(0).state==QSMC_SIGNAL_ZONE_TOUCHED&&q.Get(0).touch_time==220,
"touch transition timestamp recorded");
b.time=280;b.high=10.5;b.low=9.9;b.close=10.1;b.open=10.1;
q.Update(b,p,1,0.2);
Expect(q.Get(0).state==QSMC_SIGNAL_WAITING_CONFIRMATION
&&q.Get(0).waiting_time==280,"waiting transition timestamp recorded");
p.time=280;p.high=10.5;p.low=9.9;p.close=10.1;p.open=10.1;
b.time=340;b.high=11;b.low=10;b.close=10.8;b.open=10.2;
q.Update(b,p,1,0.2);
x=q.Get(0);
Expect(x.state==QSMC_SIGNAL_CONFIRMED&&x.confirmation_time==340
&&x.touch_time==220&&x.waiting_time==280,
"touch < waiting < confirmation (touch is never a confirmation)");
string text=QSMC_ExplainSignal(x);
Expect(StringFind(text,"equal level")>=0&&StringFind(text,"CONFIRMED")>=0
&&StringFind(text,"required: close above level")>=0
&&StringFind(text,"level=10")>=0,
"explanation names kind, state, level and required confirmation");}
void CheckEngine(CQSMCEngine &e,bool &has_confirm,bool &ok){
for(int i=0;i<e.SignalCount();i++){
QSMC_Signal x=e.SignalAt(i);
if(x.kind==QSMC_DETECT_NONE)ok=false;
if(!(x.event_time<=x.available_time))ok=false;
datetime ts[5];
ts[0]=x.watching_time;ts[1]=x.approaching_time;ts[2]=x.touch_time;
ts[3]=x.waiting_time;ts[4]=x.confirmation_time;
for(int j=0;j<5;j++)if(ts[j]!=0&&!(x.available_time<ts[j]))ok=false;
if(x.waiting_time!=0&&!(x.touch_time!=0&&x.touch_time<x.waiting_time))ok=false;
if(x.confirmation_time!=0&&!(x.waiting_time<x.confirmation_time))ok=false;
if(x.termination_time!=0&&x.confirmation_time!=0
&&!(x.confirmation_time<=x.termination_time))ok=false;
if(x.state==QSMC_SIGNAL_WATCHING&&x.watching_time==0)ok=false;
if(x.state==QSMC_SIGNAL_APPROACHING&&x.approaching_time==0)ok=false;
if(x.state==QSMC_SIGNAL_ZONE_TOUCHED&&x.touch_time==0)ok=false;
if((x.state==QSMC_SIGNAL_WAITING_CONFIRMATION||x.state==QSMC_SIGNAL_CONFIRMED)
&&!(x.touch_time!=0&&x.waiting_time!=0))ok=false;
if(x.state==QSMC_SIGNAL_CONFIRMED&&x.confirmation_time==0)ok=false;
if((x.state==QSMC_SIGNAL_INVALIDATED||x.state==QSMC_SIGNAL_EXPIRED)
&&x.termination_time==0)ok=false;
if(x.state==QSMC_SIGNAL_COMPLETED
&&!(x.confirmation_time!=0&&x.termination_time!=0))ok=false;
if(x.confirmation_time!=0){has_confirm=true;if(x.touch_time==x.confirmation_time)ok=false;}}}
void TestEnginePayload(){
Print("--- engine payloads and timestamp invariants ---");
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
MqlRates r100[];FillSynth(r100,100);
CQSMCEngine e100;e100.Process(r100,100,p);
bool all_kind=true;
for(int i=0;i<e100.SignalCount();i++)if(e100.SignalAt(i).kind==QSMC_DETECT_NONE)all_kind=false;
Expect(all_kind&&e100.SignalCount()>0,"every signal carries a detection reason (n=100)");
Expect(HasKind(e100,QSMC_DETECT_EQUAL_LEVEL)&&HasKind(e100,QSMC_DETECT_FVG)
&&HasKind(e100,QSMC_DETECT_OB)&&HasKind(e100,QSMC_DETECT_CHOCH)
&&HasKind(e100,QSMC_DETECT_SWEEP_ACCEPTANCE),
"equal level / FVG / OB / CHoCH / sweep acceptance kinds observed");
MqlRates st[];FillStair(st,120,true);
CQSMCEngine eb;eb.Process(st,120,p);
Expect(HasKind(eb,QSMC_DETECT_BOS),"BOS kind observed on the staircase");
MqlRates rj[];FillReject(rj);
CQSMCEngine er;er.Process(rj,89,p);
Expect(HasKind(er,QSMC_DETECT_SWEEP_REJECTION),
"sweep rejection kind observed on the wick-pierce fixture");
bool has_confirm=false,ok=true;
CheckEngine(e100,has_confirm,ok);
MqlRates r120[];FillSynth(r120,120);
CQSMCEngine e120;e120.Process(r120,120,p);CheckEngine(e120,has_confirm,ok);
MqlRates r400[];FillSynth(r400,400);
CQSMCEngine e400;e400.Process(r400,400,p);CheckEngine(e400,has_confirm,ok);
MqlRates rg[];FillGrind(rg,200);
CQSMCEngine eg;eg.Process(rg,200,p);CheckEngine(eg,has_confirm,ok);
CheckEngine(eb,has_confirm,ok);
CheckEngine(er,has_confirm,ok);
Expect(ok,"event<=available, transitions strictly after available, state implies timestamps");
Expect(has_confirm,"a confirmed chain exists somewhere in the fixtures");}
void OnStart(){
TestTextTables();
TestRegistryPayload();
TestEnginePayload();
if(g_failed){Print("RESULT: FAIL");return;}
Print("RESULT: PASS");}
