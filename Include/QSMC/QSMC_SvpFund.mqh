#ifndef QSMC_SVPFUND_MQH
#define QSMC_SVPFUND_MQH
struct QSMC_FundSnapshot {datetime asof;double cot_net;double open_interest;bool cot_available;bool oi_available;};
struct QSMC_FundResult {bool available;bool stale;double normalized_cot;double oi_change;};
namespace QSMC_Fund {
// Optional caller-supplied observations. Rejected/absent/stale data leaves
// the caller's previous result untouched; success is published once.
bool Evaluate(const QSMC_FundSnapshot &current,const QSMC_FundSnapshot &previous,datetime now,int max_age_seconds,QSMC_FundResult &o){
if(!current.cot_available&&!current.oi_available)return false;
if(now<=0||current.asof<=0||current.asof>now||max_age_seconds<0)return false;
if(max_age_seconds>0&&now-current.asof>max_age_seconds)return false;
if(current.cot_available&&!MathIsValidNumber(current.cot_net))return false;
if(current.oi_available&&(!MathIsValidNumber(current.open_interest)||current.open_interest<0))return false;
QSMC_FundResult next;ZeroMemory(next);
if(current.cot_available)next.normalized_cot=MathMax(-1,MathMin(1,current.cot_net));
if(current.oi_available&&previous.oi_available){
if(previous.asof<=0||previous.asof>current.asof||!MathIsValidNumber(previous.open_interest)||previous.open_interest<0)return false;
if(previous.open_interest!=0){next.oi_change=current.open_interest/previous.open_interest-1;if(!MathIsValidNumber(next.oi_change)||(next.oi_change==0&&current.open_interest!=previous.open_interest))return false;}}
next.available=true;o=next;return true;
}
}
#endif
