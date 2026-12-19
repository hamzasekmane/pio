#property indicator_chart_window
#property indicator_buffers 1
#property indicator_plots 1
#property indicator_type1 DRAW_NONE
#property indicator_label1 "QSMC"
#include <QSMC/QSMC_Types.mqh>
#include <QSMC/QSMC_Buffer.mqh>
#include <QSMC/QSMC_SvpCore.mqh>
#include <QSMC/QSMC_SvpLiquidity.mqh>
#include <QSMC/QSMC_SvpZones.mqh>
#include <QSMC/QSMC_SignalRegistry.mqh>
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
CQSMCIntegrity Integrity; CQSMCZones Zones; CQSMCSignalRegistry Signals; CQSMCLiquidityBook Liquidity;
datetime last_processed=0;QSMC_Bias current_bias=QSMC_BIAS_NEUTRAL;
double last_high_level=0,last_low_level=0,prior_swing_high=0,prior_swing_low=0,pdh=0,pdl=0;
datetime high_event_time=0,low_event_time=0;
QSMC_V170Snapshot LatestV170;
MqlRates NoPeerRates[];
int OnInit(){SetIndexBuffer(0,Dummy,INDICATOR_DATA);IndicatorSetString(INDICATOR_SHORTNAME,"QSMC SMC VP Engine 1.70 Phase 1.2");return INIT_SUCCEEDED;}
int OnCalculate(const int rates_total,const int prev_calculated,const datetime &time[],const double &open[],const double &high[],const double &low[],const double &close[],const long &tick_volume[],const long &volume[],const int &spread[]){if(rates_total<MathMax(ATRPeriod+2,SwingLeft+SwingRight+4))return 0;MqlRates r[];ArraySetAsSeries(r,false);int copied=CopyRates(_Symbol,_Period,0,rates_total,r);if(copied<=0)return prev_calculated;int closed=copied-1;if(closed<1)return 0;
QSMC_BarStamp stamps[];ArrayResize(stamps,closed);for(int i=0;i<closed;i++){stamps[i].time=r[i].time;stamps[i].open=r[i].open;stamps[i].high=r[i].high;stamps[i].low=r[i].low;stamps[i].close=r[i].close;stamps[i].tick_volume=r[i].tick_volume;stamps[i].volume=r[i].real_volume;stamps[i].spread=r[i].spread;}
bool replay=false;Integrity.Observe(stamps,closed,replay);if(replay){Zones.Clear();Signals.Clear();last_processed=0;current_bias=QSMC_BIAS_NEUTRAL;last_high_level=0;last_low_level=0;prior_swing_high=0;prior_swing_low=0;high_event_time=0;low_event_time=0;pdh=0;pdl=0;Liquidity.Clear();}
int first=0;if(last_processed>0)while(first<closed&&r[first].time<=last_processed)first++;bool did_process=false;
for(int i=first;i<closed;i++){if(r[i].time<=last_processed)continue;
int pivot=i-SwingRight;if(pivot>=SwingLeft){QSMC_Swing sw;if(QSMC_Core::ConfirmSwing(r,pivot,SwingLeft,SwingRight,sw)){if(sw.is_high){prior_swing_high=last_high_level;last_high_level=sw.price;high_event_time=sw.event_time;Liquidity.Add(sw.price,true,sw.event_time,sw.available_time,EqualLevelTolerancePoints*_Point);if(prior_swing_high>0&&MathAbs(sw.price-prior_swing_high)<=EqualLevelTolerancePoints*_Point){double mid=(sw.price+prior_swing_high)*0.5;Signals.Register(QSMC_BIAS_BEAR,sw.event_time,sw.available_time,mid,sw.price+EqualLevelTolerancePoints*_Point,r[i].time+PeriodSeconds(_Period)*SignalExpiryBars,(mid)+((QSMC_BIAS_BEAR==QSMC_BIAS_BULL)?1:-1)*MathMax(_Point,MathAbs((mid)-(sw.price+EqualLevelTolerancePoints*_Point))*2));}}else{prior_swing_low=last_low_level;last_low_level=sw.price;low_event_time=sw.event_time;Liquidity.Add(sw.price,false,sw.event_time,sw.available_time,EqualLevelTolerancePoints*_Point);if(prior_swing_low>0&&MathAbs(sw.price-prior_swing_low)<=EqualLevelTolerancePoints*_Point){double mid=(sw.price+prior_swing_low)*0.5;Signals.Register(QSMC_BIAS_BULL,sw.event_time,sw.available_time,mid,sw.price-EqualLevelTolerancePoints*_Point,r[i].time+PeriodSeconds(_Period)*SignalExpiryBars,(mid)+((QSMC_BIAS_BULL==QSMC_BIAS_BULL)?1:-1)*MathMax(_Point,MathAbs((mid)-(sw.price-EqualLevelTolerancePoints*_Point))*2));}}}}
// Determine both break evidences against the same prior bias. Only a fresh close-cross can emit; simultaneous breaks are resolved by EvaluateBreaks (ambiguous => no event).
bool crossH=last_high_level>0&&i>0&&r[i-1].close<=last_high_level&&r[i].close>last_high_level;bool crossL=last_low_level>0&&i>0&&r[i-1].close>=last_low_level&&r[i].close<last_low_level;
QSMC_StructureEvidence ev=QSMC_Core::EvaluateBreaks(r[i],crossH?last_high_level:0,high_event_time,crossL?last_low_level:0,low_event_time,current_bias);
if(ev.selected.event!=QSMC_EVENT_NONE){current_bias=ev.selected.bias;double inv=current_bias==QSMC_BIAS_BULL?last_low_level:last_high_level;Signals.Register(current_bias,ev.selected.event_time,ev.selected.available_time,ev.selected.level,inv,r[i].time+PeriodSeconds(_Period)*SignalExpiryBars,(ev.selected.level)+((current_bias==QSMC_BIAS_BULL)?1:-1)*MathMax(_Point,MathAbs((ev.selected.level)-(inv))*2));if(crossH)last_high_level=0;if(crossL)last_low_level=0;}
// Liquidity levels transition once. Only the transition bar emits a corresponding signal.
for(int li=0;li<Liquidity.Count();li++){QSMC_SweepResult sr;if(Liquidity.Process(li,r[i],sr)){QSMC_LiquidityLevel ll=Liquidity.Get(li);QSMC_Bias d;if(ll.is_high)d=(sr==QSMC_SWEEP_REJECTION?QSMC_BIAS_BEAR:QSMC_BIAS_BULL);else d=(sr==QSMC_SWEEP_REJECTION?QSMC_BIAS_BULL:QSMC_BIAS_BEAR);double inv=ll.price+(d==QSMC_BIAS_BULL?-EqualLevelTolerancePoints:EqualLevelTolerancePoints)*_Point;double target=ll.price+(d==QSMC_BIAS_BULL?1:-1)*MathMax(_Point,MathAbs(ll.price-inv)*2);Signals.Register(d,r[i].time,r[i].time,ll.price,inv,r[i].time+PeriodSeconds(_Period)*SignalExpiryBars,target);}}
// PDH/PDL use broker-server calendar dates (00:00 server time); latest completed prior calendar date found in loaded data.
if(QSMC_Liquidity::PDH_PDL(r,i+1,pdh,pdl)){if(r[i].high>pdh&&r[i].close<pdh)Signals.Register(QSMC_BIAS_BEAR,r[i].time,r[i].time,pdh,pdh+EqualLevelTolerancePoints*_Point,r[i].time+PeriodSeconds(_Period)*SignalExpiryBars,(pdh)+((QSMC_BIAS_BEAR==QSMC_BIAS_BULL)?1:-1)*MathMax(_Point,MathAbs((pdh)-(pdh+EqualLevelTolerancePoints*_Point))*2));if(r[i].low<pdl&&r[i].close>pdl)Signals.Register(QSMC_BIAS_BULL,r[i].time,r[i].time,pdl,pdl-EqualLevelTolerancePoints*_Point,r[i].time+PeriodSeconds(_Period)*SignalExpiryBars,(pdl)+((QSMC_BIAS_BULL==QSMC_BIAS_BULL)?1:-1)*MathMax(_Point,MathAbs((pdl)-(pdl-EqualLevelTolerancePoints*_Point))*2));}
QSMC_Zone z;if(QSMC_Zones::DetectFVG(r,i,z)&&Zones.Add(z.kind,z.direction,z.event_time,z.available_time,z.low,z.high,z.invalidation))Signals.Register(z.direction,z.event_time,z.available_time,(z.low+z.high)*0.5,z.invalidation,r[i].time+PeriodSeconds(_Period)*SignalExpiryBars,((z.low+z.high)*0.5)+((z.direction==QSMC_BIAS_BULL)?1:-1)*MathMax(_Point,MathAbs(((z.low+z.high)*0.5)-(z.invalidation))*2));
if(QSMC_Zones::DetectOB(r,i,MathMax(3,SwingLeft),z)&&Zones.Add(z.kind,z.direction,z.event_time,z.available_time,z.low,z.high,z.invalidation))Signals.Register(z.direction,z.event_time,z.available_time,(z.low+z.high)*0.5,z.invalidation,r[i].time+PeriodSeconds(_Period)*SignalExpiryBars,((z.low+z.high)*0.5)+((z.direction==QSMC_BIAS_BULL)?1:-1)*MathMax(_Point,MathAbs(((z.low+z.high)*0.5)-(z.invalidation))*2));
Zones.Update(r[i]);if(i>0)Signals.Update(r[i],r[i-1],ApproachDistancePoints*_Point,EqualLevelTolerancePoints*_Point);last_processed=r[i].time;did_process=true;}
if(did_process){int tail_count=MathMin(closed,128);MqlRates tail[];ArrayResize(tail,tail_count);ArrayCopy(tail,r,0,closed-tail_count,tail_count);QSMC_V170::Evaluate(tail,NoPeerRates,tail_count,0,ATRPeriod,current_bias,QSMC_BIAS_NEUTRAL,QSMC_BIAS_NEUTRAL,LatestV170);}
return rates_total;}
