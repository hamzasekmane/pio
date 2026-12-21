#ifndef QSMC_SVPVOLUMEPROFILE_MQH
#define QSMC_SVPVOLUMEPROFILE_MQH
#include "QSMC_Math.mqh"
struct QSMC_VolumeProfile {double poc;double value_area_high;double value_area_low;double total_volume;int bins;bool valid;};
namespace QSMC_VolumeProfileEngine {
// Tick-volume histogram. Stage the whole result; reject unsafe dimensions,
// nonfinite fractions or unresolvable bin geometry before allocation.
bool Build(const MqlRates &r[],int n,int bins,double value_fraction,QSMC_VolumeProfile &o){
if(!QSMC_ValidateRates(r,n)||!QSMC_ExactTickVolumes(r,n)||bins<2||bins>QSMC_MAX_PROFILE_BINS||!MathIsValidNumber(value_fraction)||value_fraction<=0||value_fraction>1)return false;
QSMC_VolumeProfile next;ZeroMemory(next);double lo=DBL_MAX,hi=-DBL_MAX;
for(int i=0;i<n;i++){lo=MathMin(lo,r[i].low);hi=MathMax(hi,r[i].high);next.total_volume+=(double)r[i].tick_volume;}
double step=0;if(!QSMC_Math::ProfileGeometry(lo,hi,bins,step)||!MathIsValidNumber(next.total_volume)||next.total_volume<=0)return false;
double v[];if(ArrayResize(v,bins)!=bins)return false;ArrayInitialize(v,0);
for(int i=0;i<n;i++){double p=0;if(!QSMC_Math::TypicalPrice(r[i],p))return false;int b=QSMC_Math::BinIndex(p,lo,hi,bins);if(b<0||b>=bins)return false;
double x=v[b]+(double)r[i].tick_volume;if(!MathIsValidNumber(x))return false;v[b]=x;}
int poc=0;for(int b=1;b<bins;b++)if(v[b]>v[poc])poc=b;
double target=next.total_volume*value_fraction,covered=v[poc];int left=poc,right=poc;
while(covered<target&&(left>0||right<bins-1)){double lv=left>0?v[left-1]:-1,rv=right<bins-1?v[right+1]:-1;if(rv>lv){right++;covered+=MathMax(0,rv);}else{left--;covered+=MathMax(0,lv);}if(!MathIsValidNumber(covered))return false;}
next.poc=lo+(poc+0.5)*step;next.value_area_low=lo+left*step;next.value_area_high=lo+(right+1)*step;
if(!MathIsValidNumber(next.poc)||!MathIsValidNumber(next.value_area_low)||!MathIsValidNumber(next.value_area_high)||next.value_area_low>next.poc||next.poc>next.value_area_high||next.value_area_low<lo||next.value_area_high>hi)return false;
next.bins=bins;next.valid=true;o=next;return true;
}
}
#endif
