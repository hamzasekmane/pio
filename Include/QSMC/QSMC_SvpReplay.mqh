#ifndef QSMC_SVPREPLAY_MQH
#define QSMC_SVPREPLAY_MQH
#include "QSMC_Types.mqh"
class CQSMCReplay {private:int cursor;datetime previous;bool valid;public:CQSMCReplay(){cursor=0;previous=0;valid=true;}void Begin(){cursor=0;previous=0;valid=true;}bool Next(const MqlRates &r[],int n,int &index){if(cursor>=n)return false;index=cursor++;if(previous>0&&r[index].time<=previous)valid=false;previous=r[index].time;return true;}bool IsValid(){return valid;}int Position(){return cursor;}};
#endif
