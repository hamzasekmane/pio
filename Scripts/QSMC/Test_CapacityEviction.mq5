#include <QSMC/QSMC_SignalRegistry.mqh>
#include <QSMC/QSMC_SvpZones.mqh>
#include <QSMC/QSMC_SvpLiquidity.mqh>
void OnStart(){
// Signal registry: fill to capacity while all entries are active -> policy rejects new registrations.
CQSMCSignalRegistry q;
for(int i=0;i<QSMC_MAX_SIGNALS;i++)if(q.Register(QSMC_BIAS_BULL,90+i,100+i,10+i,0,100000,0)==0){Print("FAIL signal active fill");return;}
if(q.Register(QSMC_BIAS_BULL,999,999,1,0,100000,0)!=0)Print("FAIL all-active signal registry must reject");
// Expire every entry with one update, then registration must recover.
MqlRates b,p;b.time=200000;b.high=1;b.low=0;b.close=0.5;p=b;
q.Update(b,p,1,0.1);
if(q.Get(QSMC_MAX_SIGNALS-1).state!=QSMC_SIGNAL_EXPIRED){Print("FAIL signals did not expire");return;}
ulong id=q.Register(QSMC_BIAS_BULL,1234,1235,10,0,100000,0);
if(id==0||q.Count()!=1)Print("FAIL signal registry must recover after terminal eviction");
else Print("PASS signal registry recovers after terminal eviction");
// Zone registry: fill to capacity active -> reject; invalidate all -> recover.
CQSMCZones z;
for(int j=0;j<QSMC_MAX_ZONES;j++)if(!z.Add(QSMC_ZONE_OB,QSMC_BIAS_BULL,j,0,50,60,100)){Print("FAIL zone active fill");return;}
if(z.Add(QSMC_ZONE_OB,QSMC_BIAS_BULL,9999,0,50,60,100))Print("FAIL all-active zone registry must reject");
MqlRates c;c.time=1000;c.high=95;c.low=85;c.close=90;
z.Update(c);
if(z.Get(0).state!=QSMC_ZONE_INVALID){Print("FAIL zones did not invalidate");return;}
if(!z.Add(QSMC_ZONE_OB,QSMC_BIAS_BULL,9999,0,50,60,100)||z.Count()!=1)Print("FAIL zone registry must recover after terminal eviction");
else Print("PASS zone registry recovers after terminal eviction");
// Liquidity book: fill active -> reject (existing policy); invalidate all -> recover.
CQSMCLiquidityBook lq;
for(int k=0;k<QSMC_MAX_LIQUIDITY;k++)lq.Add(100+k*2,true,100+k,200+k,0);
if(lq.Add(100000,true,1,2,0)!=0)Print("FAIL all-active liquidity book must reject");
for(int m=0;m<QSMC_MAX_LIQUIDITY;m++)lq.Invalidate(m,300);
ulong lid=lq.Add(100000,true,400,500,0);
if(lid==0||lq.Count()!=1)Print("FAIL liquidity book must recover after terminal eviction");
else Print("PASS liquidity book recovers after terminal eviction");
}
