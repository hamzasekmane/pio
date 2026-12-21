#ifndef QSMC_RATESVALIDATION_MQH
#define QSMC_RATESVALIDATION_MQH
#include "QSMC_Types.mqh"
// Shared boundary contract. Gaps are permitted (sessions/holidays), duplicate
// or descending times are not. No positive-price/digit-dependent heuristic.
bool QSMC_ValidPrices(const MqlRates &b){
return MathIsValidNumber(b.open)&&MathIsValidNumber(b.high)&&MathIsValidNumber(b.low)&&MathIsValidNumber(b.close)
&&b.high>=b.low&&b.open>=b.low&&b.open<=b.high&&b.close>=b.low&&b.close<=b.high
&&MathIsValidNumber(b.high-b.low);
}
// Beyond 2^53, integer tick weights can collapse distinct bins into a tie.
// Refuse that domain rather than pretending rounded votes are exact.
bool QSMC_ExactTickVolumes(const MqlRates &r[],const int n){
if(n<1||n>ArraySize(r))return false;long total=0;const long limit=9007199254740992;
for(int i=0;i<n;i++){if(r[i].tick_volume<0||r[i].tick_volume>limit-total)return false;total+=r[i].tick_volume;}return true;
}
bool QSMC_ValidHourWindow(const int start,const int end){return start>=0&&start<24&&end>=0&&end<=24;}
bool QSMC_ValidRate(const MqlRates &b){
return QSMC_ValidPrices(b)&&b.time>0&&b.tick_volume>=0&&b.real_volume>=0&&b.spread>=0;
}
bool QSMC_ValidateRates(const MqlRates &r[],const int n,const int minimum=1){
if(minimum<1||n<minimum||n>ArraySize(r))return false;
for(int i=0;i<n;i++){
if(!QSMC_ValidRate(r[i]))return false;
if(i>0&&(r[i].time<=r[i-1].time||!MathIsValidNumber(r[i].high-r[i-1].close)||!MathIsValidNumber(r[i].low-r[i-1].close)))return false;
}
return true;
}
#endif
