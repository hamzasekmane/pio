#ifndef QSMC_SVPSMCX_MQH
#define QSMC_SVPSMCX_MQH
#include "QSMC_Math.mqh"
// Descriptive closed-bar measurements, not calibrated directional probabilities.
struct QSMC_Features {double return_atr;double close_location;double range_percentile;double body_ratio;double acceleration_atr;double upper_wick_ratio;double lower_wick_ratio;double efficiency;int pressure_bars;};
namespace QSMC_SmcX {
bool Valid(const QSMC_Features &f){
return MathIsValidNumber(f.return_atr)&&MathIsValidNumber(f.acceleration_atr)
&&MathIsValidNumber(f.close_location)&&f.close_location>=0&&f.close_location<=1
&&MathIsValidNumber(f.range_percentile)&&f.range_percentile>=0&&f.range_percentile<=1
&&MathIsValidNumber(f.body_ratio)&&f.body_ratio>=0&&f.body_ratio<=1
&&MathIsValidNumber(f.upper_wick_ratio)&&f.upper_wick_ratio>=0&&f.upper_wick_ratio<=1
&&MathIsValidNumber(f.lower_wick_ratio)&&f.lower_wick_ratio>=0&&f.lower_wick_ratio<=1
&&MathIsValidNumber(f.efficiency)&&f.efficiency>=-1&&f.efficiency<=1
&&f.pressure_bars>=-50&&f.pressure_bars<=50;
}
bool Empty(const QSMC_Features &f){return Valid(f)&&f.return_atr==0&&f.acceleration_atr==0&&f.close_location==0&&f.range_percentile==0&&f.body_ratio==0&&f.upper_wick_ratio==0&&f.lower_wick_ratio==0&&f.efficiency==0&&f.pressure_bars==0;}
// Causal latest-bar extraction: chronological prefix ending at a closed bar.
// Atomic replacement; scaling prices AND ATR leaves normalized facts unchanged.
bool Extract(const MqlRates &r[],int n,double atr,QSMC_Features &result){
if(!QSMC_ValidateRates(r,n)||n<2||!MathIsValidNumber(atr)||atr<=0)return false;
QSMC_Features f;ZeroMemory(f);int i=n-1;
double delta=r[i].close-r[i-1].close;
if(!MathIsValidNumber(delta))return false;
f.return_atr=delta/atr;
if(!MathIsValidNumber(f.return_atr)||(f.return_atr==0&&delta!=0))return false;
if(n>=3){double prior=r[i-1].close-r[i-2].close;double change=delta-prior;
if(!MathIsValidNumber(prior)||!MathIsValidNumber(change))return false;
f.acceleration_atr=change/atr;if(!MathIsValidNumber(f.acceleration_atr)||(change!=0&&f.acceleration_atr==0))return false;}
double range=r[i].high-r[i].low;
if(range>0){f.close_location=(r[i].close-r[i].low)/range;f.body_ratio=MathAbs(r[i].close-r[i].open)/range;
f.upper_wick_ratio=(r[i].high-MathMax(r[i].open,r[i].close))/range;
f.lower_wick_ratio=(MathMin(r[i].open,r[i].close)-r[i].low)/range;}
int count=MathMin(50,n-1),below=0;
double vals[];if(ArrayResize(vals,count)!=count)return false;
for(int j=0;j<count;j++)vals[j]=r[n-count+j-1].high-r[n-count+j-1].low;
for(int j=0;j<count;j++)if(vals[j]<=range)below++;
f.range_percentile=(double)below/count;
int direction=r[i].close>r[i].open?1:(r[i].close<r[i].open?-1:0);
for(int j=i;j>=0&&i-j<50&&direction!=0;j--){int d=r[j].close>r[j].open?1:(r[j].close<r[j].open?-1:0);if(d!=direction)break;f.pressure_bars+=direction;}
int first=MathMax(0,i-10);double path=0;
for(int j=first+1;j<=i;j++){double move=r[j].close-r[j-1].close;if(!MathIsValidNumber(move)||!MathIsValidNumber(path+MathAbs(move)))return false;path+=MathAbs(move);}
double net=r[i].close-r[first].close;if(!MathIsValidNumber(net))return false;
if(path>0)f.efficiency=MathMax(-1.0,MathMin(1.0,net/path));
if(!Valid(f))return false;
result=f;return true;
}
}
#endif
