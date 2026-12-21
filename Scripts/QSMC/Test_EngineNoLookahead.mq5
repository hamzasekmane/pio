#include <QSMC/QSMC_SvpEngine.mqh>
// No-lookahead: after processing bar i, no observable state may reference a
// time beyond r[i], and a signal registered at bar i must still be DETECTED
// (creation candles never transition). Recipe mirrors the reference harness.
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
const int N=400;
MqlRates r[];ArrayResize(r,N);Fill(r,N);
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
CQSMCEngine e;
for(int i=1;i<=N;i++){
if(!e.Process(r,i,p)){PrintFormat("FAIL process stopped at bar %d",i);return;}
datetime t=r[i-1].time;
for(int k=0;k<e.SignalCount();k++){
QSMC_Signal s=e.SignalAt(k);
if(s.event_time>t||s.available_time>t){PrintFormat("FAIL signal %I64u future availability at bar %d",s.id,i);return;}
if(s.touch_time>t||s.confirmation_time>t||s.termination_time>t||s.last_update_time>t){PrintFormat("FAIL signal %I64u future transition at bar %d",s.id,i);return;}
if(s.available_time==t&&s.state!=QSMC_SIGNAL_DETECTED){PrintFormat("FAIL signal %I64u transitioned on creation bar",s.id);return;}
}
for(int k=0;k<e.ZoneCount();k++){
QSMC_Zone z=e.ZoneAt(k);
if(z.available_time>t||z.validation_time>t){PrintFormat("FAIL zone %I64u future-dated at bar %d",z.id,i);return;}
}
for(int k=0;k<e.LevelCount();k++){
QSMC_LiquidityLevel lv=e.LevelAt(k);
if(lv.available_time>t||lv.transition_time>t){PrintFormat("FAIL level %I64u future-dated at bar %d",lv.id,i);return;}
}
}
Print("PASS no future-dated state at any bar");
}
