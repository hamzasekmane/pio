// Test_DayBoundary (Phase 9, audit L-4): server-day boundary under a
// fractional-hour server offset flavour. Mirror of the EXECUTED Python
// scenario "Server-day boundary under fractional offset (L-4, Phase 9)" in
// tools/audit/qsmc_reference_harness.py - every expectation hand-computed
// from QSMC_Math::DayStart semantics. MQL5 compilation is BLOCKED in this
// environment; mirror-verified only - never claimed as an executed MQL5 test.
#include <QSMC/QSMC_Math.mqh>
#include <QSMC/QSMC_SvpSession.mqh>
#include <QSMC/QSMC_SvpMO.mqh>
#include <QSMC/QSMC_SvpCtx.mqh>
void Expect(bool c,string l){if(c)Print("PASS ",l);else Print("FAIL ",l);}
void OnStart(){
datetime D=(datetime)1740960000; // server midnight in the server clock
// DayStart helper: any whole- or fractional-hour server offset works because
// the input clock IS the server clock (never pass TimeGMT/TimeLocal here)
Expect(QSMC_Math::DayStart(D+86400+600)==D+86400,"helper_day_start");
MqlDateTime dt;TimeToStruct(D+86400+19980,dt);
Expect(dt.hour==5,"helper_server_hour");
// Fixture: day1 23:50 (high 112, low 99); day2 00:10 (high 115), 05:28, 05:33.
// A UTC-aligned boundary (split at %86400==19800 for +5:30) would group the
// day2 00:10 bar with day1 and produce pdh=115; the server boundary keeps 112.
// pdh=113 requires the 10:00 and 23:50 bars of the SAME server day to
// group - a 12h or UTC-aligned boundary splits them (112 / misgrouped).
MqlRates r[5];
r[0].time=D+36000;r[0].open=100;r[0].high=113;r[0].low=98;r[0].close=101;
r[1].time=D+85800;r[1].open=100;r[1].high=112;r[1].low=99;r[1].close=100;
r[2].time=D+86400+600;r[2].open=102;r[2].high=115;r[2].low=101;r[2].close=104;
r[3].time=D+86400+19680;r[3].open=104;r[3].high=106;r[3].low=103;r[3].close=105;
r[4].time=D+86400+19980;r[4].open=105;r[4].high=107;r[4].low=104;r[4].close=106;
for(int i=0;i<5;i++){r[i].tick_volume=10;r[i].real_volume=0;r[i].spread=0;}
QSMC_SessionLevels s;
QSMC_Session::Build(r,5,0,8,8,13,13,21,s);
Expect(s.prior_day_ready&&s.pdh==113.0&&s.pdl==98.0,"pdh_pdl_server_boundary");
Expect(s.asia_ready&&s.asia_high==115.0&&s.asia_low==101.0
&&!s.london_ready&&!s.ny_ready,"session_asia_only");
QSMC_MOResult m;
Expect(QSMC_MO::Get(r,5,m)&&m.midnight_time==D+86400+600
&&m.midnight_open==102.0&&m.distance==4.0,"mo_server_midnight");
QSMC_ContextResult c;
Expect(QSMC_Context::Evaluate(r,5,QSMC_Math::DayStart(r[4].time),7,10,c)
&&c.server_hour==5&&!c.kill_zone&&MathAbs(c.avwap-317.0/3.0)<1e-12,
"context_avwap_excludes_yesterday");
Print("Test_DayBoundary complete");
}
