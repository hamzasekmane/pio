#ifndef QSMC_SVPCONFLUENCE_MQH
#define QSMC_SVPCONFLUENCE_MQH
#include "QSMC_Types.mqh"
struct QSMC_Confluence {double score;int aligned;int available;QSMC_Bias bias;};
namespace QSMC_ConfluenceMatrix {
// Weight-normalized multi-timeframe vote; neutral on exact tie.
bool Evaluate(const QSMC_Bias &biases[],const double &weights[],int n,QSMC_Confluence &o){o.score=0;o.aligned=0;o.available=0;o.bias=QSMC_BIAS_NEUTRAL;if(n<1||ArraySize(weights)<n)return false;double sum=0,den=0;for(int i=0;i<n;i++){if(weights[i]<=0||biases[i]==QSMC_BIAS_NEUTRAL)continue;sum+=(double)biases[i]*weights[i];den+=weights[i];o.available++;}if(den<=0)return false;o.score=sum/den;o.bias=o.score>0?QSMC_BIAS_BULL:(o.score<0?QSMC_BIAS_BEAR:QSMC_BIAS_NEUTRAL);for(int i=0;i<n;i++)if(biases[i]==o.bias)o.aligned++;return true;}
}
#endif
