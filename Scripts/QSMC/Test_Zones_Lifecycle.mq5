#include <QSMC/QSMC_SvpZones.mqh>
void OnStart(){
// Bullish FVG: bars t=100 (h=10,l=8), t=200, t=300 (l=11) -> zone [10,11], invalidation 8, available 300.
MqlRates r[];ArrayResize(r,3);
r[0].time=100;r[0].high=10;r[0].low=8;
r[1].time=200;r[1].high=12;r[1].low=9;
r[2].time=300;r[2].high=13;r[2].low=11;
QSMC_Zone z;
if(!QSMC_Zones::DetectFVG(r,2,z)||z.available_time!=300){Print("FAIL causal FVG detect");return;}
CQSMCZones book;
if(!book.Add(z.kind,z.direction,z.event_time,z.available_time,z.low,z.high,z.invalidation)){Print("FAIL add");return;}
MqlRates b;
// Creation bar must not transition its own zone.
b.time=300;b.high=13;b.low=11;b.close=12.5;
book.Update(b);
if(book.Get(0).state!=QSMC_ZONE_ACTIVE)Print("FAIL creation bar must not touch its own zone");
else Print("PASS creation bar does not touch its own zone");
// First later overlapping bar touches.
b.time=400;b.high=11.5;b.low=10.5;b.close=11;
book.Update(b);
if(book.Get(0).state!=QSMC_ZONE_TOUCHED||book.Get(0).validation_time!=400)Print("FAIL first later overlap touches");
else Print("PASS first later overlap touches");
// Second overlapping bar mitigates.
b.time=500;b.high=12;b.low=10.8;b.close=11.5;
book.Update(b);
if(book.Get(0).state!=QSMC_ZONE_MITIGATED)Print("FAIL second overlap mitigates");
else Print("PASS second overlap mitigates");
// Close beyond invalidation wins over same-bar overlap.
CQSMCZones inv;
inv.Add(QSMC_ZONE_FVG,QSMC_BIAS_BULL,100,100,10,11,8);
b.time=200;b.high=12;b.low=7;b.close=7.5;
inv.Update(b);
if(inv.Get(0).state!=QSMC_ZONE_INVALID)Print("FAIL invalidation priority");
else Print("PASS invalidation has priority over touch");
}
