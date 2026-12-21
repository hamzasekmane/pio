// Native counterpart for quote-price reference distances; compile/run UNVERIFIED.
#include <QSMC/QSMC_SignalRegistry.mqh>
void OnStart(){
QSMC_Signal x;ZeroMemory(x);x.id=1;x.level=10;x.invalidation=5;
QSMC_SignalDistances d;QSMC_ReferenceDistances(x,9,d);
Print(d.trigger_ready&&d.invalidation_ready&&d.trigger==1&&d.invalidation==4?"PASS separate trigger/invalidation distances":"FAIL reference distances");
x.invalidation=0;QSMC_ReferenceDistances(x,10.25,d);
Print(d.trigger==0.25&&!d.invalidation_ready?"PASS absent invalidation is unavailable":"FAIL absent invalidation reference");
}
