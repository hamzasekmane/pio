#property indicator_chart_window
#property indicator_buffers 1
#property indicator_plots 1
#property indicator_type1 DRAW_NONE
#property indicator_label1 "QSMC"
#include <QSMC/QSMC_Types.mqh>
#include <QSMC/QSMC_Buffer.mqh>
#include <QSMC/QSMC_SvpEngine.mqh>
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
CQSMCIntegrity Integrity;
CQSMCEngine Engine;
QSMC_V170Snapshot LatestV170;
QSMC_DecisionState LatestDecision;
MqlRates NoPeerRates[];
int OnInit(){SetIndexBuffer(0,Dummy,INDICATOR_DATA);IndicatorSetString(INDICATOR_SHORTNAME,"QSMC SMC VP Engine 1.70 Phase 1.3");return INIT_SUCCEEDED;}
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
if(did_process){int tail_count=MathMin(closed,128);MqlRates tail[];ArrayResize(tail,tail_count);ArrayCopy(tail,r,0,closed-tail_count,tail_count);
// Zone/liquidity biases are now real engine outputs (Phase 1.3 fix: they were hard-wired NEUTRAL, which made Decision::Assemble always return 0).
QSMC_V170::Evaluate(tail,NoPeerRates,tail_count,0,ATRPeriod,Engine.StructureBias(),Engine.ZoneBias(),Engine.LiquidityBias(),LatestV170);
LatestDecision=Engine.Decide();}
return rates_total;}
