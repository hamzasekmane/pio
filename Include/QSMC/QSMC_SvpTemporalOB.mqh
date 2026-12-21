#ifndef QSMC_SVPTEMPORALOB_MQH
#define QSMC_SVPTEMPORALOB_MQH
#include "QSMC_Types.mqh"
namespace QSMC_TemporalOB {
// Half-life is elapsed seconds. Never mutate strength on an unrepresentable
// exponent; legitimate exponential underflow remains the finite weight0.
bool TryAgeWeight(datetime event_time,datetime asof,double half_life_seconds,double &out){
if(!MathIsValidNumber(half_life_seconds)||half_life_seconds<=0||event_time<=0||asof<event_time)return false;
double exponent=(double)(asof-event_time)/half_life_seconds;
if(!MathIsValidNumber(exponent))return false;
double x=MathPow(0.5,exponent);if(!MathIsValidNumber(x))return false;out=x;return true;
}
double AgeWeight(datetime event_time,datetime asof,double half_life_seconds){double out=0;TryAgeWeight(event_time,asof,half_life_seconds,out);return out;}
void ApplyDecay(QSMC_Zone &zone,datetime asof,double half_life_seconds){
if(asof<zone.available_time)return;double x=0;if(TryAgeWeight(zone.event_time,asof,half_life_seconds,x))zone.temporal_strength=x;
}
}
#endif
