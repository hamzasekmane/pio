// Test_V170Evaluate (Phase 7): mirror of the EXECUTED Python scenario
// "V170 composite evaluate end-to-end (Phase 7)" in
// tools/audit/qsmc_reference_harness.py. The fixture is a 20-step staircase
// (one day, hours 8-9) chosen so every asserted value is hand-derivable from
// the MQL5 source formulas. MQL5 compilation is BLOCKED in this environment;
// mirror-verified only - never claimed as an executed MQL5 test.
#include <QSMC/QSMC_SvpV170.mqh>
void Expect(bool c,string l){if(c)Print("PASS ",l);else Print("FAIL ",l);}
void OnStart(){
MqlRates r[20];datetime t0=(datetime)1740960000;
for(int i=0;i<20;i++){
r[i].time=t0+8*3600+i*300;r[i].open=100+i;r[i].high=101+i;
r[i].low=99+i;r[i].close=100.5+i;r[i].tick_volume=10;
r[i].real_volume=0;r[i].spread=0;}
MqlRates peer[]; // empty -> composite zero-branch for SMT
QSMC_V170Snapshot s;
// Guard: n=19 < max(atr+2, 20)
MqlRates r19[19];ArrayCopy(r19,r,0,0,19);
Expect(!QSMC_V170::Evaluate(r19,peer,19,0,14,QSMC_BIAS_BULL,QSMC_BIAS_BULL,
QSMC_BIAS_NEUTRAL,s),"guard_n_19_invalid");
Expect(QSMC_V170::Evaluate(r,peer,20,0,14,QSMC_BIAS_BULL,QSMC_BIAS_BULL,
QSMC_BIAS_NEUTRAL,s)&&s.valid,"valid_snapshot");
// sessions: no prior day -> sentinels + flag; hours 8-9 -> london only
Expect(!s.sessions.prior_day_ready&&s.sessions.pdh==-DBL_MAX
&&s.sessions.pdl==DBL_MAX,"sessions_no_prior_day_sentinels");
Expect(s.sessions.london_ready&&s.sessions.london_high==120.0
&&s.sessions.london_low==99.0&&!s.sessions.asia_ready
&&!s.sessions.ny_ready,"sessions_london_only_high_low");
// regime: n=20 <= baseline 32 -> UNKNOWN, ratio 0
Expect(s.regime==QSMC_REGIME_UNKNOWN&&s.regime_ratio==0,"regime_unknown_small_n");
// auction: n == window -> guard; wyckoff: window 40 > n -> guard
Expect(s.auction==QSMC_AUCTION_UNKNOWN&&s.auction_range_atr==0,
"auction_guard_n_eq_window");
Expect(s.wyckoff.phase==QSMC_WYCKOFF_UNKNOWN&&s.wyckoff.range_position==0,
"wyckoff_guard_window_40");
// delta: sf = 2*(c-l)/rng - 1 = 0.5 -> +5/bar -> 100; body 0.5 > rng*0.2
// -> nothing absorbed -> score 0
Expect(s.delta.estimated_delta==100.0&&s.delta.cumulative_delta==100.0
&&s.delta.absorption_score==0&&s.delta.bars==20,"delta_staircase_values");
// smt: no peer -> zeroed fields
Expect(!s.smt.available&&!s.smt.bullish_divergence
&&!s.smt.bearish_divergence&&s.smt.event_time==0
&&s.smt.primary_change==0,"smt_no_peer_zeroed");
// hours: bars 0-11 -> hour 8, bars 12-19 -> hour 9
Expect(s.hours[8].samples==12&&s.hours[8].mean_range==2.0
&&s.hours[8].mean_tick_volume==10.0&&s.hours[9].samples==8
&&s.hours[9].mean_range==2.0&&s.hours[9].mean_tick_volume==10.0,
"hours_two_buckets");
// nodes: typ(i)=(300.5+3i)/3 -> bin1; poc = 99 + 1.5*21/32 = 99.984375
Expect(s.nodes.poc_bin==1&&MathAbs(s.nodes.poc-99.984375)<1e-12
&&s.nodes.hvn==s.nodes.poc&&s.nodes.lvn==s.nodes.poc,"nodes_poc_hvn_lvn");
Expect(s.volume_profile.valid&&MathAbs(s.volume_profile.poc-99.984375)<1e-12,
"profile_valid_same_poc");
// decision: 2*1+0+1+0 = 3 -> +1
Expect(s.decision==1,"decision_assembled");
Expect(!s.midnight.ready,"midnight_not_ready_single_day");
// context: last bar hour 9 in [7,10); avwap = sum(typ*10)/200 = 329/3
Expect(s.context.kill_zone&&s.context.server_hour==9
&&MathAbs(s.context.avwap-329.0/3.0)<1e-12,"context_killzone_hour9_avwap");
// features: single-bar return (119.5-118.5)/2 = 0.5; location 0.75;
// body 0.25; percentile = prior ranges <= current (all equal) = 1.0
Expect(MathAbs(s.features.return_atr-0.5)<1e-12
&&MathAbs(s.features.close_location-0.75)<1e-12
&&MathAbs(s.features.body_ratio-0.25)<1e-12
&&s.features.range_percentile==1.0,"features_staircase_values");
// confluence: NEUTRAL skipped in denominator -> (2+1)/(2+1) = 1.0
Expect(s.confluence.score==1.0&&s.confluence.bias==QSMC_BIAS_BULL
&&s.confluence.available==2&&s.confluence.aligned==2,"confluence_full_bull");
Expect(s.tree_bias==QSMC_BIAS_BULL,"tree_bull_score_3");
// strength: d = 0.5/3 -> 0.75*(1/6) + 0.25 = 0.375
Expect(MathAbs(s.strength-0.375)<1e-12,"strength_partial_0375");
Expect(s.narrative=="Bullish context; no confirmed expansion","narrative_exact");
// With an identical peer: SMT available, no divergence, equal changes
QSMC_V170Snapshot s2;
Expect(QSMC_V170::Evaluate(r,r,20,20,14,QSMC_BIAS_BULL,QSMC_BIAS_BULL,
QSMC_BIAS_NEUTRAL,s2)&&s2.smt.available&&!s2.smt.bullish_divergence
&&!s2.smt.bearish_divergence
&&s2.smt.primary_change==s2.smt.peer_change,"smt_peer_identical_no_divergence");
Print("Test_V170Evaluate complete");
}
