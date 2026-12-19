#ifndef QSMC_MATH_MQH
#define QSMC_MATH_MQH
namespace QSMC_Math {
double Clamp(const double x,const double lo,const double hi){return MathMax(lo,MathMin(hi,x));}
double Lerp(const double a,const double b,const double t){return a+(b-a)*t;}
double Logistic(const double x){if(x>36)return 1;if(x< -36)return 0;return 1.0/(1.0+MathExp(-x));}
double TrueRange(const double h,const double l,const double prev_close){return MathMax(h-l,MathMax(MathAbs(h-prev_close),MathAbs(l-prev_close)));}
// Contract: rates is chronological (oldest at index 0). Computes TR for bars [start..start+period-1], each against rates[i-1].close. start must be >=1. SMA, not Wilder.
bool ATR_SMA(const MqlRates &rates[],const int start,const int period,double &out){int n=ArraySize(rates);out=0;if(period<1||start<1||start+period>n)return false;double sum=0;for(int i=start;i<start+period;i++)sum+=TrueRange(rates[i].high,rates[i].low,rates[i-1].close);out=sum/period;return true;}
double Percentile(double &values[],const int count,const double p){if(count<=0)return 0;double a[];ArrayResize(a,count);ArrayCopy(a,values,0,0,count);ArraySort(a);double q=Clamp(p,0,1)*(count-1);int i=(int)MathFloor(q),j=(int)MathCeil(q);return Lerp(a[i],a[j],q-i);}
}
#endif
