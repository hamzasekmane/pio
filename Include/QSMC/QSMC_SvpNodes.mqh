#ifndef QSMC_SVPNODES_MQH
#define QSMC_SVPNODES_MQH
struct QSMC_NodeResult {double poc;double hvn;double lvn;int poc_bin;};
namespace QSMC_Nodes {
// Tick-volume profile from typical price bins. HVN/LVN are max/min non-empty bins.
bool Build(const MqlRates &r[],int n,int bins,QSMC_NodeResult &o){o.poc=0;o.hvn=0;o.lvn=0;o.poc_bin=-1;if(n<1||bins<2)return false;double lo=DBL_MAX,hi=-DBL_MAX;for(int i=0;i<n;i++){lo=MathMin(lo,r[i].low);hi=MathMax(hi,r[i].high);}if(hi<=lo)return false;double hist[];ArrayResize(hist,bins);ArrayInitialize(hist,0);for(int i=0;i<n;i++){double p=(r[i].high+r[i].low+r[i].close)/3;int b=(int)MathFloor((p-lo)/(hi-lo)*bins);b=MathMax(0,MathMin(bins-1,b));hist[b]+=(double)r[i].tick_volume;}int imax=-1,imin=-1;double vmax=-1,vmin=DBL_MAX;for(int b=0;b<bins;b++)if(hist[b]>0){if(hist[b]>vmax){vmax=hist[b];imax=b;}if(hist[b]<vmin){vmin=hist[b];imin=b;}}if(imax<0)return false;o.poc_bin=imax;o.poc=lo+(imax+0.5)*(hi-lo)/bins;o.hvn=o.poc;o.lvn=lo+(imin+0.5)*(hi-lo)/bins;return true;}
}
#endif
