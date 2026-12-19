#include <QSMC/QSMC_SignalRegistry.mqh>
void B(MqlRates &x,datetime t,double h,double l,double c){x.time=t;x.high=h;x.low=l;x.close=c;}
void OnStart(){
// Bullish single-bar tap-and-reject: approach from a distance, one tap bar, bounce, then confirmation.
CQSMCSignalRegistry q;q.Register(QSMC_BIAS_BULL,90,100,10,8,1000,0);
MqlRates x,p;B(p,40,10,9,9.5);
B(x,160,11,10.5,12);q.Update(x,p,1,0.2);
if(q.Get(0).state!=QSMC_SIGNAL_WATCHING)Print("FAIL far first update must watch");
B(x,220,10.3,9.7,10.1);q.Update(x,p,1,0.2);
if(q.Get(0).state!=QSMC_SIGNAL_ZONE_TOUCHED||q.Get(0).touch_time!=220)Print("FAIL single-bar tap must reach zone touched");
B(x,280,11,10.4,10.9);q.Update(x,p,1,0.2);
if(q.Get(0).state!=QSMC_SIGNAL_WAITING_CONFIRMATION)Print("FAIL waiting after touch");
B(p,280,11,10.4,10.9);
B(x,340,11.6,10.8,11.5);q.Update(x,p,1,0.2);
if(q.Get(0).state!=QSMC_SIGNAL_CONFIRMED||q.Get(0).confirmation_time!=340)Print("FAIL tap-and-reject confirmation");
else Print("PASS stranded-tap lifecycle reaches confirmation");
// Bearish mirror: level 10, price far below, single upward tap closing at/below level.
CQSMCSignalRegistry b;b.Register(QSMC_BIAS_BEAR,90,100,10,12,1000,0);
B(x,160,9,8,8);b.Update(x,p,1,0.2);
if(b.Get(0).state!=QSMC_SIGNAL_WATCHING)Print("FAIL bear far first update must watch");
B(x,220,10.3,9.7,9.9);b.Update(x,p,1,0.2);
if(b.Get(0).state!=QSMC_SIGNAL_ZONE_TOUCHED||b.Get(0).touch_time!=220)Print("FAIL bear single-bar tap");
else Print("PASS bearish single-bar tap");
// Wick-only pierce (close never at/beyond level) must not count as a touch.
CQSMCSignalRegistry w;w.Register(QSMC_BIAS_BULL,90,100,10,8,1000,0);
B(x,160,10.1,9.6,9.7);w.Update(x,p,1,0.2);
if(w.Get(0).state!=QSMC_SIGNAL_APPROACHING)Print("FAIL wick-only pierce should approach, not watch");
B(x,220,10,9.4,9.5);w.Update(x,p,1,0.2);
if(w.Get(0).state==QSMC_SIGNAL_ZONE_TOUCHED)Print("FAIL wick-only pierce must not touch");
else Print("PASS wick-only pierce stays pre-touch");
}
