// Phase 1.4 MQL5 test: multi-timeframe foundation (QSMC_SvpMTF.mqh) and its
// decision wiring. Every expectation below is mirrored, with the same
// fixtures, from tools/audit/qsmc_reference_harness.py where it is executed
// (ENGINE 27/0): structure bias per frame, D1/H4/H1 agreement/conflict,
// the higher-timeframe Decide input, and the readiness census.
// Analysis only: no OrderSend, no trading logic.
#include <QSMC/QSMC_Types.mqh>
#include <QSMC/QSMC_SvpCore.mqh>
#include <QSMC/QSMC_SvpMTF.mqh>
#include <QSMC/QSMC_SvpEngine.mqh>
bool g_failed=false;
void Expect(bool ok,string label){
if(!ok){g_failed=true;Print("FAIL: ",label);}else{Print("PASS: ",label);}}
// Harness synth mirror (incl. the 118/119 pullback of phase 2).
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
// Harness stair mirror: 8-bar impulse +-1.0 + 3-bar pullback +-0.6, 1-hour bars.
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
// Harness synth_grind mirror: sawtooth [0,88) + park-and-jump grind so the
// crossing bar lands inside the acceptance window (structure+liquidity BULL,
// zone BEAR, confluence score 2).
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
void TestStructureBias(){
Print("--- MTF structure bias (causal per-frame pass) ---");
MqlRates bull[],bear[],flat[],tiny[];
FillStair(bull,120,true);FillStair(bear,120,false);
FillSynth(flat,88);FillSynth(tiny,5);
QSMC_Bias b=QSMC_BIAS_NEUTRAL;
bool ok=QSMC_MTF::StructureBias(bull,120,3,3,b);
Expect(ok&&b==QSMC_BIAS_BULL,"bull staircase resolves BULL");
ok=QSMC_MTF::StructureBias(bear,120,3,3,b);
Expect(ok&&b==QSMC_BIAS_BEAR,"bear staircase resolves BEAR");
ok=QSMC_MTF::StructureBias(flat,88,3,3,b);
Expect(ok&&b==QSMC_BIAS_NEUTRAL,"ranging sawtooth has no structural opinion");
ok=QSMC_MTF::StructureBias(tiny,5,3,3,b);
Expect(!ok&&b==QSMC_BIAS_NEUTRAL,"too few bars -> not ready");
// Causality: a wild future bar beyond n must not change the closed-bar result.
MqlRates wild[];
ArrayResize(wild,121);
ArrayCopy(wild,bull,0,0,120);
wild[120].time=bull[119].time+3600;wild[120].high=9999;wild[120].low=1;
wild[120].close=2;wild[120].open=5000;wild[120].tick_volume=1;wild[120].real_volume=0;wild[120].spread=0;
QSMC_Bias a1=QSMC_BIAS_NEUTRAL,a2=QSMC_BIAS_NEUTRAL;
QSMC_MTF::StructureBias(bull,120,3,3,a1);
QSMC_MTF::StructureBias(wild,120,3,3,a2);
Expect(a1==a2,"appending a future bar cannot change the closed-bar result");}
void TestAgreement(){
Print("--- MTF agreement/conflict across D1/H4/H1 ---");
MqlRates bull[],bear[],flat[],tiny[];
FillStair(bull,120,true);FillStair(bear,120,false);
FillSynth(flat,88);FillSynth(tiny,5);
QSMC_MTFSnapshot s;
QSMC_MTF::Evaluate(bull,120,bull,120,bull,120,3,3,s);
Expect(s.bias==QSMC_BIAS_BULL&&!s.conflict,"all frames BULL -> unanimous BULL");
QSMC_MTF::Evaluate(bull,120,bear,120,bear,120,3,3,s);
Expect(s.bias==QSMC_BIAS_NEUTRAL&&s.conflict,"D1 BULL vs H4/H1 BEAR -> conflict NEUTRAL");
QSMC_MTF::Evaluate(flat,88,bull,120,bull,120,3,3,s);
Expect(s.bias==QSMC_BIAS_BULL&&!s.conflict,"NEUTRAL D1 abstains -> H4/H1 BULL");
QSMC_MTF::Evaluate(tiny,5,bull,120,bull,120,3,3,s);
Expect(s.bias==QSMC_BIAS_BULL&&!s.d1.ready,"not-ready D1 excluded -> BULL");
QSMC_MTF::Evaluate(flat,88,flat,88,flat,88,3,3,s);
Expect(s.bias==QSMC_BIAS_NEUTRAL&&!s.conflict,"all frames abstain -> NEUTRAL");
QSMC_MTFSnapshot previous=s;
bool ready=QSMC_MTF::Evaluate(tiny,5,tiny,5,tiny,5,3,3,s);
Expect(!ready&&s.bias==previous.bias&&s.d1.ready==previous.d1.ready&&s.h4.ready==previous.h4.ready&&s.h1.ready==previous.h1.ready&&s.asof==previous.asof,
"nothing ready -> false and previous committed output retained");}
void TestDecideReadiness(){
Print("--- Decision higher-TF input + readiness census ---");
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
MqlRates grind[];FillGrind(grind,200);
CQSMCEngine e;
e.Process(grind,200,p);
Expect(e.StructureBias()==QSMC_BIAS_BULL&&e.LiquidityBias()==QSMC_BIAS_BULL
&&e.ZoneBias()==QSMC_BIAS_BEAR,"grind fixture: inconclusive (BULL structure, BULL liq, BEAR zones)");
QSMC_DecisionState d=e.Decide();
Expect(d.output==QSMC_DECISION_WATCH&&StringFind(d.reason,"waiting for close")==0,
"no higher-TF input -> level wait WATCH");
d=e.Decide(QSMC_BIAS_BULL);
Expect(d.output==QSMC_DECISION_BUY_BIAS&&StringFind(d.reason,"+htf")>=0,
"aligned higher-TF -> BUY BIAS with +htf evidence");
d=e.Decide(QSMC_BIAS_BEAR);
Expect(d.output==QSMC_DECISION_WATCH
&&StringFind(d.reason,"waiting for higher-timeframe agreement")>=0
&&StringFind(d.reason,"local bullish vs higher-timeframe bearish")>=0,
"contrary higher-TF -> agreement WATCH");
MqlRates r160[];FillSynth(r160,160);
CQSMCEngine e2;e2.Process(r160,160,p);
QSMC_Readiness rd=e2.Readiness();
int buckets=rd.detected+rd.watching+rd.approaching+rd.zone_touched
+rd.awaiting_confirmation+rd.confirmed_active;
Expect(buckets==rd.active_total&&rd.active_total>0,
"readiness buckets partition the active signals (n=160)");
MqlRates r400[];FillSynth(r400,400);
CQSMCEngine e3;e3.Process(r400,400,p);
QSMC_Readiness rd3=e3.Readiness();
// Phase 1.6: zone expiry reclaims stale slots, so fresh signals keep
// forming - every active signal at n=400 must sit inside the expiry window.
datetime last_t=(datetime)(1740960000+399*300);
bool fresh=true;int act=0;
for(int i=0;i<e3.SignalCount();i++){QSMC_Signal x=e3.SignalAt(i);
if(x.state<QSMC_SIGNAL_INVALIDATED){act++;
if(!(x.available_time+p.period_seconds*p.signal_expiry_bars>last_t))fresh=false;}}
Expect(fresh&&act>0,"only fresh-window signals active at n=400 (expiry enforced)");
Expect(rd3.detected+rd3.active_total<=e3.SignalCount(),
"census never exceeds the registry size");}
void OnStart(){
TestStructureBias();
TestAgreement();
TestDecideReadiness();
if(g_failed){Print("RESULT: FAIL");return;}
Print("RESULT: PASS");}
