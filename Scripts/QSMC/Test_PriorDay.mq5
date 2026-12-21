// Test_PriorDay (Phase 5): M-7/R2 - QSMC_Session::PriorDay writes its
// out-params ONLY on success; the engine keeps 0.0 (no sentinels) until a
// full prior calendar day exists, then a PDH sweep registers DETECT_PDH.
// Session::Build keeps its sentinel+prior_day_ready contract.
// Mirror of the EXECUTED Python scenario "Prior day: M-7 no-sentinel +
// PDH sweep signal" in tools/audit/qsmc_reference_harness.py.
// MQL5 compilation is BLOCKED; mirror-verified only - never claimed as an
// executed MQL5 test.
#include <QSMC/QSMC_SvpEngine.mqh>
#include <QSMC/QSMC_SvpSession.mqh>
void Expect(bool c,string l){if(c)Print("PASS ",l);else Print("FAIL ",l);}
// day 1: 30 bars, oracle high 102.0 (bar 10) / low 98.2 (bar 11)
void Day1(MqlRates &out[],int n){
ArrayResize(out,n);datetime t0=1740960000;
for(int i=0;i<n;i++){double c=100.0+(i%2==0?0.2:-0.2);double h=c+0.3,l=c-0.3;
if(i==10)h=102.0;if(i==11)l=98.2;
if(i==13)h=102.0; // second bar at the max: no confirmable swing at 102,
                   // so the PDH is not already a liquidity level and the
                   // sweep registers a real DETECT_PDH (no dedup collision)
out[i].time=(datetime)(t0+i*300);out[i].open=c-0.1;out[i].close=c;
out[i].high=h;out[i].low=l;out[i].tick_volume=1;out[i].real_volume=0;out[i].spread=0;}}
void OnStart(){
// --- unit: failed scans leave out-params untouched (the M-7 contract)
MqlRates one[];ArrayResize(one,1);
one[0].time=1740960000;one[0].high=100;one[0].low=90;
double a=123.0,b=456.0;
Expect(!QSMC_Session::PriorDay(one,1,a,b)&&a==123.0&&b==456.0,
"n<2: false, out-params untouched");
MqlRates same[];ArrayResize(same,3);
for(int i=0;i<3;i++){same[i].time=(datetime)(1740960000+i*300);same[i].high=101;same[i].low=99;}
a=123.0;b=456.0;
Expect(!QSMC_Session::PriorDay(same,3,a,b)&&a==123.0&&b==456.0,
"no prior calendar day: false, out-params untouched");
// --- engine two-phase (day 1 only, then day 1 + day 2 with a PDH sweep)
MqlRates d1[];Day1(d1,30);
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
CQSMCEngine e;
Expect(e.Process(d1,30,p),"phase A processes day 1");
Expect(e.PriorDayHigh()==0.0&&e.PriorDayLow()==0.0,
"phase A: no prior day -> engine keeps 0 (no sentinels)");
bool ph=false;
for(int i=0;i<e.SignalCount();i++)
if(e.SignalAt(i).kind==QSMC_DETECT_PDH||e.SignalAt(i).kind==QSMC_DETECT_PDL)ph=true;
Expect(!ph,"phase A: no PDH/PDL signals");
QSMC_SessionLevels s1;
QSMC_Session::Build(d1,30,0,8,8,13,13,21,s1);
Expect(!s1.prior_day_ready,"phase A session: prior_day_ready false");
// day 2: quiet bars (highs stay below the day-1 high) + one PDH sweep
MqlRates all[];ArrayResize(all,36);
for(int i=0;i<30;i++)all[i]=d1[i];
datetime t2=(datetime)(1740960000+86400);
for(int i=0;i<5;i++){double c=100.5+0.1*i;
all[30+i].time=(datetime)(t2+i*300);all[30+i].open=c-0.1;all[30+i].close=c;
all[30+i].high=c+0.4;all[30+i].low=c-0.4;
all[30+i].tick_volume=1;all[30+i].real_volume=0;all[30+i].spread=0;}
// sweep: high 103 > pdh 102, close 101 < 102 -> rejection, BEAR
all[35].time=(datetime)(t2+5*300);all[35].open=100.9;all[35].close=101.0;
all[35].high=103.0;all[35].low=99.5;
all[35].tick_volume=1;all[35].real_volume=0;all[35].spread=0;
Expect(e.Process(all,36,p),"phase B processes day 2");
// independent oracle over the day-1 bars
double oh=0,ol=0;
for(int i=0;i<30;i++){oh=MathMax(oh,d1[i].high);
ol=(i==0?d1[i].low:MathMin(ol,d1[i].low));}
Expect(e.PriorDayHigh()==oh&&MathAbs(e.PriorDayLow()-ol)<1e-12,
"phase B: engine PDH/PDL = oracle day-1 range");
bool pdh_sig=false;bool bear_ok=false;
for(int i=0;i<e.SignalCount();i++){QSMC_Signal x=e.SignalAt(i);
if(x.kind==QSMC_DETECT_PDH){pdh_sig=true;if(x.direction==QSMC_BIAS_BEAR)bear_ok=true;}}
Expect(pdh_sig&&bear_ok,"phase B: BEAR PDH sweep signal registered");
Expect(e.LiquidityBias()==QSMC_BIAS_BEAR,"phase B: liquidity bias BEAR");
QSMC_SessionLevels s2;
QSMC_Session::Build(all,36,0,8,8,13,13,21,s2);
Expect(s2.prior_day_ready&&s2.pdh==oh,"phase B session: prior_day_ready + pdh oracle");
Print("Test_PriorDay complete");
}
