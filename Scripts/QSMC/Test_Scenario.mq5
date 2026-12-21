// Test_Scenario (Phase 3, M-2): spec-6 scenario engine - a declarative
// bar-list scenario replayed through QSMC_Scenario::Run with expectations
// verified against the Python reference harness (scen_scenario_engine).
// Expectation values (python scenario_run on synth(130), closed=s+1):
//   step4  -> act=0 dec=NO_CLEAR(0) ev=0
//   step15 -> act=7  dec=WATCH(1)   bounds 4..12
//   step60 -> act=10 dec=WATCH(1)   bounds 8..14
//   step94 -> act=11 dec=BUY(2)     ev=CHOCH(2)
//   step119-> act=23 dec=BUY(2)     ev=CHOCH(2)  (exact, truncation probe)
//   step129-> act=23 dec=BUY(2)     ev=CHOCH(2)
// Truncation invariant: the exact step-119 expectation must also pass when
// only steps[0..119] are supplied - future bars cannot change the past.
// MQL5 compilation is BLOCKED in this environment; this file is
// mirror-verified only (never claimed as an executed MQL5 test).
#include <QSMC/QSMC_SvpScenario.mqh>
void Expect(bool cond,string label){if(cond)Print("PASS ",label);else Print("FAIL ",label);}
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
void ToSteps(const MqlRates &r[],const int n,QSMC_ScenarioStep &steps[]){
ArrayResize(steps,n);
for(int i=0;i<n;i++){steps[i].time=r[i].time;steps[i].o=r[i].open;steps[i].h=r[i].high;steps[i].l=r[i].low;steps[i].c=r[i].close;}}
void SetExp(QSMC_ScenarioExpectation &e,int step,int mn,int mx,int dec,int ev,string label){
e.step=step;e.min_active=mn;e.max_active=mx;e.decision=dec;e.last_event=ev;e.label=label;}
void OnStart(){
MqlRates r[];FillSynth(r,130);
QSMC_ScenarioStep steps[];ToSteps(r,130,steps);
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
// 1) lifecycle expectations (python-verified bounds)
QSMC_ScenarioExpectation exps[5];
SetExp(exps[0],4,0,0,0,-1,"quiet_open");
SetExp(exps[1],15,4,12,1,-1,"early_signals_watch");
SetExp(exps[2],60,8,14,1,-1,"mid_lifecycle");
SetExp(exps[3],94,8,-1,2,2,"choch_buy");
SetExp(exps[4],129,20,-1,2,2,"end_state");
QSMC_ScenarioResult res;
Expect(QSMC_Scenario::Run(steps,130,exps,5,p,res),"scenario_run executes");
Expect(res.failed==0&&res.passed==5,"lifecycle: 5/5 expectations pass");
if(res.failed>0)Print("first_failure: ",res.first_failure);
// 2) no-lookahead truncation: exact step-119 state must be reproducible
// from steps[0..119] alone (future bars cannot change the past).
QSMC_ScenarioExpectation tight[1];
SetExp(tight[0],119,23,23,2,2,"trunc_exact_119");
QSMC_ScenarioResult rf,rt;
Expect(QSMC_Scenario::Run(steps,130,tight,1,p,rf),"tight run on full steps");
Expect(rf.failed==0,"tight full: act=23 dec=BUY ev=CHOCH");
QSMC_ScenarioStep prefix[];
ArrayResize(prefix,120);
for(int i=0;i<120;i++)prefix[i]=steps[i];
Expect(QSMC_Scenario::Run(prefix,120,tight,1,p,rt),"tight run on truncated steps[0..119]");
Expect(rt.failed==0,"truncation: future bars do not change the past");
if(rt.failed>0)Print("trunc first_failure: ",rt.first_failure);
// 3) out-of-range expectation must FAIL (not silently pass)
QSMC_ScenarioExpectation bogus[1];
SetExp(bogus[0],999,0,0,0,-1,"out_of_range");
QSMC_ScenarioResult rb;
QSMC_Scenario::Run(steps,130,bogus,1,p,rb);
Expect(rb.failed==1,"out-of-range expectation is reported as failed");
Print("Test_Scenario complete");
}
