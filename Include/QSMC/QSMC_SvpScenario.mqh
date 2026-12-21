#ifndef QSMC_SVPSCENARIO_MQH
#define QSMC_SVPSCENARIO_MQH
#include "QSMC_Types.mqh"
#include "QSMC_SvpEngine.mqh"
// Spec-6 scenario engine (Phase 3, M-2): a scenario is an ordered list of
// closed bars replayed through a FRESH engine plus declarative expectations
// evaluated after a chosen step. Every engine read is index-bounded by the
// step being processed (Process(r, s+1, p) - the internal loop and the
// PDH/PDL scan only ever see bars 0..s), so no expectation can be
// influenced by a future bar: no-lookahead by construction.
struct QSMC_ScenarioStep {datetime time;double o;double h;double l;double c;};
// step: evaluate after processing steps[0..step] (inclusive).
// min_active/max_active: bounds on the active-signal census (-1 = unchecked).
// decision: QSMC_DecisionState output code, -1 = unchecked.
// last_event: expected QSMC_Event of the most recent structure break,
// -1 = unchecked.
struct QSMC_ScenarioExpectation {int step;int min_active;int max_active;int decision;int last_event;string label;};
struct QSMC_ScenarioResult {int total;int passed;int failed;string first_failure;};
namespace QSMC_Scenario {
// Replay steps through a fresh engine; returns true when the run executed
// (out carries pass/fail). Expectations whose step lies outside the step
// range never evaluate (they stay unchecked and count as failed so a
// mistyped scenario cannot silently pass).
bool Run(const QSMC_ScenarioStep &steps[],const int nsteps,
         const QSMC_ScenarioExpectation &exps[],const int nexps,
         const QSMC_EngineParams &p,QSMC_ScenarioResult &result){
if(nsteps<1||nsteps>ArraySize(steps)||nexps<1||nexps>ArraySize(exps)||!QSMC_ValidateEngineParams(p))return false;
for(int k=0;k<nexps;k++){
if(exps[k].min_active< -1||exps[k].max_active< -1||exps[k].decision< -1||exps[k].decision>3||exps[k].last_event< -1||exps[k].last_event>3)return false;
if(exps[k].min_active>=0&&exps[k].max_active>=0&&exps[k].min_active>exps[k].max_active)return false;
}
QSMC_ScenarioResult out;out.total=nexps;out.passed=0;out.failed=0;out.first_failure="";
MqlRates r[];if(ArrayResize(r,nsteps)!=nsteps)return false;
for(int i=0;i<nsteps;i++){
r[i].time=steps[i].time;r[i].open=steps[i].o;r[i].high=steps[i].h;
r[i].low=steps[i].l;r[i].close=steps[i].c;
r[i].tick_volume=1;r[i].real_volume=0;r[i].spread=0;}
if(!QSMC_ValidateRates(r,nsteps))return false;
CQSMCEngine e;
bool touched[];
if(ArrayResize(touched,nexps)!=nexps)return false;
for(int k=0;k<nexps;k++)touched[k]=false;
for(int s=0;s<nsteps;s++){
// A fresh engine receives one strictly new closed timestamp per step.
// Rejection here is an evaluation failure, not an unmet expectation.
if(!e.Process(r,s+1,p))return false;
for(int k=0;k<nexps;k++){
if(exps[k].step!=s)continue;
touched[k]=true;
bool ok=true;string why="";
QSMC_Readiness rd=e.Readiness();
if(exps[k].min_active>=0&&rd.active_total<exps[k].min_active){ok=false;why="active<min";}
if(ok&&exps[k].max_active>=0&&rd.active_total>exps[k].max_active){ok=false;why="active>max";}
if(ok&&exps[k].decision>=0){QSMC_DecisionState d=e.Decide();if((int)d.output!=exps[k].decision){ok=false;why="decision";}}
if(ok&&exps[k].last_event>=0&&(int)e.LastStructureEvent()!=exps[k].last_event){ok=false;why="event";}
if(ok)out.passed++;
else{out.failed++;if(StringLen(out.first_failure)==0)out.first_failure=exps[k].label+" ("+why+")";}
}}
for(int k=0;k<nexps;k++)if(!touched[k]){out.failed++;if(StringLen(out.first_failure)==0)out.first_failure=exps[k].label+" (step out of range)";}
result=out;return true;
}
}
#endif
