#include <QSMC/QSMC_SvpSession.mqh>
void OnStart(){
// Prior day 2025.01.06 (highs/lows), current day 2025.01.07 with Asia and London bars.
MqlRates r[];ArrayResize(r,6);
r[0].time=D'2025.01.06 10:00';r[0].high=2650;r[0].low=2620;
r[1].time=D'2025.01.06 15:00';r[1].high=2680;r[1].low=2640;
r[2].time=D'2025.01.06 20:00';r[2].high=2660;r[2].low=2600;
r[3].time=D'2025.01.07 02:00';r[3].high=2655;r[3].low=2645;
r[4].time=D'2025.01.07 05:00';r[4].high=2670;r[4].low=2640;
r[5].time=D'2025.01.07 09:00';r[5].high=2690;r[5].low=2665;
QSMC_SessionLevels s;
if(!QSMC_Session::Build(r,6,0,8,8,13,13,21,s)){Print("FAIL session build");return;}
if(!s.prior_day_ready||MathAbs(s.pdh-2680)>1e-9)PrintFormat("FAIL pdh expected 2680 got %f",s.pdh);
else Print("PASS prior day high");
if(MathAbs(s.pdl-2600)>1e-9)PrintFormat("FAIL pdl expected 2600 got %f (zero-init bug)",s.pdl);
else Print("PASS prior day low is not zero");
if(!s.asia_ready||MathAbs(s.asia_high-2670)>1e-9||MathAbs(s.asia_low-2640)>1e-9)Print("FAIL asia session levels");
else Print("PASS asia session levels");
if(!s.london_ready||MathAbs(s.london_high-2690)>1e-9||MathAbs(s.london_low-2665)>1e-9)Print("FAIL london session levels");
else Print("PASS london session levels");
}
