#property indicator_chart_window
#property indicator_buffers 1
#property indicator_plots 1
#property indicator_type1 DRAW_NONE
#property indicator_label1 "QSMC"
#include <QSMC/QSMC_Types.mqh>
#include <QSMC/QSMC_Buffer.mqh>
#include <QSMC/QSMC_SvpEngine.mqh>
#include <QSMC/QSMC_SvpMTF.mqh>
#include <QSMC/QSMC_SvpDashboard.mqh>
#include <QSMC/QSMC_SvpTemporalOB.mqh>
#include <QSMC/QSMC_SvpV170.mqh>
#include <QSMC/QSMC_Math.mqh>
#include <QSMC/QSMC_SvpChart.mqh>
double Dummy[];
input int SwingLeft=3;
input int SwingRight=3;
input int ATRPeriod=14;
input double EqualLevelTolerancePoints=10;
input double ApproachDistancePoints=20;
input int SignalExpiryBars=24;
input int MTFContextBars=120;
input bool AlertOnDecisionChange=false;
input string PeerSymbol=""; // optional peer symbol for SMT divergence (spec 8); empty = off
input bool ShowChartObjects=true; // draw AOIs/live liquidity/PDH-PDL
input bool ShowHistoricalZones=true; // gray dashed outlines only; NOT live setups
input int MaxHistoricalZones=30; // most recent retained terminal zones
input int ZoneExtendBars=12; // live-zone extension into the chart's right margin
input double TemporalHalfLifeDays=7.0; // AOI temporal-decay half-life, days (M-4a; <=0 disables)
CQSMCIntegrity Integrity;
CQSMCEngine Engine;
QSMC_V170Snapshot LatestV170;
QSMC_DecisionState LatestDecision;
QSMC_MTFSnapshot LatestMTF;
QSMC_DashboardSnapshot LatestDashboard;
int g_last_dash_output=-1;
MqlRates NoPeerRates[];
MqlRates PeerRates[];
CQSMCChart ChartObjects;
int OnInit(){
ChartObjects.SetPrefix("QSMC170_"+(string)ChartID()+"_"+(string)GetMicrosecondCount()+"_");
if(MaxHistoricalZones<0||ZoneExtendBars<0){Print("QSMC: MaxHistoricalZones and ZoneExtendBars must be nonnegative");return INIT_PARAMETERS_INCORRECT;}
SetIndexBuffer(0,Dummy,INDICATOR_DATA);IndicatorSetString(INDICATOR_SHORTNAME,"QSMC SMC VP Engine 1.70 Phase 3");return INIT_SUCCEEDED;}
void OnDeinit(const int reason){ChartObjects.Clear();Comment("");ChartRedraw(0);}
// Data-acquisition shell (Phase 1.3): copy closed bars, verify integrity, feed
// the deterministic engine, then aggregate the V170 context snapshot. All
// analysis state lives in CQSMCEngine so it can be replayed and tested.
int OnCalculate(const int rates_total,const int prev_calculated,const datetime &time[],const double &open[],const double &high[],const double &low[],const double &close[],const long &tick_volume[],const long &volume[],const int &spread[]){if(rates_total<MathMax(ATRPeriod+2,SwingLeft+SwingRight+4))return 0;
// H-3: no new closed bar -> skip the per-tick full CopyRates + stamp rebuild
// + integrity scan entirely. Before: every tick copied rates_total bars and
// rebuilt the whole stamp array (O(rates_total) per tick). After: zero work
// until rates_total grows (first call prev_calculated==0 always runs;
// a symbol/period change or history reload changes rates_total and re-runs).
if(prev_calculated>0&&prev_calculated==rates_total)return rates_total;MqlRates r[];ArraySetAsSeries(r,false);int copied=CopyRates(_Symbol,_Period,0,rates_total,r);if(copied<=0)return prev_calculated;int closed=copied-1;if(closed<1)return 0;
QSMC_BarStamp stamps[];ArrayResize(stamps,closed);for(int i=0;i<closed;i++){stamps[i].time=r[i].time;stamps[i].open=r[i].open;stamps[i].high=r[i].high;stamps[i].low=r[i].low;stamps[i].close=r[i].close;stamps[i].tick_volume=r[i].tick_volume;stamps[i].volume=r[i].real_volume;stamps[i].spread=r[i].spread;}
bool replay=false;Integrity.Observe(stamps,closed,replay);if(replay)Engine.Reset();
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
p.swing_left=SwingLeft;p.swing_right=SwingRight;p.period_seconds=PeriodSeconds(_Period);
p.signal_expiry_bars=SignalExpiryBars;
p.equal_tolerance=EqualLevelTolerancePoints*_Point;
p.approach_distance=ApproachDistancePoints*_Point;
p.point=_Point;
p.temporal_half_life_seconds=TemporalHalfLifeDays>0?TemporalHalfLifeDays*86400.0:0;
bool did_process=Engine.Process(r,closed,p);
if(did_process){
// MTF refresh (spec 4): closed bars only (copy want bars, drop the forming
// last element - same proven pattern as the chart path), bounded window,
// once per new chart bar - never per tick.
MqlRates tf_d1[],tf_h4[],tf_h1[],tf_m15[],tf_m5[];
ArraySetAsSeries(tf_d1,false);ArraySetAsSeries(tf_h4,false);ArraySetAsSeries(tf_h1,false);
ArraySetAsSeries(tf_m15,false);ArraySetAsSeries(tf_m5,false);
int want=(int)MathMax(SwingLeft+SwingRight+2,MTFContextBars+1);
int n1=CopyRates(_Symbol,PERIOD_D1,0,want,tf_d1);n1=n1>0?n1-1:0;
int n4=CopyRates(_Symbol,PERIOD_H4,0,want,tf_h4);n4=n4>0?n4-1:0;
int nh=CopyRates(_Symbol,PERIOD_H1,0,want,tf_h1);nh=nh>0?nh-1:0;
// F6: M15 intraday + M5 trigger frames join the unanimity vote (same
// swing rules; MTFContextBars applies to every frame).
int nm15=CopyRates(_Symbol,PERIOD_M15,0,want,tf_m15);nm15=nm15>0?nm15-1:0;
int nm5=CopyRates(_Symbol,PERIOD_M5,0,want,tf_m5);nm5=nm5>0?nm5-1:0;
QSMC_MTF::Evaluate5(tf_d1,n1,tf_h4,n4,tf_h1,nh,tf_m15,nm15,tf_m5,nm5,SwingLeft,SwingRight,LatestMTF);
// L-5: adaptive V170 tail - 128 bars OR ~2 chart days of closed bars
// (whichever is larger), so low-TRF charts (M5/M15) keep their intraday
// context (auction day, MO, time cycles) instead of truncating to ~1h.
int bpday=(PeriodSeconds(_Period)>0)?86400/PeriodSeconds(_Period):288;
int tail_count=MathMin(closed,(int)MathMax(128,2*bpday+bpday/8));MqlRates tail[];ArrayResize(tail,tail_count);ArrayCopy(tail,r,0,closed-tail_count,tail_count);
// Zone/liquidity biases are real engine outputs (Phase 1.3); the higher-timeframe
// bias now feeds Decision::Assemble's fourth slot (Phase 1.4).
// SMT peer (spec 8): opt-in. Peer window is aligned by timestamp inside
// SMT::Compare, so an independent CopyRates window is safe; empty
// PeerSymbol keeps the historical no-peer behaviour (peer_n=0).
MqlRates peer_tail[];int peer_n=0;
if(StringLen(PeerSymbol)>0){MqlRates pr[];ArraySetAsSeries(pr,false);
int pc=CopyRates(PeerSymbol,PERIOD_CURRENT,0,rates_total,pr);
if(pc>1){int pt=MathMin(pc-1,tail_count);ArrayResize(peer_tail,pt);ArrayCopy(peer_tail,pr,0,pc-1-pt,pt);peer_n=pt;}}
// (explicit if/else - an array ternary is a compile risk in MQL5 and this
// toolchain cannot be checked here)
if(peer_n>0)QSMC_V170::Evaluate(tail,peer_tail,tail_count,peer_n,ATRPeriod,Engine.StructureBias(),Engine.ZoneBias(),Engine.LiquidityBias(),LatestV170);
else QSMC_V170::Evaluate(tail,NoPeerRates,tail_count,0,ATRPeriod,Engine.StructureBias(),Engine.ZoneBias(),Engine.LiquidityBias(),LatestV170);
LatestDecision=Engine.Decide(LatestMTF.bias);
// Dashboard (spec 8): build + render the 12 information groups once per new
// closed bar (never per tick); opt-in alert on decision-state change.
QSMC_DashboardSnapshot dsh;
if(QSMC_Dashboard::Build(Engine,LatestMTF,LatestV170,tail,tail_count,ATRPeriod,dsh)){
LatestDashboard=dsh;
Comment(QSMC_Dashboard::Render(dsh));
if(AlertOnDecisionChange&&g_last_dash_output>=0&&dsh.decision_output!=g_last_dash_output)
Alert("QSMC decision changed: ",QSMC_Dashboard::OutputText(dsh.decision_output));
g_last_dash_output=dsh.decision_output;}}
// Presentation only: do not revive expired/mitigated/invalid zones.
// Draw retained history first, then live zones so current AOIs stay visible.
if(ShowChartObjects){
ChartObjects.Clear();
int historical_drawn=0;
if(ShowHistoricalZones&&MaxHistoricalZones>0){
for(int zi=Engine.ZoneCount()-1;zi>=0&&historical_drawn<MaxHistoricalZones;zi--){
QSMC_Zone zz=Engine.ZoneAt(zi);
if(QSMC_Chart::IsLiveZone(zz))continue;
if(ChartObjects.DrawZone(zz.id,zz.available_time,zz.low,QSMC_Chart::ZoneEnd(zz,r[closed-1].time,PeriodSeconds(_Period),0),zz.high,clrDimGray,true,"HISTORICAL - NOT ACTIVE | "+QSMC_ExplainZone(zz)))historical_drawn++;
else Print("QSMC: historical AOI draw failed #",zz.id," error=",GetLastError());
}}
for(int zi=0;zi<Engine.ZoneCount();zi++){
QSMC_Zone zz=Engine.ZoneAt(zi);
if(!QSMC_Chart::IsLiveZone(zz))continue;
if(!ChartObjects.DrawZone(zz.id,zz.available_time,zz.low,QSMC_Chart::ZoneEnd(zz,r[closed-1].time,PeriodSeconds(_Period),ZoneExtendBars),zz.high,zz.direction==QSMC_BIAS_BULL?clrDodgerBlue:clrOrangeRed,false,"LIVE AOI | "+QSMC_ExplainZone(zz)))
Print("QSMC: live AOI draw failed #",zz.id," error=",GetLastError());
}
for(int li=0;li<Engine.LevelCount();li++){QSMC_LiquidityLevel ll=Engine.LevelAt(li);
if(ll.state!=QSMC_LIQ_ACTIVE)continue;
ChartObjects.DrawLevel("L"+IntegerToString((int)ll.id),ll.event_time,ll.price,r[closed-1].time,ll.price,clrGray);}
if(Engine.PriorDayHigh()>0){
ChartObjects.DrawLevel("PDH",r[0].time,Engine.PriorDayHigh(),r[closed-1].time,Engine.PriorDayHigh(),clrGold);
ChartObjects.DrawLevel("PDL",r[0].time,Engine.PriorDayLow(),r[closed-1].time,Engine.PriorDayLow(),clrGold);}
ChartRedraw(0);
}
return rates_total;}
