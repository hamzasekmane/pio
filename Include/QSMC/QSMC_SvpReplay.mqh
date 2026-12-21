#ifndef QSMC_SVPREPLAY_MQH
#define QSMC_SVPREPLAY_MQH
#include "QSMC_RatesValidation.mqh"
class CQSMCReplay {
private:int cursor;datetime previous;bool valid;
public:
CQSMCReplay(){cursor=0;previous=0;valid=true;}
void Begin(){cursor=0;previous=0;valid=true;}
// A failed call never consumes a position or changes the caller's index.
// IsValid describes committed replay state, not the last rejected attempt.
// Revalidate mutable caller data; cached prefix validity would miss corrections.
bool Next(const MqlRates &r[],int n,int &index){
if(n<0||n>ArraySize(r)||cursor<0||cursor>n)return false;
if(n==0)return false;
if(!QSMC_ValidateRates(r,n))return false;
if(cursor>0&&r[cursor-1].time!=previous)return false;
if(cursor==n)return false;
if(previous>0&&r[cursor].time<=previous)return false;
int next=cursor;datetime stamp=r[next].time;
index=next;cursor=next+1;previous=stamp;return true;
}
bool IsValid(){return valid;}
int Position(){return cursor;}
};
#endif
