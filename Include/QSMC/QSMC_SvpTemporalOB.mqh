#ifndef QSMC_SVPTEMPORALOB_MQH
#define QSMC_SVPTEMPORALOB_MQH
#include "QSMC_Types.mqh"
namespace QSMC_TemporalOB {
// Exponential half-life weight. Half-life measured in elapsed seconds, not bars.
double AgeWeight(datetime event_time,datetime asof,double half_life_seconds){if(half_life_seconds<=0||asof<event_time)return 0;return MathPow(0.5,(double)(asof-event_time)/half_life_seconds);}
void ApplyDecay(QSMC_Zone &zone,datetime asof,double half_life_seconds){zone.temporal_strength=AgeWeight(zone.event_time,asof,half_life_seconds);}
}
#endif
