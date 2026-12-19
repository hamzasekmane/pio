#ifndef QSMC_MATH_MQH
#define QSMC_MATH_MQH
namespace QSMC_Math {
double Clamp(const double x,const double lo,const double hi){return MathMax(lo,MathMin(hi,x));}
double Lerp(const double a,const double b,const double t){return a+(b-a)*t;}
double Logistic(const double x){if(x>36)return 1;if(x< -36)return 0;return 1.0/(1.0+MathExp(-x));}
double TrueRange(const double h,const double l,const double prev_close){return MathMax(h-l,MathMax(MathAbs(h-prev_close),MathAbs(l-prev_close)));}
// L-4: server-day boundary. All callers pass SYMBOL/server timestamps, so
// server midnight is t-(t%86400) for ANY whole- or fractional-hour server
// offset (the input clock IS the server clock). Never pass TimeGMT()/
// TimeLocal() values here - convert to server time first.
datetime DayStart(const datetime t){return t-(t%86400);}
// M-3: shared price-bin geometry for Nodes/VolumeProfile so the two cannot
// drift apart. Equal-width bins over [lo,hi], clamped to [0,bins-1].
int BinIndex(const double p,const double lo,const double hi,const int bins){if(hi<=lo||bins<2)return 0;int b=(int)MathFloor((p-lo)/(hi-lo)*bins);return MathMax(0,MathMin(bins-1,b));}
// Contract: rates is chronological (oldest at index 0). Computes TR for bars [start..start+period-1], each against rates[i-1].close. start must be >=1. SMA, not Wilder.
bool ATR_SMA(const MqlRates &rates[],const int start,const int period,double &out){int n=ArraySize(rates);out=0;if(period<1||start<1||start+period>n)return false;double sum=0;for(int i=start;i<start+period;i++)sum+=TrueRange(rates[i].high,rates[i].low,rates[i-1].close);out=sum/period;return true;}
double Percentile(double &values[],const int count,const double p){if(count<=0)return 0;double a[];ArrayResize(a,count);ArrayCopy(a,values,0,0,count);ArraySort(a);double q=Clamp(p,0,1)*(count-1);int i=(int)MathFloor(q),j=(int)MathCeil(q);return Lerp(a[i],a[j],q-i);}
}
#endif
