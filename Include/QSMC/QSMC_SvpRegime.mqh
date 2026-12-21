#ifndef QSMC_SVPREGIME_MQH
#define QSMC_SVPREGIME_MQH
#include "QSMC_Math.mqh"
enum QSMC_Regime {QSMC_REGIME_UNKNOWN=0,QSMC_REGIME_COMPRESSION=1,QSMC_REGIME_BALANCED=2,QSMC_REGIME_EXPANSION=3};
namespace QSMC_RegimeDetector {
// Uses closed bars only; compare recent mean range with longer baseline mean range.
QSMC_Regime Detect(const MqlRates &r[],int n,int recent,int baseline,double compression_ratio,double expansion_ratio,double &result){if(!QSMC_ValidateRates(r,n))return QSMC_REGIME_UNKNOWN;double ratio=0;if(!MathIsValidNumber(compression_ratio)||!MathIsValidNumber(expansion_ratio)||compression_ratio<0||expansion_ratio<=compression_ratio||recent<1||baseline<=recent||n<=baseline)return QSMC_REGIME_UNKNOWN;double a=0,b=0;for(int i=n-recent;i<n;i++){double x=r[i].high-r[i].low;if(!MathIsValidNumber(a+x))return QSMC_REGIME_UNKNOWN;a+=x;}for(int i=n-baseline;i<n;i++){double x=r[i].high-r[i].low;if(!MathIsValidNumber(b+x))return QSMC_REGIME_UNKNOWN;b+=x;}a/=recent;b/=baseline;if(b<=0)return QSMC_REGIME_UNKNOWN;ratio=a/b;if(!MathIsValidNumber(ratio)||(a!=0&&ratio==0))return QSMC_REGIME_UNKNOWN;result=ratio;if(ratio<=compression_ratio)return QSMC_REGIME_COMPRESSION;if(ratio>=expansion_ratio)return QSMC_REGIME_EXPANSION;return QSMC_REGIME_BALANCED;}
}
#endif
