#include <QSMC/QSMC_SvpEngine.mqh>
// Deterministic replay: identical bars must yield identical state whether
// processed in one batch, in 10-bar chunks, or after a full reset+reprocess.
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
string Snap(CQSMCEngine &e){
string s="S"+IntegerToString((int)e.StructureBias())+"Z"+IntegerToString((int)e.ZoneBias())+"L"+IntegerToString((int)e.LiquidityBias());
s=s+"|N"+IntegerToString(e.SignalCount());
for(int i=0;i<e.SignalCount();i++){
QSMC_Signal x=e.SignalAt(i);
s=s+"|"+(string)x.id+":"+IntegerToString((int)x.state)+":"+DoubleToString(x.level,8)+":"+(string)x.event_time+":"+(string)x.available_time+":"+(string)x.touch_time+":"+(string)x.confirmation_time+":"+(string)x.termination_time+":"+IntegerToString((int)x.kind)+":"+(string)x.watching_time+":"+(string)x.approaching_time+":"+(string)x.waiting_time;
}
s=s+"|Z"+IntegerToString(e.ZoneCount());
for(int i=0;i<e.ZoneCount();i++){
QSMC_Zone z=e.ZoneAt(i);
s=s+"|"+(string)z.id+":"+IntegerToString((int)z.kind)+":"+IntegerToString((int)z.state)+":"+IntegerToString((int)z.direction)+":"+DoubleToString(z.low,8)+":"+DoubleToString(z.high,8)+":"+(string)z.event_time+":"+(string)z.available_time+":"+(string)z.validation_time+":"+IntegerToString(z.touch_count)+":"+(string)z.first_touch_time+":"+(string)z.mitigated_time+":"+(string)z.invalidated_time+":"+(string)z.expired_time+":"+(string)z.expiry_time;
}
s=s+"|L"+IntegerToString(e.LevelCount());
for(int i=0;i<e.LevelCount();i++){
QSMC_LiquidityLevel lv=e.LevelAt(i);
s=s+"|"+(string)lv.id+":"+DoubleToString(lv.price,8)+":"+IntegerToString((int)lv.state)+":"+(string)lv.event_time+":"+(string)lv.available_time+":"+(string)lv.transition_time;
}
QSMC_DecisionState d=e.Decide();
s=s+"|D"+IntegerToString((int)d.output)+":"+d.reason;
return s;
}
void OnStart(){
const int N=400;
MqlRates r[];ArrayResize(r,N);Fill(r,N);
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
CQSMCEngine a;
if(!a.Process(r,N,p)){Print("FAIL batch produced nothing");return;}
string sa=Snap(a);
CQSMCEngine b;
for(int end=10;end<=N;end+=10)b.Process(r,end,p);
if(sa!=Snap(b)){Print("FAIL batch vs chunked incremental differ");return;}
Print("PASS batch == chunked incremental (identical state)");
CQSMCEngine c;
c.Process(r,N,p);
CQSMCEngine d;
d.Reset();
d.Process(r,N,p);
if(sa!=Snap(c)||sa!=Snap(d)){Print("FAIL reprocess differ");return;}
Print("PASS reprocess (fresh and reset) identical");
QSMC_DecisionState da=a.Decide(),db=b.Decide();
if(da.output!=db.output||da.score!=db.score||da.reason!=db.reason){Print("FAIL decision not deterministic");return;}
Print("PASS decision deterministic across runs");
}
