#include <QSMC/QSMC_SvpEngine.mqh>
// Decision outputs (spec 7): NO CLEAR SETUP (pre-structure), WATCH with an
// exact pending event (ranging), BUY BIAS with all three evidence biases
// genuinely wired (rally). Bias output never implies entry readiness.
// Recipe mirrors tools/audit/qsmc_reference_harness.py::synth (verified there).
void Fill(MqlRates &r[],int n){
datetime t0=D'2025.03.03 00:00';
double price=2000.0;
for(int i=0;i<n;i++){
double step;
if(i<8)step=0.1;
else if(i<88){int dir=((i-8)/8)%2==0?1:-1;step=1.25*dir;}
else if(i==118)step=-4.0;
else if(i==119)step=6.0;
else step=2.0;
double o=price,c=price+step,h,l;
if(c>=o){h=c+0.20;l=o-0.15;}else{h=o+0.15;l=c-0.20;}
r[i].time=t0+i*300;
r[i].open=o;r[i].high=h;r[i].low=l;r[i].close=c;
r[i].tick_volume=100;r[i].real_volume=0;r[i].spread=1;
price=c;
}
}
void OnStart(){
MqlRates r[];ArrayResize(r,400);Fill(r,400);
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
// Case 1: five quiet bars - no swings, no zones, no signals.
CQSMCEngine a;
a.Process(r,5,p);
QSMC_DecisionState d=a.Decide();
if(d.output!=QSMC_DECISION_NO_CLEAR_SETUP||StringLen(d.reason)==0){PrintFormat("FAIL pre-structure must be NO CLEAR SETUP, got %d (%s)",(int)d.output,d.reason);return;}
Print("PASS pre-structure window -> NO_CLEAR_SETUP with reason");
// Case 2: pure ranging window (bars 0..87, before the rally) - structure
// levels stand unconsumed, so WATCH must name the exact pending event.
CQSMCEngine b;
b.Process(r,88,p);
d=b.Decide();
if(d.output!=QSMC_DECISION_WATCH||StringFind(d.reason,"waiting for")!=0){PrintFormat("FAIL ranging must WATCH, got %d (%s)",(int)d.output,d.reason);return;}
Print("PASS ranging series -> WATCH with exact pending event");
// Case 3: full rally - structure break plus zone and liquidity evidence.
CQSMCEngine c;
c.Process(r,400,p);
d=c.Decide();
if(d.output!=QSMC_DECISION_BUY_BIAS||d.bias!=QSMC_BIAS_BULL){PrintFormat("FAIL rally must BUY BIAS, got %d (%s)",(int)d.output,d.reason);return;}
Print("PASS rally series -> BUY_BIAS");
if(c.StructureBias()!=QSMC_BIAS_BULL||c.ZoneBias()!=QSMC_BIAS_BULL||c.LiquidityBias()!=QSMC_BIAS_BULL){Print("FAIL zone/liquidity biases not wired into the decision");return;}
Print("PASS structure+zone+liquidity biases all wired bull");
if(c.SignalCount()<=0||c.ZoneCount()<=0||c.LevelCount()<=0){Print("FAIL expected pipeline activity");return;}
Print("PASS nonzero pipeline activity (signals/zones/levels)");
}
