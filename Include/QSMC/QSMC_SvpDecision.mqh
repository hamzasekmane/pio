#ifndef QSMC_SVPDECISION_MQH
#define QSMC_SVPDECISION_MQH
#include "QSMC_Types.mqh"
namespace QSMC_Decision {
// Analysis-only deterministic evidence tally. Strong independent confluence => +1/-1; otherwise 0.
int Assemble(QSMC_Bias structure,QSMC_Bias liquidity,QSMC_Bias zones,QSMC_Bias higher_tf,int &score){score=(int)structure*2+(int)liquidity+(int)zones+(int)higher_tf;if(score>=3)return 1;if(score<=-3)return -1;return 0;}
}
#endif
