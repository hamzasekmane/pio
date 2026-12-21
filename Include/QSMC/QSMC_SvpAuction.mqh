#ifndef QSMC_SVPAUCTION_MQH
#define QSMC_SVPAUCTION_MQH
#include "QSMC_Math.mqh"
enum QSMC_AuctionState {QSMC_AUCTION_UNKNOWN=0,QSMC_AUCTION_BALANCE=1,QSMC_AUCTION_IMBALANCE_UP=2,QSMC_AUCTION_IMBALANCE_DOWN=3};
namespace QSMC_Auction {
// Practical AMT proxy: compare window range to mean true range and require close outside prior-window range for imbalance.
QSMC_AuctionState Classify(const MqlRates &r[],int n,int window,double max_balance_atr,double &result){if(!QSMC_ValidateRates(r,n))return QSMC_AUCTION_UNKNOWN;double range_atr=0;if(!MathIsValidNumber(max_balance_atr)||max_balance_atr<=0||window<2||n<=window)return QSMC_AUCTION_UNKNOWN;int s=n-window;double hi=-DBL_MAX,lo=DBL_MAX,tr=0;for(int i=s;i<n;i++){double pc=(i>0?r[i-1].close:r[i].open);double x=QSMC_Math::TrueRange(r[i].high,r[i].low,pc);if(!MathIsValidNumber(x)||!MathIsValidNumber(tr+x))return QSMC_AUCTION_UNKNOWN;tr+=x;if(i<n-1){hi=MathMax(hi,r[i].high);lo=MathMin(lo,r[i].low);}}double mean=tr/window;if(mean<=0||hi<=lo||!MathIsValidNumber(hi-lo))return QSMC_AUCTION_UNKNOWN;range_atr=(hi-lo)/mean;if(!MathIsValidNumber(range_atr)||range_atr==0)return QSMC_AUCTION_UNKNOWN;result=range_atr;if(r[n-1].close>hi&&range_atr>max_balance_atr)return QSMC_AUCTION_IMBALANCE_UP;if(r[n-1].close<lo&&range_atr>max_balance_atr)return QSMC_AUCTION_IMBALANCE_DOWN;return range_atr<=max_balance_atr?QSMC_AUCTION_BALANCE:QSMC_AUCTION_UNKNOWN;}
}
#endif
