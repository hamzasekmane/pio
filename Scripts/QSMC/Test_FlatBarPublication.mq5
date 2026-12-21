// Synthetic regression for flat OHLC -> profile -> V170 -> snapshot/dashboard.
// NOT a broker-data/entry-quality test. Native execution must be recorded
// separately; passing the host bridge is NOT a MetaEditor/MT5 result.
#include <QSMC/QSMC_SvpDashboard.mqh>
void FlatExpect(const bool ok,const string label){Print(ok?"PASS ":"FAIL ",label);}
void OnStart(){
MqlRates r[161];
for(int i=0;i<161;i++){
ZeroMemory(r[i]);r[i].time=(datetime)(1736121600+(long)i*300);
r[i].open=2800+i*0.2+3*MathSin(i*0.6);r[i].close=r[i].open+0.1;
r[i].high=r[i].open+1;r[i].low=r[i].open-1;r[i].tick_volume=100;r[i].spread=20;
}
r[50].open=2800.04;r[50].close=2800.04;r[50].high=2800.04;r[50].low=2800.04;
double typical=0;
FlatExpect(QSMC_Math::TypicalPrice(r[50],typical)&&typical==r[50].close,"flat_price_exact");
QSMC_NodeResult nodes;ZeroMemory(nodes);QSMC_VolumeProfile profile;ZeroMemory(profile);
FlatExpect(QSMC_Nodes::Build(r,160,32,nodes),"nodes_accept_valid_flat_bar");
FlatExpect(QSMC_VolumeProfileEngine::Build(r,160,32,0.70,profile)&&profile.valid,"profile_accept_valid_flat_bar");
MqlRates peer[];QSMC_V170Snapshot context;ZeroMemory(context);
QSMC_ContextOutcome outcome=QSMC_V170::EvaluateOutcome(r,peer,160,0,14,QSMC_BIAS_NEUTRAL,QSMC_BIAS_NEUTRAL,QSMC_BIAS_NEUTRAL,context);
FlatExpect(outcome==QSMC_CONTEXT_READY&&context.valid,"v170_ready_with_valid_flat_bar");
CQSMCEngine engine;QSMC_EngineParams params;QSMC_DefaultEngineParams(params);
SAnalysisSnapshot snapshot;QSMC_ResetAnalysisSnapshot(snapshot);
FlatExpect(engine.Process(r,160,params,snapshot)&&engine.LastProcessed()==r[159].time,"engine_processes_fixture");
QSMC_MTFSnapshot mtf;ZeroMemory(mtf);string text="";
bool published=QSMC_Analysis::Build(engine,mtf,context,r,160,14,params,"SYNTHETIC",2,0.01,snapshot,QSMC_CONTEXT_UNAVAILABLE,outcome);
FlatExpect(published&&snapshot.published&&QSMC_Dashboard::TryRender(snapshot,text)&&StringLen(text)>0,"snapshot_and_dashboard_publish");
Print("Test_FlatBarPublication complete; synthetic prices, NOT trading validation");
}
