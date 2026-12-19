#ifndef QSMC_SVPFAST_MQH
#define QSMC_SVPFAST_MQH
#include "QSMC_Types.mqh"
class CQSMCFastCursor {private:datetime last;public:CQSMCFastCursor(){last=0;}void Reset(){last=0;}datetime Last(){return last;}int FirstUnprocessed(const MqlRates &r[],int n){if(n<1)return 0;int i=0;while(i<n&&r[i].time<=last)i++;return i;}bool Commit(datetime t){if(t<=last)return false;last=t;return true;}};
#endif
