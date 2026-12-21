// Native scalar-policy counterpart. Does not seed private Engine facts.
// Run Test_EngineDecision / Test_AnalysisSnapshot for public Engine paths.
#include <QSMC/QSMC_SvpTree.mqh>
#include <QSMC/QSMC_SvpDecision.mqh>
void OnStart(){
int tested=0,disagreements=0,failed=0;
for(int s=-1;s<=1;s++)for(int z=-1;z<=1;z++)for(int l=-1;l<=1;l++)for(int expansion=0;expansion<2;expansion++){
int score=0;int actual=QSMC_Decision::Assemble((QSMC_Bias)s,(QSMC_Bias)l,(QSMC_Bias)z,QSMC_BIAS_NEUTRAL,score);
int expected_score=2*s+z+l;int expected=expected_score>=3?1:(expected_score<=-3?-1:0);
if(actual!=expected||score!=expected_score)failed++;
QSMC_TreeInput diagnostic;diagnostic.structure_bias=(QSMC_Bias)s;diagnostic.zone_bias=(QSMC_Bias)z;diagnostic.liquidity_bias=(QSMC_Bias)l;diagnostic.regime_expanding=expansion!=0;
int diagnostic_score=0;if((int)QSMC_Tree::Decide(diagnostic,diagnostic_score)!=actual)disagreements++;
tested++;
}
Print(tested==54&&disagreements==24&&failed==0?"PASS54 policy vectors and24 diagnostic disagreements":"FAIL policy vectors");
}
