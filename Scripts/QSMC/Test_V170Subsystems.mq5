// Test_V170Subsystems (Phase 6): mirror of the EXECUTED Python scenario
// "V170 subsystems: auction/wyckoff/delta/nodes/profile/tree" in
// tools/audit/qsmc_reference_harness.py. Every expectation is hand-computed
// from the MQL5 source formulas and verified by the Python harness before
// this file was written.
// MQL5 compilation is BLOCKED in this environment; mirror-verified only -
// never claimed as an executed MQL5 test.
#include <QSMC/QSMC_SvpAuction.mqh>
#include <QSMC/QSMC_SvpWyckoff.mqh>
#include <QSMC/QSMC_SvpDelta.mqh>
#include <QSMC/QSMC_SvpTimeCycles.mqh>
#include <QSMC/QSMC_SvpNodes.mqh>
#include <QSMC/QSMC_SvpMO.mqh>
#include <QSMC/QSMC_SvpCtx.mqh>
#include <QSMC/QSMC_SvpSmcX.mqh>
#include <QSMC/QSMC_SvpConfluence.mqh>
#include <QSMC/QSMC_SvpNarrative.mqh>
#include <QSMC/QSMC_SvpFund.mqh>
#include <QSMC/QSMC_SvpStrong.mqh>
#include <QSMC/QSMC_SvpVolumeProfile.mqh>
#include <QSMC/QSMC_SvpTree.mqh>
void Expect(bool c,string l){if(c)Print("PASS ",l);else Print("FAIL ",l);}
void Bar_(MqlRates &b,double o,double h,double l,double c,long tv){
b.time=0;b.open=o;b.high=h;b.low=l;b.close=c;b.tick_volume=tv;
b.real_volume=0;b.spread=0;}
void OnStart(){
// ---- Auction: window=4 over bars 2..5; TR=2.5 each; hi/lo (bars 2..4)
// =105/100.5 -> range_atr=4.5/2.5=1.8
MqlRates up[6];
double uo[6]={100,100,101,102,103,104},uh[6]={101,102,103,104,105,106};
double ul[6]={99,99.5,100.5,101.5,102.5,103.5},uc[6]={100,101,102,103,104,105};
for(int i=0;i<6;i++)Bar_(up[i],uo[i],uh[i],ul[i],uc[i],1);
double ra=0;
QSMC_AuctionState st=QSMC_Auction::Classify(up,6,4,1.5,ra);
Expect(st==QSMC_AUCTION_UNKNOWN&&MathAbs(ra-1.8)<1e-12,"auction_unknown_over_range");
st=QSMC_Auction::Classify(up,6,4,2.0,ra);
Expect(st==QSMC_AUCTION_BALANCE&&MathAbs(ra-1.8)<1e-12,"auction_balance_within_max");
MqlRates up2[6];for(int i=0;i<6;i++)up2[i]=up[i];
Bar_(up2[5],104,107,103.5,106,1); // TR5=3.5 -> mean=2.75; close 106 > hi 105
st=QSMC_Auction::Classify(up2,6,4,1.5,ra);
Expect(st==QSMC_AUCTION_IMBALANCE_UP&&MathAbs(ra-4.5/2.75)<1e-12,"auction_imbalance_up");
MqlRates dn[6];
double do_[6]={100,100,99,98,97,96},dh[6]={101,101,100,99,98,97};
double dl[6]={99,98.5,97.5,96.5,95.5,94.5},dc[6]={100,99,98,97,96,95};
for(int i=0;i<6;i++)Bar_(dn[i],do_[i],dh[i],dl[i],dc[i],1);
st=QSMC_Auction::Classify(dn,6,4,1.5,ra);
Expect(st==QSMC_AUCTION_IMBALANCE_DOWN&&MathAbs(ra-1.8)<1e-12,"auction_imbalance_down");
ra=99;st=QSMC_Auction::Classify(up,4,4,1.5,ra);
Expect(st==QSMC_AUCTION_UNKNOWN&&ra==0,"auction_guard_n_le_window");

// ---- Wyckoff: window=6 over bars 1..5 -> hi=110 (bar3), lo=100, span=10
MqlRates wkb[6];
double wo[6]={100,100.5,101,102,103,103.5},wh[6]={101,102,103,110,104,105};
double wl[6]={99,100,100.5,101.5,102.5,103},wc[6]={100.5,101,102,103,103.5,104};
for(int i=0;i<6;i++)Bar_(wkb[i],wo[i],wh[i],wl[i],wc[i],1);
MqlRates wk[7];for(int i=0;i<6;i++)wk[i]=wkb[i];
QSMC_WyckoffResult w;
Bar_(wk[6],104.5,104.5,99.4,100.4,1); // spring: low<99.5, close>100
Expect(QSMC_Wyckoff::Detect(wk,7,6,0.5,w)&&w.phase==QSMC_WYCKOFF_C
&&w.accumulation_bias&&MathAbs(w.range_position-0.04)<1e-12,"wyckoff_spring_C_accum");
Bar_(wk[6],104,110.6,104,109.6,1);    // upthrust: high>110.5, close<110
Expect(QSMC_Wyckoff::Detect(wk,7,6,0.5,w)&&w.phase==QSMC_WYCKOFF_C
&&w.distribution_bias,"wyckoff_upthrust_C_dist");
Bar_(wk[6],110,112,110,111,1);        // close > hi
Expect(QSMC_Wyckoff::Detect(wk,7,6,0.5,w)&&w.phase==QSMC_WYCKOFF_D
&&w.accumulation_bias&&MathAbs(w.range_position-1.1)<1e-12,"wyckoff_up_D_accum");
Bar_(wk[6],98,100,98,99,1);           // close < lo
Expect(QSMC_Wyckoff::Detect(wk,7,6,0.5,w)&&w.phase==QSMC_WYCKOFF_D
&&w.distribution_bias,"wyckoff_down_D_dist");
Bar_(wk[6],107,109,107,108,1);        // rp=0.8
Expect(QSMC_Wyckoff::Detect(wk,7,6,0.5,w)&&w.phase==QSMC_WYCKOFF_B
&&w.distribution_bias&&MathAbs(w.range_position-0.8)<1e-12,"wyckoff_high_range_B_dist");
Bar_(wk[6],100,102,100,101,1);        // rp=0.1
Expect(QSMC_Wyckoff::Detect(wk,7,6,0.5,w)&&w.phase==QSMC_WYCKOFF_B
&&w.accumulation_bias,"wyckoff_low_range_B_accum");
Bar_(wk[6],103,105,103,104,1);        // rp=0.4 -> A
Expect(QSMC_Wyckoff::Detect(wk,7,6,0.5,w)&&w.phase==QSMC_WYCKOFF_A,"wyckoff_mid_range_A");
MqlRates wkg[6];for(int i=0;i<6;i++)Bar_(wkg[i],1,1,1,1,1);
Expect(!QSMC_Wyckoff::Detect(wkg,6,6,0.5,w),"wyckoff_guard");

// ---- Delta: sf=0/+1/-1, tv=100/50/80 -> est=-30, absorbed=100/230
MqlRates db[4];
Bar_(db[0],101,102,100,101,100);Bar_(db[1],102,104,100,104,50);
Bar_(db[2],102,103,101,101,80);Bar_(db[3],101.5,101.5,101.5,101.5,7);
QSMC_DeltaResult d;
Expect(QSMC_Delta::Estimate(db,0,3,d)&&d.estimated_delta==-30
&&d.cumulative_delta==-30&&MathAbs(d.absorption_score-100.0/230.0)<1e-12
&&d.bars==3,"delta_exact_values");
// zero-range bar continues BEFORE total +=: contributes nothing at all,
// score stays 100/230 (only the bar count changes to 4)
Expect(QSMC_Delta::Estimate(db,0,4,d)&&d.estimated_delta==-30
&&MathAbs(d.absorption_score-100.0/230.0)<1e-12&&d.bars==4,
"delta_zero_range_bar_skipped");
Expect(!QSMC_Delta::Estimate(db,2,3,d),"delta_guard_bounds");

// ---- TimeCycles: hours 1 (2 bars: ranges 4+2, tv 10+30) and 5 (6, 50)
MqlRates tcv[3];
Bar_(tcv[0],100,102,98,100,10);tcv[0].time=(datetime)(1740960000+3600);
Bar_(tcv[1],100,101,99,100,30);tcv[1].time=(datetime)(1740960000+3900);
Bar_(tcv[2],100,104,98,102,50);tcv[2].time=(datetime)(1740960000+5*3600);
QSMC_TimeBucket buckets[24];
QSMC_TimeCycles::Build(tcv,3,buckets);
QSMC_TimeBucket got;
Expect(buckets[1].samples==2&&buckets[1].mean_range==3.0
&&buckets[1].mean_tick_volume==20.0&&buckets[5].samples==1
&&buckets[5].mean_range==6.0&&buckets[5].mean_tick_volume==50.0,
"timecycles_hour_means");
Expect(!QSMC_TimeCycles::Get(buckets,2,got)&&QSMC_TimeCycles::Get(buckets,1,got)
&&!QSMC_TimeCycles::Get(buckets,24,got),"timecycles_empty_hour");

// ---- Nodes: typical price 100 in all bars; lo=97 hi=103 bins=4 -> bin 2,
// poc = 97+2.5*1.5 = 100.75; only bin 2 non-empty -> hvn==lvn==poc
MqlRates nb[3];
Bar_(nb[0],100,101,99,100,10);Bar_(nb[1],100,102,98,100,10);
Bar_(nb[2],100,103,97,100,10);
QSMC_NodeResult nd;
Expect(QSMC_Nodes::Build(nb,3,4,nd)&&nd.poc_bin==2
&&MathAbs(nd.poc-100.75)<1e-12&&nd.hvn==nd.poc&&nd.lvn==nd.poc,
"nodes_single_bin_exact");
Expect(!QSMC_Nodes::Build(nb,3,1,nd),"nodes_guard");
// Phase 8 hardening: distinct bin masses so hvn != lvn is observable
// typs 100/100/101, lo=99 hi=103 bins=4 -> bin1=20, bin2=10 ->
// poc = hvn = 100.5, lvn = 101.5
MqlRates db2[3];
Bar_(db2[0],100,101,99,100,10);Bar_(db2[1],100,101,99,100,10);
Bar_(db2[2],100,103,100,100,10);
Expect(QSMC_Nodes::Build(db2,3,4,nd)&&nd.poc_bin==1
&&MathAbs(nd.poc-100.5)<1e-12&&nd.hvn==nd.poc
&&MathAbs(nd.lvn-101.5)<1e-12&&nd.hvn!=nd.lvn,"nodes_hvn_lvn_diverge");
// Phase 11: clamp edge - flat top bar typ == hi maps to bin `bins` pre-clamp
MqlRates cb[2];
Bar_(cb[0],100,101,99,100,10);Bar_(cb[1],103,103,103,103,30);
Expect(QSMC_Nodes::Build(cb,2,4,nd)&&nd.poc_bin==3
&&MathAbs(nd.poc-102.5)<1e-12,"nodes_clamp_at_high");

// ---- MO: single day -> not ready; day2 first open 999 -> ready
MqlRates sd[5];
for(int i=0;i<5;i++){Bar_(sd[i],100,101,99,100,1);sd[i].time=(datetime)(1740960000+i*300);}
QSMC_MOResult m;
Expect(!QSMC_MO::Get(sd,5,m)&&!m.ready,"mo_not_ready_single_day");
MqlRates td[7];for(int i=0;i<5;i++)td[i]=sd[i];
Bar_(td[5],1000,1001,998,999,1);td[5].time=(datetime)(1740960000+86400);
Bar_(td[6],1000,1003,1001,1002,1);td[6].time=(datetime)(1740960000+86400+300);
Expect(QSMC_MO::Get(td,7,m)&&m.midnight_open==999.0
&&m.midnight_time==(datetime)(1740960000+86400)&&m.distance==3.0,
"mo_midnight_open_two_day");

// ---- Context: avwap=(100*10+102*30)/40=101.5; hour 3 in [2,4)
MqlRates cx[2];
Bar_(cx[0],100,101,99,100,10);cx[0].time=(datetime)(1740960000+2*3600);
Bar_(cx[1],100,103,101,102,30);cx[1].time=(datetime)(1740960000+3*3600);
QSMC_ContextResult c;
Expect(QSMC_Context::Evaluate(cx,2,cx[0].time,2,4,c)&&c.kill_zone
&&c.server_hour==3&&c.avwap_ready&&MathAbs(c.avwap-101.5)<1e-12,
"context_avwap_and_killzone");
Expect(QSMC_Context::Evaluate(cx,2,cx[0].time,5,12,c)&&!c.kill_zone,
"context_outside_window");
Expect(!QSMC_Context::Evaluate(cx,0,0,2,4,c),"context_guard");

// ---- SmcX: return=(103-101)/2=1; range 4 -> loc=0.75 body=0.5;
// prior ranges [3,5] vs 4 -> percentile 1/2 = 0.5
MqlRates sx[3];
Bar_(sx[0],100,103,100,101,1);Bar_(sx[1],102,106,101,101,1);
Bar_(sx[2],101,104,100,103,1);
QSMC_Features f;
Expect(QSMC_SmcX::Extract(sx,3,2.0,f)&&f.return_atr==1.0
&&f.close_location==0.75&&f.body_ratio==0.5&&f.range_percentile==0.5,
"smcx_features_exact");
Expect(!QSMC_SmcX::Extract(sx,3,0.0,f),"smcx_guard");

// ---- Confluence: (1*2 + -1*1)/3 = 1/3 -> BULL; tie -> NEUTRAL
QSMC_Bias bs[3];double ws[3]={2,1,4};
bs[0]=QSMC_BIAS_BULL;bs[1]=QSMC_BIAS_BEAR;bs[2]=QSMC_BIAS_NEUTRAL;
QSMC_Confluence cf;
Expect(QSMC_ConfluenceMatrix::Evaluate(bs,ws,3,cf)&&MathAbs(cf.score-1.0/3.0)<1e-12
&&cf.bias==QSMC_BIAS_BULL&&cf.available==2&&cf.aligned==1,"confluence_weighted_vote");
QSMC_Bias bs2[2];double ws2[2]={1,1};
bs2[0]=QSMC_BIAS_BULL;bs2[1]=QSMC_BIAS_BEAR;
Expect(QSMC_ConfluenceMatrix::Evaluate(bs2,ws2,2,cf)&&cf.score==0.0
&&cf.bias==QSMC_BIAS_NEUTRAL&&cf.aligned==0,"confluence_tie_neutral");
QSMC_Bias bn[1];double wn[1]={1};bn[0]=QSMC_BIAS_NEUTRAL;
Expect(!QSMC_ConfluenceMatrix::Evaluate(bn,wn,1,cf),"confluence_all_neutral_guard");

// ---- Narrative: exact strings
Expect(QSMC_Narrative::Build(QSMC_BIAS_BULL,QSMC_EVENT_BOS,true,false,true)
=="Bullish context; structure BOS; liquidity event; expansion regime",
"narrative_full_bull");
Expect(QSMC_Narrative::Build(QSMC_BIAS_NEUTRAL,QSMC_EVENT_NONE,false,true,false)
=="Neutral context; price near active zone; no confirmed expansion",
"narrative_neutral_near_zone");

// ---- Fund: clamp + oi change; stale; no data
QSMC_FundSnapshot cur,prevf;QSMC_FundResult fu;
cur.asof=1000;cur.cot_net=5.0;cur.open_interest=110;cur.cot_available=true;cur.oi_available=true;
prevf.asof=900;prevf.cot_net=0;prevf.open_interest=100;prevf.cot_available=true;prevf.oi_available=true;
Expect(QSMC_Fund::Evaluate(cur,prevf,1100,500,fu)&&fu.normalized_cot==1.0
&&MathAbs(fu.oi_change-0.1)<1e-12&&!fu.stale,"fund_fresh_clamp_and_oi");
double prior_oi_change=fu.oi_change;
Expect(!QSMC_Fund::Evaluate(cur,prevf,9999,500,fu)&&fu.oi_change==prior_oi_change&&!fu.stale,"fund_stale_rejected_without_partial_output");
QSMC_FundSnapshot none_f;none_f.asof=0;none_f.cot_net=0;none_f.open_interest=0;
none_f.cot_available=false;none_f.oi_available=false;
Expect(!QSMC_Fund::Evaluate(none_f,prevf,1,0,fu),"fund_no_data_guard");

// ---- Strong: clamps, retest penalty, threshold
Expect(MathAbs(QSMC_Strong::Score(3.0,0,true)-1.0)<1e-12
&&MathAbs(QSMC_Strong::Score(6.0,0,true)-1.0)<1e-12,"strong_clamped_full");
Expect(MathAbs(QSMC_Strong::Score(0.0,1,true)-0.125)<1e-12
&&MathAbs(QSMC_Strong::Score(0.0,1,false)-0.1)<1e-12,"strong_retest_penalty");
Expect(!QSMC_Strong::IsStrong(0.125,0.5)&&QSMC_Strong::IsStrong(1.0,0.5),
"strong_threshold");

// ---- VolumeProfile: mass in bin 2, target 21 <= covered 30 -> no expand:
// poc=100.75, VAL=97+2*1.5=100.0, VAH=97+3*1.5=101.5
QSMC_VolumeProfile vp;
Expect(QSMC_VolumeProfileEngine::Build(nb,3,4,0.7,vp)&&vp.valid
&&MathAbs(vp.poc-100.75)<1e-12&&MathAbs(vp.value_area_low-100.0)<1e-12
&&MathAbs(vp.value_area_high-101.5)<1e-12&&vp.total_volume==30,
"volume_profile_exact_value_area");
Expect(!QSMC_VolumeProfileEngine::Build(nb,3,4,1.5,vp),"volume_profile_guard");

// ---- Tree
QSMC_TreeInput ti;int score;
ti.structure_bias=QSMC_BIAS_BULL;ti.zone_bias=QSMC_BIAS_BULL;
ti.liquidity_bias=QSMC_BIAS_NEUTRAL;ti.regime_expanding=true;
Expect(QSMC_Tree::Decide(ti,score)==QSMC_BIAS_BULL&&score==4,"tree_bull_strong");
ti.zone_bias=QSMC_BIAS_NEUTRAL;ti.regime_expanding=false;
Expect(QSMC_Tree::Decide(ti,score)==QSMC_BIAS_BULL&&score==2,"tree_bull_threshold");
ti.regime_expanding=true;
Expect(QSMC_Tree::Decide(ti,score)==QSMC_BIAS_BULL&&score==3,"tree_bull_threshold");
ti.structure_bias=QSMC_BIAS_BULL;ti.zone_bias=QSMC_BIAS_BEAR;
ti.liquidity_bias=QSMC_BIAS_BEAR;ti.regime_expanding=false;
Expect(QSMC_Tree::Decide(ti,score)==QSMC_BIAS_NEUTRAL&&score==0,"tree_neutral_tie");
ti.structure_bias=QSMC_BIAS_NEUTRAL;ti.zone_bias=QSMC_BIAS_BEAR;
ti.liquidity_bias=QSMC_BIAS_NEUTRAL;
Expect(QSMC_Tree::Decide(ti,score)==QSMC_BIAS_NEUTRAL&&score==-1,"tree_neutral_tie");
ti.structure_bias=QSMC_BIAS_BEAR;ti.zone_bias=QSMC_BIAS_BEAR;
ti.liquidity_bias=QSMC_BIAS_NEUTRAL;
Expect(QSMC_Tree::Decide(ti,score)==QSMC_BIAS_BEAR&&score==-3,"tree_bear");
Print("Test_V170Subsystems complete");
}
