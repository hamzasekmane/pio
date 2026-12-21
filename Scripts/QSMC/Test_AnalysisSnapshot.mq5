// Native smoke counterpart. Full405 seeded-state checks run in the C++ bridge
// without exposing Engine private state in production. Native status UNVERIFIED.
#include <QSMC/QSMC_Analysis.mqh>
#include <QSMC/QSMC_SvpDashboard.mqh>
void OnStart(){
CQSMCEngine engine;QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
MqlRates bars[];ArrayResize(bars,40);
for(int i=0;i<40;i++){bars[i].time=300*(i+1);bars[i].open=10;bars[i].high=11;bars[i].low=9;bars[i].close=10;bars[i].tick_volume=1;bars[i].real_volume=0;bars[i].spread=0;}
QSMC_MTFSnapshot mtf;ZeroMemory(mtf);QSMC_V170Snapshot context;context.valid=false;
SAnalysisSnapshot snapshot;QSMC_ResetAnalysisSnapshot(snapshot);
engine.Process(bars,40,p,snapshot);
bool ok=QSMC_Analysis::Build(engine,mtf,context,bars,40,14,p,_Symbol,_Digits,_Point,snapshot,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE);
QSMC_DecisionState expected=engine.Decide(mtf.bias);
ok=ok&&snapshot.published&&snapshot.valid&&snapshot.price==10&&snapshot.decision.output==expected.output&&snapshot.decision.score==expected.score&&snapshot.confirmed_trigger_score==0;
Print(ok?"PASS snapshot Engine authority":"FAIL snapshot Engine authority");
QSMC_DashboardSnapshot view;ok=QSMC_Dashboard::Build(snapshot,view);
ok=ok&&view.decision_output==(int)snapshot.decision.output&&view.price==snapshot.price&&!view.vp_valid;
Print(ok?"PASS snapshot dashboard consistency":"FAIL snapshot dashboard consistency");
ok=QSMC_Analysis::Build(engine,mtf,context,bars,0,14,p,_Symbol,_Digits,_Point,snapshot,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE);
Print(!ok&&!snapshot.valid&&!snapshot.published&&ArraySize(snapshot.signals)==0?"PASS snapshot invalid input clears publication":"FAIL snapshot invalid input clears publication");
}
