#property script_show_inputs
#include <QSMC/QSMC_SvpDashboard.mqh>
// Native smoke counterpart only. UNVERIFIED until compiled/run in MetaTrader.
int safety_failures=0;
void SafetyAssert(bool ok,string name){if(!ok){safety_failures++;Print("FAIL ",name);}}
void OnStart(){
MqlRates r[];ArrayResize(r,41);
for(int i=0;i<41;i++){ZeroMemory(r[i]);r[i].time=(i+1)*300;r[i].open=10;r[i].close=10;r[i].low=9;r[i].high=11;r[i].tick_volume=1;}
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);CQSMCEngine engine,copy;
SafetyAssert(engine.Process(r,40,p),"valid Engine evaluation");
SafetyAssert(engine.Fork(copy)&&copy.LastProcessed()==engine.LastProcessed(),"explicit owned-state fork");
datetime before=engine.LastProcessed();r[40].tick_volume=-1;
SafetyAssert(!engine.Process(r,41,p)&&engine.LastProcessed()==before,"invalid prefix cannot consume clock");
r[40].tick_volume=1;SafetyAssert(engine.Process(r,41,p),"corrected same-time retry");
SafetyAssert(!engine.Process(r,41,p),"identical replay does not advance twice");
double target=123;
SafetyAssert(!QSMC_TryTargetFor(DBL_MAX,0,QSMC_BIAS_BULL,.01,target)&&target==123,"finite target overflow is atomic");
SafetyAssert(QSMC_Math::Lerp(-DBL_MAX,DBL_MAX,.5)==0&&QSMC_Math::Lerp(-DBL_MAX,DBL_MAX,1)==DBL_MAX,"finite extreme interpolation");
QSMC_MTFSnapshot mtf;ZeroMemory(mtf);QSMC_V170Snapshot context;ZeroMemory(context);
SAnalysisSnapshot snapshot;QSMC_ResetAnalysisSnapshot(snapshot);
SafetyAssert(QSMC_Analysis::Build(engine,mtf,context,r,41,14,p,"SAFETY",5,.01,snapshot,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE),"valid publication");
string text=QSMC_Dashboard::Render(snapshot);string narrative=snapshot.narrative;
context.valid=true;double negative=-1;context.volume_profile.poc=MathSqrt(negative);
SafetyAssert(!QSMC_Analysis::Build(engine,mtf,context,r,41,14,p,"SAFETY",5,.01,snapshot,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_READY)&&snapshot.narrative==narrative&&QSMC_Dashboard::Render(snapshot)==text,"invalid context cannot partially publish");
ZeroMemory(context);SafetyAssert(QSMC_Analysis::Build(engine,mtf,context,r,41,14,p,"SAFETY",5,.01,snapshot,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE),"corrected publication retry");
Print(safety_failures==0?"PASS arithmetic/API transaction smoke":"FAIL arithmetic/API transaction smoke");
}
