#ifndef QSMC_SVPSMT_MQH
#define QSMC_SVPSMT_MQH
#include "QSMC_RatesValidation.mqh"
struct QSMC_SMTResult {bool available;bool bullish_divergence;bool bearish_divergence;datetime event_time;double primary_change;double peer_change;};
namespace QSMC_SMT {
// Time-align by exact bar timestamps. Divergence is relative close-to-close return with opposite signs.
bool Compare(const MqlRates &primary[],const MqlRates &peer[],int lookback,QSMC_SMTResult &result){QSMC_SMTResult o;ZeroMemory(o);if(!QSMC_ValidateRates(primary,ArraySize(primary))||!QSMC_ValidateRates(peer,ArraySize(peer)))return false;o.available=false;o.bullish_divergence=false;o.bearish_divergence=false;o.event_time=0;o.primary_change=0;o.peer_change=0;int np=ArraySize(primary),nq=ArraySize(peer);if(lookback<1||np<=lookback||nq<2)return false;int p=np-1;datetime t=primary[p].time;int q=-1;for(int j=nq-1;j>=0;j--)if(peer[j].time==t){q=j;break;}if(q<lookback||primary[p-lookback].close==0||peer[q-lookback].close==0)return false;o.primary_change=primary[p].close/primary[p-lookback].close-1;o.peer_change=peer[q].close/peer[q-lookback].close-1;if(!MathIsValidNumber(o.primary_change)||!MathIsValidNumber(o.peer_change)||(o.primary_change==0&&primary[p].close!=primary[p-lookback].close)||(o.peer_change==0&&peer[q].close!=peer[q-lookback].close))return false;o.event_time=t;o.available=true;o.bullish_divergence=o.primary_change<0&&o.peer_change>0;o.bearish_divergence=o.primary_change>0&&o.peer_change<0;result=o;return true;}
}
#endif
