#ifndef QSMC_MATH_MQH
#define QSMC_MATH_MQH
#include "QSMC_RatesValidation.mqh"
namespace QSMC_Math {
double Clamp(const double x,const double lo,const double hi){if(!MathIsValidNumber(x)||!MathIsValidNumber(lo)||!MathIsValidNumber(hi)||lo>hi)return 0;return MathMax(lo,MathMin(hi,x));}
// Scalar legacy helpers return0 on invalid input. Use guarded bool APIs
// where failure must be distinguished from a legitimate zero.
double Lerp(const double a,const double b,const double t){
if(!MathIsValidNumber(a)||!MathIsValidNumber(b)||!MathIsValidNumber(t)||t<0||t>1)return 0;
if(t==0)return a;if(t==1)return b;
double x=(a<0&&b>0)||(a>0&&b<0)?(1-t)*a+t*b:a+(b-a)*t;
return MathIsValidNumber(x)?x:0;
}
double Logistic(const double x){if(!MathIsValidNumber(x))return 0;if(x>36)return 1;if(x< -36)return 0;return 1.0/(1.0+MathExp(-x));}
double TrueRange(const double h,const double l,const double prev_close){if(!MathIsValidNumber(h)||!MathIsValidNumber(l)||!MathIsValidNumber(prev_close)||h<l||!MathIsValidNumber(h-l)||!MathIsValidNumber(h-prev_close)||!MathIsValidNumber(l-prev_close))return 0;return MathMax(h-l,MathMax(MathAbs(h-prev_close),MathAbs(l-prev_close)));}
// L-4: server-day boundary. All callers pass SYMBOL/server timestamps, so
// server midnight is t-(t%86400) for ANY whole- or fractional-hour server
// offset (the input clock IS the server clock). Never pass TimeGMT()/
// TimeLocal() values here - convert to server time first.
datetime DayStart(const datetime t){return t<0?0:t-(t%86400);}
// M-3: shared price-bin geometry for Nodes/VolumeProfile so the two cannot
// drift apart. Equal-width bins over [lo,hi], clamped to [0,bins-1].
// Allocation ceiling for caller-specified histogram dimensions, not an input
// or analytical default. Two 65536-bin work arrays require at most 1 MiB.
#define QSMC_MAX_PROFILE_BINS 65536
bool ProfileGeometry(const double lo,const double hi,const int bins,double &step){
if(!MathIsValidNumber(lo)||!MathIsValidNumber(hi)||hi<=lo||bins<2||bins>QSMC_MAX_PROFILE_BINS)return false;
double span=hi-lo;if(!MathIsValidNumber(span))return false;
double x=span/bins;
// Reject bins finer than the endpoint ULP: indistinguishable boundaries must
// not silently change POC/value-area classification.
if(x<=0||lo+x<=lo||hi-x>=hi)return false;
double previous=lo;
for(int b=0;b<bins;b++){double center=lo+(b+0.5)*x;
if(!MathIsValidNumber(center)||center<=previous||center>=hi)return false;previous=center;}
step=x;return true;
}
bool TypicalPrice(const MqlRates &b,double &out){
if(!QSMC_ValidPrices(b))return false;
// Valid zero-range OHLC has one exact representable price. Summing it three
// times and dividing can round outside [low,high] (e.g. 2800.04), falsely
// rejecting the entire profile/context and blocking chart publication.
if(b.high==b.low){out=b.low;return true;}
double sum=b.high+b.low+b.close;
double x=MathIsValidNumber(sum)?sum/3:b.low+(b.high-b.low)/3+(b.close-b.low)/3;
if(!MathIsValidNumber(x)||x<b.low||x>b.high)return false;out=x;return true;
}
int BinIndex(const double p,const double lo,const double hi,const int bins){
if(!MathIsValidNumber(p)||!MathIsValidNumber(lo)||!MathIsValidNumber(hi)||hi<=lo||bins<2||!MathIsValidNumber(hi-lo))return -1;
if(p<=lo)return 0;if(p>=hi)return bins-1;
double q=(p-lo)/(hi-lo)*bins;if(!MathIsValidNumber(q))return -1;
int b=(int)MathFloor(q);return MathMax(0,MathMin(bins-1,b));
}
// Contract: rates is chronological (oldest at index 0). Computes TR for bars [start..start+period-1], each against rates[i-1].close. start must be >=1. SMA, not Wilder.
bool ATR_SMA(const MqlRates &rates[],const int start,const int period,double &out){
int n=ArraySize(rates);out=0;
// Subtraction avoids overflowing start+period before checking bounds.
if(period<1||start<1||start>n||period>n-start)return false;
if(!QSMC_ValidateRates(rates,start+period))return false;
double sum=0;
for(int i=start;i<start+period;i++){double tr=TrueRange(rates[i].high,rates[i].low,rates[i-1].close);if(!MathIsValidNumber(tr)||!MathIsValidNumber(sum+tr))return false;sum+=tr;}
out=sum/period;return true;
}
// Read-only prefix operation despite the legacy mutable array signature.
// Invalid input returns the existing 0 sentinel (also a valid percentile).
// p must be finite and in [0,1]; never silently clamp a bad parameter.
double Percentile(double &values[],const int count,const double p){
if(count<=0||count>ArraySize(values)||!MathIsValidNumber(p)||p<0||p>1)return 0;
for(int k=0;k<count;k++)if(!MathIsValidNumber(values[k]))return 0;
double a[];if(ArrayResize(a,count)!=count||ArrayCopy(a,values,0,0,count)!=count)return 0;
ArraySort(a);double q=p*(count-1);int i=(int)MathFloor(q),j=(int)MathCeil(q);
if(i==j)return a[i];
double t=q-i;
// Opposite-sign endpoints can overflow b-a even when the quantile is
// representable. Convex weighting avoids that subtraction; same-sign
// endpoints retain the legacy interpolation and its ordinary-data rounding.
if(a[i]<0&&a[j]>0)return (1-t)*a[i]+t*a[j];
return Lerp(a[i],a[j],t);
}
}
#endif
