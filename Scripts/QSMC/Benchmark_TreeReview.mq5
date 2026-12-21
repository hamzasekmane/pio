// REVIEW ONLY. Run on a connected MT5 terminal with actual broker symbols.
// No orders, positions, files, or persistent chart objects are created.
// Timings are observations, NOT pass thresholds. Missing data -> UNVERIFIED.
#include <QSMC/QSMC_Buffer.mqh>
#include <QSMC/QSMC_SvpEngine.mqh>
#include <QSMC/QSMC_SvpMTF.mqh>
#include <QSMC/QSMC_SvpV170.mqh>
#include <QSMC/QSMC_SvpDashboard.mqh>
input string GoldSymbol="XAUUSD";
input string BitcoinSymbol="BTCUSD";
void Duration(string symbol,string stage,ulong begin,int bars){
double ms=(double)(GetMicrosecondCount()-begin)/1000.0;
PrintFormat("BENCH|symbol=%s|stage=%s|bars=%d|ms=%.6f",symbol,stage,bars,ms);
}
bool LoadTF(string symbol,ENUM_TIMEFRAMES tf,MqlRates &r[]){
ArraySetAsSeries(r,false);int n=CopyRates(symbol,tf,1,120,r);
if(n!=120){PrintFormat("UNVERIFIED symbol=%s timeframe=%d requested=120 copied=%d error=%d; load history and rerun",symbol,(int)tf,n,GetLastError());return false;}
return true;
}
void Run(string symbol){
if(!SymbolSelect(symbol,true)){Print("UNVERIFIED symbol unavailable: ",symbol);return;}
MqlRates r[];ArraySetAsSeries(r,false);ulong begin=GetMicrosecondCount();
int n=CopyRates(symbol,PERIOD_M5,1,1500,r);Duration(symbol,"acquire_1500_closed_M5",begin,n);
if(n!=1500){PrintFormat("UNVERIFIED symbol=%s requested=1500 copied=%d error=%d; load history and rerun",symbol,n,GetLastError());return;}
double point=SymbolInfoDouble(symbol,SYMBOL_POINT);long digits=SymbolInfoInteger(symbol,SYMBOL_DIGITS);
if(point<=0){Print("UNVERIFIED point metadata: ",symbol);return;}
PrintFormat("BENCH_META|symbol=%s|digits=%d|point=%.10f|approach_price=%.10f|equal_price=%.10f|first=%s|last=%s|quote_currency=%s",symbol,(int)digits,point,20.0*point,10.0*point,TimeToString(r[0].time),TimeToString(r[n-1].time),SymbolInfoString(symbol,SYMBOL_CURRENCY_PROFIT));
begin=GetMicrosecondCount();QSMC_BarStamp stamps[];ArrayResize(stamps,n);
for(int i=0;i<n;i++){stamps[i].time=r[i].time;stamps[i].open=r[i].open;stamps[i].high=r[i].high;stamps[i].low=r[i].low;stamps[i].close=r[i].close;stamps[i].tick_volume=r[i].tick_volume;stamps[i].volume=r[i].real_volume;stamps[i].spread=r[i].spread;}
CQSMCIntegrity integrity;bool reset=false;integrity.Observe(stamps,n,reset,300);Duration(symbol,"stamps_integrity",begin,n);
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);p.period_seconds=300;p.point=point;p.equal_tolerance=10.0*point;p.approach_distance=20.0*point;
CQSMCEngine engine;begin=GetMicrosecondCount();bool processed=engine.Process(r,n,p);Duration(symbol,"engine_bootstrap",begin,n);
if(!processed){Print("FAIL engine benchmark fixture: ",symbol);return;}
CQSMCEngine replay;begin=GetMicrosecondCount();for(int end=1;end<=n;end++)replay.Process(r,end,p);Duration(symbol,"engine_1500_prefix_replays",begin,n);
MqlRates d1[],h4[],h1[],m15[],m5[];begin=GetMicrosecondCount();
bool ready=LoadTF(symbol,PERIOD_D1,d1);ready=LoadTF(symbol,PERIOD_H4,h4)&&ready;ready=LoadTF(symbol,PERIOD_H1,h1)&&ready;ready=LoadTF(symbol,PERIOD_M15,m15)&&ready;ready=LoadTF(symbol,PERIOD_M5,m5)&&ready;
Duration(symbol,"acquire_MTF",begin,600);if(!ready)return;
QSMC_MTFSnapshot mtf;begin=GetMicrosecondCount();QSMC_ContextOutcome mtf_outcome=QSMC_MTF::Evaluate5Outcome(d1,120,h4,120,h1,120,m15,120,m5,120,3,3,mtf);Duration(symbol,"MTF_evaluate",begin,600);
// Match the indicator M5 tail: max(128,2*288+288/8) = 612 closed bars.
MqlRates tail[],peer[];ArrayResize(tail,612);ArrayCopy(tail,r,0,n-612,612);
QSMC_V170Snapshot v;begin=GetMicrosecondCount();QSMC_ContextOutcome context_outcome=QSMC_V170::EvaluateOutcome(tail,peer,612,0,14,engine.StructureBias(),engine.ZoneBias(),engine.LiquidityBias(),v);Duration(symbol,"V170_aggregate",begin,612);
if(context_outcome!=QSMC_CONTEXT_READY){Print("FAIL V170 benchmark fixture: ",symbol);return;}
QSMC_DashboardSnapshot dashboard;begin=GetMicrosecondCount();bool built=QSMC_Dashboard::Build(engine,mtf,v,tail,612,14,dashboard,mtf_outcome,context_outcome);Duration(symbol,"dashboard_build",begin,612);
if(!built){Print("FAIL dashboard benchmark publication: ",symbol);return;}
begin=GetMicrosecondCount();string text=QSMC_Dashboard::Render(dashboard);Duration(symbol,"dashboard_render_string_only",begin,612);
PrintFormat("BENCH_OUTPUT|symbol=%s|tree=%d|decision=%d|score=%d|price=%.10f|poc=%.10f|vah=%.10f|val=%.10f|characters=%d",symbol,(int)v.tree_bias,dashboard.decision_output,dashboard.decision_score,dashboard.price,dashboard.poc,dashboard.vah,dashboard.val,StringLen(text));
// Profile constituent context stages independently; diagnostic calls do not
// replace the aggregate above. First-call microseconds may be noisy: rerun.
QSMC_SessionLevels sessions;begin=GetMicrosecondCount();QSMC_Session::Build(tail,612,0,8,8,13,13,21,sessions);Duration(symbol,"session",begin,612);
double ratio=0;begin=GetMicrosecondCount();QSMC_Regime regime=QSMC_RegimeDetector::Detect(tail,612,8,32,0.65,1.35,ratio);Duration(symbol,"regime",begin,612);
double ar=0;begin=GetMicrosecondCount();QSMC_AuctionState auction=QSMC_Auction::Classify(tail,612,20,2.0,ar);Duration(symbol,"auction",begin,612);
double atr=0;QSMC_Math::ATR_SMA(tail,598,14,atr);
QSMC_WyckoffResult wy;begin=GetMicrosecondCount();QSMC_Wyckoff::Detect(tail,612,40,atr*0.1,wy);Duration(symbol,"wyckoff",begin,612);
QSMC_DeltaResult delta;begin=GetMicrosecondCount();QSMC_Delta::Estimate(tail,592,20,delta);Duration(symbol,"delta",begin,20);
QSMC_NodeResult nodes;begin=GetMicrosecondCount();QSMC_Nodes::Build(tail,612,32,nodes);Duration(symbol,"nodes",begin,612);
QSMC_VolumeProfile vp;begin=GetMicrosecondCount();QSMC_VolumeProfileEngine::Build(tail,612,32,0.70,vp);Duration(symbol,"volume_profile",begin,612);
QSMC_ContextResult context;begin=GetMicrosecondCount();QSMC_Context::Evaluate(tail,612,QSMC_Math::DayStart(tail[611].time),7,10,context);Duration(symbol,"context",begin,612);
QSMC_TreeInput ti;ti.structure_bias=engine.StructureBias();ti.zone_bias=engine.ZoneBias();ti.liquidity_bias=engine.LiquidityBias();ti.regime_expanding=(regime==QSMC_REGIME_EXPANSION);int tree_score=0;
begin=GetMicrosecondCount();QSMC_Bias tree=QSMC_Tree::Decide(ti,tree_score);Duration(symbol,"tree",begin,1);
// Use diagnostic outputs so compilers cannot discard the timed work silently.
PrintFormat("BENCH_DIAG|symbol=%s|auction=%d|tree=%d|tree_score=%d|regime_ratio=%.8f|atr=%.8f",symbol,(int)auction,(int)tree,tree_score,ratio,atr);
Print("UNVERIFIED chart queue/render/removal timings and ordinary per-tick gate: use indicator visual lifecycle test, not this nonvisual script");
}
void OnStart(){
PrintFormat("BENCH_ENV|chart_symbol=%s|chart_digits=%d|terminal_build=%d",_Symbol,_Digits,(int)TerminalInfoInteger(TERMINAL_BUILD));
Print("INFO Dashboard strings use chart _Digits; run on each matching symbol chart for symbol-specific string/visual validation. BENCH_OUTPUT numeric records use explicit precision.");
Run(GoldSymbol);Run(BitcoinSymbol);Print("Benchmark_TreeReview complete (inspect UNVERIFIED lines)");
}
