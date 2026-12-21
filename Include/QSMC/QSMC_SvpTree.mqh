#ifndef QSMC_SVPTREE_MQH
#define QSMC_SVPTREE_MQH
#include "QSMC_Types.mqh"
struct QSMC_TreeInput {QSMC_Bias structure_bias;QSMC_Bias zone_bias;QSMC_Bias liquidity_bias;bool regime_expanding;};
namespace QSMC_Tree {
// DIAGNOSTIC ONLY (approved policy A). Never final scenario authority.
// Engine.Decide/Assemble owns that policy; confirmed triggers are unscored.
// Fixed deterministic diagnostic tree; neutral on tie/insufficient agreement.
QSMC_Bias Decide(const QSMC_TreeInput &x,int &score){if(!QSMC_ValidBias(x.structure_bias)||!QSMC_ValidBias(x.zone_bias)||!QSMC_ValidBias(x.liquidity_bias))return QSMC_BIAS_NEUTRAL;score=(int)x.structure_bias*2+(int)x.zone_bias+(int)x.liquidity_bias;if(x.regime_expanding)score+=(score>0?1:(score<0?-1:0));if(score>=2)return QSMC_BIAS_BULL;if(score<=-2)return QSMC_BIAS_BEAR;return QSMC_BIAS_NEUTRAL;}
}
#endif
