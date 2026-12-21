#ifndef QSMC_SVPFAST_MQH
#define QSMC_SVPFAST_MQH
#include "QSMC_RatesValidation.mqh"
class CQSMCFastCursor {
private:datetime last;
public:
CQSMCFastCursor(){last=0;}
void Reset(){last=0;}
datetime Last(){return last;}
// Empty prefix has no pending bar. Invalid prefixes use -1, never a usable
// array index. Validate even the suffix not visited by the cursor scan.
int FirstUnprocessed(const MqlRates &r[],int n){
if(n<0||n>ArraySize(r))return -1;
if(n==0)return 0;
if(!QSMC_ValidateRates(r,n))return -1;
int i=0;while(i<n&&r[i].time<=last)i++;return i;
}
bool Commit(datetime t){if(t<=last)return false;last=t;return true;}
};
#endif
