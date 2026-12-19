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
double Dummy[];
input int SwingLeft=3;
input int SwingRight=3;
input int ATRPeriod=14;
input double EqualLevelTolerancePoints=10;
input double ApproachDistancePoints=20;
input int SignalExpiryBars=24;
input int MTFContextBars=120;
input bool AlertOnDecisionChange=false;
CQSMCIntegrity Integrity;
CQSMCEngine Engine;
QSMC_V170Snapshot LatestV170;
QSMC_DecisionState LatestDecision;
QSMC_MTFSnapshot LatestMTF;
QSMC_DashboardSnapshot LatestDashboard;
int g_last_dash_output=-1;
MqlRates NoPeerRates[];
int OnInit(){SetIndexBuffer(0,Dummy,INDICATOR_DATA);IndicatorSetString(INDICATOR_SHORTNAME,"QSMC SMC VP Engine 1.70 Phase 2");return INIT_SUCCEEDED;}
// Data-acquisition shell (Phase 1.3): copy closed bars, verify integrity, feed
// the deterministic engine, then aggregate the V170 context snapshot. All
// analysis state lives in CQSMCEngine so it can be replayed and tested.
int OnCalculate(const int rates_total,const int prev_calculated,const datetime &time[],const double &open[],const double &high[],const double &low[],const double &close[],const long &tick_volume[],const long &volume[],const int &spread[]){if(rates_total<MathMax(ATRPeriod+2,SwingLeft+SwingRight+4))return 0;MqlRates r[];ArraySetAsSeries(r,false);int copied=CopyRates(_Symbol,_Period,0,rates_total,r);if(copied<=0)return prev_calculated;int closed=copied-1;if(closed<1)return 0;
QSMC_BarStamp stamps[];ArrayResize(stamps,closed);for(int i=0;i<closed;i++){stamps[i].time=r[i].time;stamps[i].open=r[i].open;stamps[i].high=r[i].high;stamps[i].low=r[i].low;stamps[i].close=r[i].close;stamps[i].tick_volume=r[i].tick_volume;stamps[i].volume=r[i].real_volume;stamps[i].spread=r[i].spread;}
bool replay=false;Integrity.Observe(stamps,closed,replay);if(replay)Engine.Reset();
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
p.swing_left=SwingLeft;p.swing_right=SwingRight;p.period_seconds=PeriodSeconds(_Period);
p.signal_expiry_bars=SignalExpiryBars;
p.equal_tolerance=EqualLevelTolerancePoints*_Point;
p.approach_distance=ApproachDistancePoints*_Point;
p.point=_Point;
bool did_process=Engine.Process(r,closed,p);
if(did_process){
// MTF refresh (spec 4): closed bars only (copy want bars, drop the forming
// last element - same proven pattern as the chart path), bounded window,
// once per new chart bar - never per tick.
MqlRates tf_d1[],tf_h4[],tf_h1[];
ArraySetAsSeries(tf_d1,false);ArraySetAsSeries(tf_h4,false);ArraySetAsSeries(tf_h1,false);
int want=(int)MathMax(SwingLeft+SwingRight+2,MTFContextBars+1);
int n1=CopyRates(_Symbol,PERIOD_D1,0,want,tf_d1);n1=n1>0?n1-1:0;
int n4=CopyRates(_Symbol,PERIOD_H4,0,want,tf_h4);n4=n4>0?n4-1:0;
int nh=CopyRates(_Symbol,PERIOD_H1,0,want,tf_h1);nh=nh>0?nh-1:0;
QSMC_MTF::Evaluate(tf_d1,n1,tf_h4,n4,tf_h1,nh,SwingLeft,SwingRight,LatestMTF);
int tail_count=MathMin(closed,128);MqlRates tail[];ArrayResize(tail,tail_count);ArrayCopy(tail,r,0,closed-tail_count,tail_count);
// Zone/liquidity biases are real engine outputs (Phase 1.3); the higher-timeframe
// bias now feeds Decision::Assemble's fourth slot (Phase 1.4).
QSMC_V170::Evaluate(tail,NoPeerRates,tail_count,0,ATRPeriod,Engine.StructureBias(),Engine.ZoneBias(),Engine.LiquidityBias(),LatestV170);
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
return rates_total;}
