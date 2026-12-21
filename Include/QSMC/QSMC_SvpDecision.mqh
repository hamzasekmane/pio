#ifndef QSMC_SVPDECISION_MQH
#define QSMC_SVPDECISION_MQH
#include "QSMC_Types.mqh"
// Final decision outputs (spec 7): bias outputs, WATCH (must explain what is
// being waited for), and NO CLEAR SETUP. No probability percentages.
enum QSMC_DecisionOutput { QSMC_DECISION_NO_CLEAR_SETUP=0,QSMC_DECISION_WATCH=1,QSMC_DECISION_BUY_BIAS=2,QSMC_DECISION_SELL_BIAS=3 };
struct QSMC_DecisionState {QSMC_DecisionOutput output;QSMC_Bias bias;int score;string reason;};
namespace QSMC_Decision {
// Analysis-only deterministic evidence tally. Strong independent confluence => +1/-1; otherwise 0.
int Assemble(QSMC_Bias structure,QSMC_Bias liquidity,QSMC_Bias zones,QSMC_Bias higher_tf,int &score){if(!QSMC_ValidBias(structure)||!QSMC_ValidBias(liquidity)||!QSMC_ValidBias(zones)||!QSMC_ValidBias(higher_tf))return 0;score=(int)structure*2+(int)liquidity+(int)zones+(int)higher_tf;if(score>=3)return 1;if(score<=-3)return -1;return 0;}
}
#endif
