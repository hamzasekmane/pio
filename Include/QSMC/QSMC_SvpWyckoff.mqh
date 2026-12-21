#ifndef QSMC_SVPWYCKOFF_MQH
#define QSMC_SVPWYCKOFF_MQH
#include "QSMC_Math.mqh"
enum QSMC_WyckoffPhase {QSMC_WYCKOFF_UNKNOWN=0,QSMC_WYCKOFF_A=1,QSMC_WYCKOFF_B=2,QSMC_WYCKOFF_C=3,QSMC_WYCKOFF_D=4,QSMC_WYCKOFF_E=5};
struct QSMC_WyckoffResult {QSMC_WyckoffPhase phase;bool accumulation_bias;bool distribution_bias;double range_position;};
namespace QSMC_Wyckoff {
// Heuristic phase proxy: range location, recent breakout/spring-shake and range compression. Not canonical discretionary Wyckoff labeling.
bool Detect(const MqlRates &r[],int n,int window,double tolerance,QSMC_WyckoffResult &result){QSMC_WyckoffResult o;ZeroMemory(o);if(!QSMC_ValidateRates(r,n))return false;o.phase=QSMC_WYCKOFF_UNKNOWN;o.accumulation_bias=false;o.distribution_bias=false;o.range_position=0;if(!MathIsValidNumber(tolerance)||tolerance<0||window<4||n<=window)return false;int s=n-window;double hi=-DBL_MAX,lo=DBL_MAX;for(int i=s;i<n-1;i++){hi=MathMax(hi,r[i].high);lo=MathMin(lo,r[i].low);}double span=hi-lo;if(!MathIsValidNumber(span)||span<=0||!MathIsValidNumber(lo-tolerance)||!MathIsValidNumber(hi+tolerance))return false;o.range_position=(r[n-1].close-lo)/span;if(!MathIsValidNumber(o.range_position))return false;bool spring=r[n-1].low<lo-tolerance&&r[n-1].close>lo;bool upthrust=r[n-1].high>hi+tolerance&&r[n-1].close<hi;bool up=r[n-1].close>hi,down=r[n-1].close<lo;if(spring){o.phase=QSMC_WYCKOFF_C;o.accumulation_bias=true;}else if(upthrust){o.phase=QSMC_WYCKOFF_C;o.distribution_bias=true;}else if(up){o.phase=QSMC_WYCKOFF_D;o.accumulation_bias=true;}else if(down){o.phase=QSMC_WYCKOFF_D;o.distribution_bias=true;}else if(o.range_position>0.75){o.phase=QSMC_WYCKOFF_B;o.distribution_bias=true;}else if(o.range_position<0.25){o.phase=QSMC_WYCKOFF_B;o.accumulation_bias=true;}else o.phase=QSMC_WYCKOFF_A;result=o;return true;}
}
#endif
