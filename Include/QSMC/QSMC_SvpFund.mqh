#ifndef QSMC_SVPFUND_MQH
#define QSMC_SVPFUND_MQH
struct QSMC_FundSnapshot {datetime asof;double cot_net;double open_interest;bool cot_available;bool oi_available;};
struct QSMC_FundResult {bool available;bool stale;double normalized_cot;double oi_change;};
namespace QSMC_Fund {
// Optional caller-supplied observations only. No network/file assumptions; values are ignored when absent or stale.
bool Evaluate(const QSMC_FundSnapshot &current,const QSMC_FundSnapshot &previous,datetime now,int max_age_seconds,QSMC_FundResult &o){o.available=false;o.stale=false;o.normalized_cot=0;o.oi_change=0;if(!current.cot_available&&!current.oi_available)return false;o.stale=(max_age_seconds>0&&now-current.asof>max_age_seconds);if(o.stale)return false;if(current.cot_available)o.normalized_cot=MathMax(-1,MathMin(1,current.cot_net));if(current.oi_available&&previous.oi_available&&previous.open_interest!=0)o.oi_change=current.open_interest/previous.open_interest-1;o.available=true;return true;}
}
#endif
