// Native counterpart to test_phase2_source.LiquidityRetention.
// Native execution is UNVERIFIED until compiled and run in MetaTrader.
#include <QSMC/QSMC_SvpLiquidity.mqh>
void OnStart(){
CQSMCLiquidityBook active,mixed,terminal;
for(int i=0;i<QSMC_MAX_LIQUIDITY;i++){
active.Add(100+i*2,true,100+i,200+i);
mixed.Add(100+i*2,true,100+i,200+i);
terminal.Add(100+i*2,true,100+i,200+i);
}
for(int i=0;i<QSMC_MAX_LIQUIDITY;i++){
if(i%2==1)mixed.Invalidate(i,1000);
terminal.Invalidate(i,1000);
}
bool ok=active.Add(100000,true,1001,1002)==0&&active.Count()==QSMC_MAX_LIQUIDITY&&active.Get(0).id==1;
Print(ok?"PASS all-active liquidity preserved":"FAIL all-active liquidity preserved");
ulong id=mixed.Add(100000,true,1001,1002);
ok=id==257&&mixed.Count()==129;
for(int i=0;i<128;i++)if(mixed.Get(i).id!=(ulong)(i*2+1)||mixed.Get(i).state!=QSMC_LIQ_ACTIVE)ok=false;
Print(ok?"PASS mixed liquidity stable surviving ids":"FAIL mixed liquidity stable surviving ids");
id=terminal.Add(100000,true,1001,1002);
ok=id==257&&terminal.Count()==1&&terminal.Get(0).id==257;
Print(ok?"PASS terminal liquidity capacity recovered":"FAIL terminal liquidity capacity recovered");
}
