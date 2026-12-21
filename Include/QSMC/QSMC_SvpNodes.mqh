#ifndef QSMC_SVPNODES_MQH
#define QSMC_SVPNODES_MQH
#include "QSMC_Math.mqh"
struct QSMC_NodeResult {double poc;double hvn;double lvn;int poc_bin;};
namespace QSMC_Nodes {
// Read-only tick-volume profile. Invalid/unrepresentable geometry leaves o
// untouched; all allocations and numeric-to-index conversions are guarded.
bool Build(const MqlRates &r[],int n,int bins,QSMC_NodeResult &o){
if(!QSMC_ValidateRates(r,n)||!QSMC_ExactTickVolumes(r,n)||bins<2||bins>QSMC_MAX_PROFILE_BINS)return false;
double lo=DBL_MAX,hi=-DBL_MAX;
for(int i=0;i<n;i++){lo=MathMin(lo,r[i].low);hi=MathMax(hi,r[i].high);}
double step=0;if(!QSMC_Math::ProfileGeometry(lo,hi,bins,step))return false;
double hist[];if(ArrayResize(hist,bins)!=bins)return false;ArrayInitialize(hist,0);
for(int i=0;i<n;i++){double p=0;if(!QSMC_Math::TypicalPrice(r[i],p))return false;int b=QSMC_Math::BinIndex(p,lo,hi,bins);if(b<0||b>=bins)return false;
double v=hist[b]+(double)r[i].tick_volume;if(!MathIsValidNumber(v))return false;hist[b]=v;}
int imax=-1,imin=-1;double vmax=-1,vmin=DBL_MAX;
for(int b=0;b<bins;b++)if(hist[b]>0){if(hist[b]>vmax){vmax=hist[b];imax=b;}if(hist[b]<vmin){vmin=hist[b];imin=b;}}
if(imax<0)return false;
QSMC_NodeResult next;next.poc_bin=imax;next.poc=lo+(imax+0.5)*step;next.hvn=next.poc;next.lvn=lo+(imin+0.5)*step;
if(!MathIsValidNumber(next.poc)||!MathIsValidNumber(next.lvn)||next.poc<lo||next.poc>hi||next.lvn<lo||next.lvn>hi)return false;
o=next;return true;
}
}
#endif
