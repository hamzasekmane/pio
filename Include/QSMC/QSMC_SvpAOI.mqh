#ifndef QSMC_SVPAOI_MQH
#define QSMC_SVPAOI_MQH
#include "QSMC_Types.mqh"
struct QSMC_AOIResult {bool found;int zone_index;double distance;double score;};
namespace QSMC_AOI {
// Select nearest active/touched zone. Validate every consumed candidate, not
// just the winner, and commit once so a late invalid candidate cannot leak.
bool Nearest(const QSMC_Zone &zones[],int n,double price,double scale,QSMC_AOIResult &o){
if(n<0||n>ArraySize(zones)||!MathIsValidNumber(price)||!MathIsValidNumber(scale)||scale<=0)return false;
QSMC_AOIResult next;next.found=false;next.zone_index=-1;next.distance=DBL_MAX;next.score=0;
for(int i=0;i<n;i++){
if(zones[i].state<QSMC_ZONE_ACTIVE||zones[i].state>QSMC_ZONE_EXPIRED)return false;
if(zones[i].state>=QSMC_ZONE_MITIGATED)continue;
if(!MathIsValidNumber(zones[i].low)||!MathIsValidNumber(zones[i].high)||zones[i].low>zones[i].high||!MathIsValidNumber(zones[i].temporal_strength)||zones[i].temporal_strength<0||zones[i].temporal_strength>1)return false;
double d=price<zones[i].low?zones[i].low-price:(price>zones[i].high?price-zones[i].high:0);
if(!MathIsValidNumber(d)||!MathIsValidNumber(d/scale))return false;
double score=MathExp(-d/scale)*zones[i].temporal_strength;
if(!MathIsValidNumber(score))return false;
if(!next.found||d<next.distance){next.found=true;next.zone_index=i;next.distance=d;next.score=score;}
}
if(!next.found)return false;o=next;return true;
}
// Nearest eligible reference PER SIDE, not a new predictive score. Distance
// first; ties prefer fewer visits, newer availability, then stable lower id.
// True+found=false is valid absence. False preserves output on invalid input.
bool Reference(const QSMC_Zone &zones[],const int n,const double price,const QSMC_Bias direction,const datetime asof,QSMC_AOIResult &result){
if(n<0||n>ArraySize(zones)||!MathIsValidNumber(price)||asof<=0||(direction!=QSMC_BIAS_BULL&&direction!=QSMC_BIAS_BEAR))return false;
QSMC_AOIResult next;next.found=false;next.zone_index=-1;next.distance=0;next.score=0;
for(int i=0;i<n;i++){
if(!QSMC_ValidZoneFacts(zones[i]))return false;
if(zones[i].direction!=direction||zones[i].state>=QSMC_ZONE_MITIGATED||zones[i].available_time>asof||(zones[i].expiry_time>0&&zones[i].expiry_time<=asof))continue;
double distance=price<zones[i].low?zones[i].low-price:(price>zones[i].high?price-zones[i].high:0);
if(!MathIsValidNumber(distance))return false;
bool choose=!next.found||distance<next.distance;
if(next.found&&distance==next.distance){int k=next.zone_index;
choose=zones[i].touch_count<zones[k].touch_count||(zones[i].touch_count==zones[k].touch_count&&(zones[i].available_time>zones[k].available_time||(zones[i].available_time==zones[k].available_time&&zones[i].id<zones[k].id)));}
if(choose){next.found=true;next.zone_index=i;next.distance=distance;next.score=0;}
}
result=next;return true;
}

}
#endif
