#ifndef QSMC_SVPTREE_MQH
#define QSMC_SVPTREE_MQH
#include "QSMC_Types.mqh"
struct QSMC_TreeInput {QSMC_Bias structure_bias;QSMC_Bias zone_bias;QSMC_Bias liquidity_bias;bool regime_expanding;};
namespace QSMC_Tree {
// Fixed deterministic score tree; output remains neutral on tie/insufficient agreement.
QSMC_Bias Decide(const QSMC_TreeInput &x,int &score){score=(int)x.structure_bias*2+(int)x.zone_bias+(int)x.liquidity_bias;if(x.regime_expanding)score+=(score>0?1:(score<0?-1:0));if(score>=2)return QSMC_BIAS_BULL;if(score<=-2)return QSMC_BIAS_BEAR;return QSMC_BIAS_NEUTRAL;}
}
#endif
