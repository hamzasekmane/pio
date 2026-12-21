#ifndef QSMC_SVPMO_MQH
#define QSMC_SVPMO_MQH
#include "QSMC_Math.mqh"
struct QSMC_MOResult {double midnight_open;double distance;datetime midnight_time;bool ready;};
namespace QSMC_MO {
bool Get(const MqlRates &r[],int n,QSMC_MOResult &result){QSMC_MOResult o;ZeroMemory(o);if(!QSMC_ValidateRates(r,n))return false;o.midnight_open=0;o.distance=0;o.midnight_time=0;o.ready=false;if(n<1)return false;datetime d=QSMC_Math::DayStart(r[n-1].time);for(int i=n-1;i>=0;i--)if(r[i].time<d){o.midnight_open=r[i+1].open;o.midnight_time=r[i+1].time;o.ready=true;break;}if(o.ready)o.distance=r[n-1].close-o.midnight_open;if(!o.ready||!MathIsValidNumber(o.distance))return false;result=o;return true;}
}
#endif
