#ifndef QSMC_SVPSMCX_MQH
#define QSMC_SVPSMCX_MQH
#include "QSMC_Math.mqh"
struct QSMC_Features {double return_atr;double close_location;double range_percentile;double body_ratio;};
namespace QSMC_SmcX {
// Causal latest-bar feature extraction; rates chronological and last element must be closed.
bool Extract(const MqlRates &r[],int n,double atr,QSMC_Features &f){f.return_atr=0;f.close_location=0;f.range_percentile=0;f.body_ratio=0;if(n<2||atr<=0)return false;int i=n-1;f.return_atr=(r[i].close-r[i-1].close)/atr;double range=r[i].high-r[i].low;if(range>0){f.close_location=(r[i].close-r[i].low)/range;f.body_ratio=MathAbs(r[i].close-r[i].open)/range;}double vals[];int count=MathMin(50,n-1);ArrayResize(vals,count);for(int j=0;j<count;j++)vals[j]=r[n-count+j-1].high-r[n-count+j-1].low;double current=range;int below=0;for(int k=0;k<count;k++)if(vals[k]<=current)below++;f.range_percentile=(double)below/count;return true;}
}
#endif
