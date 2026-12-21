#property script_show_inputs
#include <QSMC/QSMC_SignalRegistry.mqh>
// Native counterpart. Compilation/execution in MetaTrader is still required.
void RawBar(MqlRates &b,datetime t,double price){ZeroMemory(b);b.time=t;b.open=price;b.high=price+1;b.low=price-1;b.close=price;b.tick_volume=1;}
void OnStart(){
CQSMCSignalRegistry q;
if(q.Register(QSMC_BIAS_BULL,90,100,10,5,1000,30)!=1)Print("FAIL valid registration");
if(q.Register(QSMC_BIAS_BULL,90,100,10,5,1000,30)!=1||q.Count()!=1)Print("FAIL idempotent identity");
if(q.Register((QSMC_Bias)2,90,100,10,5,1000,30)!=0||q.Count()!=1)Print("FAIL invalid direction atomicity");
if(q.Register(QSMC_BIAS_BULL,90,100,10,5,1000,30,QSMC_DETECT_FVG,20,21)!=0)Print("FAIL invalid zone");
MqlRates b,p;RawBar(b,300,10);RawBar(p,200,10);b.tick_volume=-1;
q.Update(b,p,1,.1);
if(q.Get(0).last_update_time!=100||q.Get(0).state!=QSMC_SIGNAL_DETECTED)Print("FAIL rejected update mutated state");
b.tick_volume=1;q.Update(b,p,1,.1);
if(q.Get(0).last_update_time!=300||q.Get(0).state!=QSMC_SIGNAL_ZONE_TOUCHED)Print("FAIL corrected same-time retry");
q.Update(b,p,1,.1);
if(q.Get(0).state!=QSMC_SIGNAL_ZONE_TOUCHED)Print("FAIL duplicate transition");
if(q.Register(QSMC_BIAS_BULL,90,200,11,5,1000,30)!=0||q.Count()!=1)Print("FAIL stale registration");
if(q.Register(QSMC_BIAS_BULL,200,300,11,5,1000,30)!=2)Print("FAIL current-time registration");
q.Clear();if(q.Count()!=0||q.Register(QSMC_BIAS_BEAR,90,100,10,15,1000,5)!=1)Print("FAIL reset evaluation clock");
// Invalid IEEE payload created via an established MathSqrt domain error.
double invalid=MathSqrt(-1.0);
if(MathIsValidNumber(invalid))Print("FAIL non-finite fixture");
else if(q.Register(QSMC_BIAS_BEAR,90,100,invalid,15,1000,5)!=0||q.Count()!=1)Print("FAIL non-finite registration");
Print("Registry raw safety checks finished; inspect every FAIL above.");
}
