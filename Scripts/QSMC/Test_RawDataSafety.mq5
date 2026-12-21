// Native boundary smoke counterpart. Native compile/run UNVERIFIED.
#include <QSMC/QSMC_Analysis.mqh>
void OnStart(){
MqlRates rates[];ArrayResize(rates,40);
for(int i=0;i<40;i++){rates[i].time=300*(i+1);rates[i].open=10;rates[i].high=11;rates[i].low=9;rates[i].close=10;rates[i].tick_volume=1;rates[i].real_volume=0;rates[i].spread=0;}
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);CQSMCEngine engine;
rates[10].high=8;
Print(!engine.Process(rates,40,p)&&engine.SignalCount()==0?"PASS malformed OHLC rejected":"FAIL malformed OHLC rejected");
rates[10].high=11;rates[10].time=rates[9].time;
Print(!engine.Process(rates,40,p)?"PASS duplicate timestamp rejected":"FAIL duplicate timestamp rejected");
double atr=123;
Print(!QSMC_Math::ATR_SMA(rates,39,14,atr)&&atr==0?"PASS ATR bounds rejected":"FAIL ATR bounds rejected");
}
