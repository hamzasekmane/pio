#ifndef QSMC_SVPREGIME_MQH
#define QSMC_SVPREGIME_MQH
#include "QSMC_Math.mqh"
enum QSMC_Regime {QSMC_REGIME_UNKNOWN=0,QSMC_REGIME_COMPRESSION=1,QSMC_REGIME_BALANCED=2,QSMC_REGIME_EXPANSION=3};
namespace QSMC_RegimeDetector {
// Uses closed bars only; compare recent mean range with longer baseline mean range.
QSMC_Regime Detect(const MqlRates &r[],int n,int recent,int baseline,double compression_ratio,double expansion_ratio,double &ratio){ratio=0;if(recent<1||baseline<=recent||n<=baseline)return QSMC_REGIME_UNKNOWN;double a=0,b=0;for(int i=n-recent;i<n;i++)a+=r[i].high-r[i].low;for(int i=n-baseline;i<n;i++)b+=r[i].high-r[i].low;a/=recent;b/=baseline;if(b<=0)return QSMC_REGIME_UNKNOWN;ratio=a/b;if(ratio<=compression_ratio)return QSMC_REGIME_COMPRESSION;if(ratio>=expansion_ratio)return QSMC_REGIME_EXPANSION;return QSMC_REGIME_BALANCED;}
}
#endif
