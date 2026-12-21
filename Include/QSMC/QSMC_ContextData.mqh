#ifndef QSMC_CONTEXTDATA_MQH
#define QSMC_CONTEXTDATA_MQH
#include "QSMC_RatesValidation.mqh"
#include "QSMC_ContextOutcome.mqh"
// Acquire by the chart's historical availability cutoff, not terminal-now.
// Returned status is separate from committed payload/count. Only READY
// replaces either. A provider's expected missing/not-yet-loaded history is
// UNAVAILABLE; bad payloads/parameters/resources are REJECTED, never neutral.
QSMC_ContextOutcome QSMC_AcquireClosedContext(const string symbol,const ENUM_TIMEFRAMES frame,const int closed_want,const datetime cutoff,MqlRates &out[],int &bars){
int seconds=PeriodSeconds(frame);
if(closed_want<1||closed_want>=2147483647||seconds<=0||cutoff<=0)return QSMC_CONTEXT_REJECTED;
MqlRates acquired[];ArraySetAsSeries(acquired,false);ResetLastError();
int copied=CopyRates(symbol,frame,(datetime)(cutoff-1),closed_want+1,acquired);
if(copied<=0){
int error=GetLastError();
// Documented provider absence/not-ready conditions; unexpected errors fail
// closed. 4004 (not enough memory), in particular, is NOT optional absence.
if(error==0||error==4301||error==4302||error==4401||error==4403||error==4405)return QSMC_CONTEXT_UNAVAILABLE;
return QSMC_CONTEXT_REJECTED;
}
if(copied>ArraySize(acquired)||copied>closed_want+1)return QSMC_CONTEXT_REJECTED;
for(int i=0;i<copied;i++)if(acquired[i].time<=0||(i>0&&acquired[i].time<=acquired[i-1].time))return QSMC_CONTEXT_REJECTED;
int n=0;while(n<copied&&acquired[n].time<=cutoff-seconds)n++;
int keep=MathMin(n,closed_want),first=n-keep;
if(keep==0)return QSMC_CONTEXT_UNAVAILABLE;
MqlRates selected[];
if(ArrayResize(selected,keep)!=keep||ArrayCopy(selected,acquired,0,first,keep)!=keep||!QSMC_ValidateRates(selected,keep))return QSMC_CONTEXT_REJECTED;
// ArraySwap is allocation-free for dynamic arrays; failure (e.g. a fixed
// caller array) does not authorize replacing its previously committed facts.
if(!ArraySwap(out,selected))return QSMC_CONTEXT_REJECTED;
ArraySetAsSeries(out,false);bars=keep;return QSMC_CONTEXT_READY;
}
// Legacy count-only diagnostic adapter. New publication code must use the
// explicit outcome. Zero here never clears a previous successful payload.
int QSMC_CopyClosedContext(const string symbol,const ENUM_TIMEFRAMES frame,const int closed_want,const datetime cutoff,MqlRates &out[]){
int bars=0;return QSMC_AcquireClosedContext(symbol,frame,closed_want,cutoff,out,bars)==QSMC_CONTEXT_READY?bars:0;
}
#endif
