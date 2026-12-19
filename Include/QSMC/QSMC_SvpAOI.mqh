#ifndef QSMC_SVPAOI_MQH
#define QSMC_SVPAOI_MQH
#include "QSMC_Types.mqh"
struct QSMC_AOIResult {bool found;int zone_index;double distance;double score;};
namespace QSMC_AOI {
// Select nearest active/touched zone; score decays with normalized distance and rewards fresh zones.
bool Nearest(const QSMC_Zone &zones[],int n,double price,double scale,QSMC_AOIResult &o){o.found=false;o.zone_index=-1;o.distance=DBL_MAX;o.score=0;if(n<0||scale<=0)return false;for(int i=0;i<n;i++){if(zones[i].state>=QSMC_ZONE_MITIGATED)continue;double d=price<zones[i].low?zones[i].low-price:(price>zones[i].high?price-zones[i].high:0);if(d<o.distance){o.found=true;o.zone_index=i;o.distance=d;o.score=MathExp(-d/scale)*zones[i].temporal_strength;}}return o.found;}
}
#endif
