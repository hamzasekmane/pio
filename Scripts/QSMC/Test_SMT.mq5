// Test_SMT (Phase 5): spec-8 SMT peer divergence - mirror of the EXECUTED
// Python scenario "SMT peer divergence: spec-8 Compare guards" in
// tools/audit/qsmc_reference_harness.py. Expectations were verified by the
// Python reference harness before this file was written.
// MQL5 compilation is BLOCKED in this environment; mirror-verified only -
// never claimed as an executed MQL5 test.
#include <QSMC/QSMC_SvpSMT.mqh>
void Expect(bool c,string l){if(c)Print("PASS ",l);else Print("FAIL ",l);}
void FillCloses(MqlRates &a,const double &cl[],datetime t0){
int n=ArraySize(cl);ArrayResize(a,n);
for(int i=0;i<n;i++){double o=(i>0?cl[i-1]:cl[i]);a[i].time=(datetime)(t0+i*300);
a[i].open=o;a[i].close=cl[i];a[i].high=MathMax(o,cl[i])+0.1;a[i].low=MathMin(o,cl[i])-0.1;
a[i].tick_volume=1;a[i].real_volume=0;a[i].spread=0;}}
void OnStart(){
datetime t0=1740960000;
double prim_fall[]={100,102,104,106,108,110,108,106,104,102,100};
double peer_rise[]={100,101,102,103,104,105,106,107,108,109,110};
MqlRates P[],B[];
FillCloses(P,prim_fall,t0);FillCloses(B,peer_rise,t0);
QSMC_SMTResult s;
Expect(QSMC_SMT::Compare(P,B,5,s)&&s.available,"aligned peers -> available");
Expect(s.bullish_divergence&&!s.bearish_divergence,"primary down / peer up -> bullish divergence");
Expect(MathAbs(s.primary_change-(100.0/110.0-1.0))<1e-12,"primary_change exact");
Expect(MathAbs(s.peer_change-(110.0/105.0-1.0))<1e-12,"peer_change exact");
Expect(s.event_time==P[ArraySize(P)-1].time,"event_time = primary last bar");
// roles swapped -> bearish
Expect(QSMC_SMT::Compare(B,P,5,s)&&s.bearish_divergence&&!s.bullish_divergence,
"primary up / peer down -> bearish divergence");
// unavailability guards (all mirror the python scenario)
MqlRates none[];ArrayResize(none,0);
Expect(!QSMC_SMT::Compare(P,none,5,s)&&!s.available,"no peer -> unavailable");
MqlRates shifted[];ArrayResize(shifted,ArraySize(B));
// shift a full day: a +300 shift would still overlap the window and
// legitimately align at another index (that is not a mismatch).
for(int i=0;i<ArraySize(B);i++){shifted[i]=B[i];shifted[i].time=B[i].time+86400;}
Expect(!QSMC_SMT::Compare(P,shifted,5,s)&&!s.available,"timestamp mismatch -> unavailable");
MqlRates shortp[];ArrayResize(shortp,4);for(int i=0;i<4;i++)shortp[i]=B[i];
Expect(!QSMC_SMT::Compare(P,shortp,5,s)&&!s.available,"peer shorter than lookback -> unavailable");
MqlRates shortprim[];ArrayResize(shortprim,5);for(int i=0;i<5;i++)shortprim[i]=P[i];
Expect(!QSMC_SMT::Compare(shortprim,B,5,s)&&!s.available,"primary <= lookback -> unavailable");
double withzero[]={100,102,104,106,108,0,108,106,104,102,100};
MqlRates Z[];FillCloses(Z,withzero,t0);
Expect(!QSMC_SMT::Compare(Z,B,5,s)&&!s.available,"zero anchor close -> unavailable");
Print("Test_SMT complete");
}
