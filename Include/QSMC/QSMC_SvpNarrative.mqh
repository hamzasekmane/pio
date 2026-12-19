#ifndef QSMC_SVPNARRATIVE_MQH
#define QSMC_SVPNARRATIVE_MQH
#include "QSMC_Types.mqh"
namespace QSMC_Narrative {
// Concise explainable text from computed evidence; does not create or execute trades.
string Build(QSMC_Bias bias,QSMC_StructureEvent structure,bool liquidity_sweep,bool near_zone,bool expanding){string s=(bias==QSMC_BIAS_BULL?"Bullish context":(bias==QSMC_BIAS_BEAR?"Bearish context":"Neutral context"));if(structure==QSMC_EVENT_BOS)s+="; structure BOS";else if(structure==QSMC_EVENT_CHOCH)s+="; structure CHoCH";else if(structure==QSMC_EVENT_MSS)s+="; structure MSS";if(liquidity_sweep)s+="; liquidity event";if(near_zone)s+="; price near active zone";s+=(expanding?"; expansion regime":"; no confirmed expansion");return s;}
}
#endif
