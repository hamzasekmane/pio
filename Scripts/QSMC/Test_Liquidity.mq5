#include <QSMC/QSMC_SvpLiquidity.mqh>
void OnStart(){MqlRates b;b.high=101;b.low=98;b.close=99;if(QSMC_Liquidity::ClassifySweep(b,100,true)!=QSMC_SWEEP_REJECTION)Print("FAIL rejection");else Print("PASS rejection sweep");b.close=101;if(QSMC_Liquidity::ClassifySweep(b,100,true)!=QSMC_SWEEP_ACCEPTANCE)Print("FAIL acceptance");else Print("PASS acceptance sweep");}
