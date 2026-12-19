#ifndef QSMC_SVPVOLUMEPROFILE_MQH
#define QSMC_SVPVOLUMEPROFILE_MQH
struct QSMC_VolumeProfile {double poc;double value_area_high;double value_area_low;double total_volume;int bins;bool valid;};
namespace QSMC_VolumeProfileEngine {
// Tick-volume histogram by typical-price bin; value area expands from POC toward larger adjacent bin to target fraction.
bool Build(const MqlRates &r[],int n,int bins,double value_fraction,QSMC_VolumeProfile &o){o.poc=0;o.value_area_high=0;o.value_area_low=0;o.total_volume=0;o.bins=0;o.valid=false;if(n<1||bins<2||value_fraction<=0||value_fraction>1)return false;double lo=DBL_MAX,hi=-DBL_MAX;for(int i=0;i<n;i++){lo=MathMin(lo,r[i].low);hi=MathMax(hi,r[i].high);o.total_volume+=(double)r[i].tick_volume;}if(hi<=lo||o.total_volume<=0)return false;double v[];ArrayResize(v,bins);ArrayInitialize(v,0);for(int i=0;i<n;i++){double p=(r[i].high+r[i].low+r[i].close)/3;int b=(int)MathFloor((p-lo)/(hi-lo)*bins);b=MathMax(0,MathMin(bins-1,b));v[b]+=(double)r[i].tick_volume;}int poc=0;for(int b=1;b<bins;b++)if(v[b]>v[poc])poc=b;double target=o.total_volume*value_fraction,covered=v[poc];int left=poc,right=poc;while(covered<target&&(left>0||right<bins-1)){double lv=left>0?v[left-1]:-1,rv=right<bins-1?v[right+1]:-1;if(rv>lv){right++;covered+=MathMax(0,rv);}else{left--;covered+=MathMax(0,lv);}}double step=(hi-lo)/bins;o.poc=lo+(poc+0.5)*step;o.value_area_low=lo+left*step;o.value_area_high=lo+(right+1)*step;o.bins=bins;o.valid=true;return true;}
}
#endif
