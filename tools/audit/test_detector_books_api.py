"""Zone/liquidity detector-store raw transactions; host bridge, NOT native MQL5."""
import unittest
from mql_subset_adapter import execute, ROOT

BARS=r'''
MqlRates B(datetime t){MqlRates b{};b.time=t;b.open=b.close=10;b.high=11;b.low=9;b.tick_volume=1;return b;}
'''


class DetectorBooksRawSafety(unittest.TestCase):
    def test_zone_add_invalid_no_identity_loss_corrected_retry(self):
        r=execute('Include/QSMC/QSMC_SvpZones.mqh',r'''
int main(){int passed=0;for(int k=0;k<7;k++){CQSMCZones q;double low=9,high=11,inv=8;datetime event=90,available=100,expiry=1000;QSMC_ZoneKind kind=QSMC_ZONE_FVG;QSMC_Bias dir=QSMC_BIAS_BULL;
switch(k){case 0:low=std::nan("");break;case 1:high=INFINITY;break;case 2:inv=std::nan("");break;case 3:event=101;break;case 4:dir=(QSMC_Bias)3;break;case 5:kind=(QSMC_ZoneKind)99;break;case 6:expiry=100;break;}
bool bad=q.Add(kind,dir,event,available,low,high,inv,expiry);bool atomic=!bad&&q.Count()==0&&q.seq==0;
bool ok=q.Add(QSMC_ZONE_FVG,QSMC_BIAS_BULL,90,100,9,11,8,1000);if(atomic&&ok&&q.Get(0).id==1)passed++;}std::cout<<passed<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'7')

    def test_zone_invalid_retry_duplicate_and_stale_updates(self):
        r=execute('Include/QSMC/QSMC_SvpZones.mqh',BARS+r'''
int main(){CQSMCZones q;q.Add(QSMC_ZONE_FVG,QSMC_BIAS_BULL,90,100,9,11,8,1000);auto b=B(300);b.close=std::nan("");q.Update(b);
std::cout<<q.Get(0).touch_count<<" "<<q.Get(0).validation_time<<" ";b=B(300);q.Update(b);q.Update(b);q.Update(B(200));
std::cout<<q.Get(0).touch_count<<" "<<q.Get(0).state<<" "<<q.Get(0).validation_time<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'0 100 1 1 300')

    def test_zone_get_bounds_do_not_index_storage(self):
        source=(ROOT/'Include/QSMC/QSMC_SvpZones.mqh').read_text()
        self.assertIn('if(i>=0&&i<count)',source)
        r=execute('Include/QSMC/QSMC_SvpZones.mqh',r'''
int main(){CQSMCZones q;std::cout<<q.Get(-1).id<<" "<<q.Get(2147483647).id<<" "<<q.Count()<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'0 0 0')

    def test_liquidity_rejection_and_duplicate_identity(self):
        r=execute('Include/QSMC/QSMC_SvpLiquidity.mqh',BARS+r'''
int main(){int passed=0;for(int k=0;k<5;k++){CQSMCLiquidityBook q;double price=10,tol=0;datetime event=90,available=100;
switch(k){case 0:price=INFINITY;break;case 1:tol=std::nan("");break;case 2:tol=-1;break;case 3:event=101;break;case 4:available=0;break;}
auto id=q.Add(price,true,event,available,tol);bool atomic=id==0&&q.Count()==0&&q.seq==0;auto good=q.Add(10,true,90,100,0);auto again=q.Add(10,true,90,100,0);
if(atomic&&good==1&&again==1&&q.Get(0).touches==1)passed++;}
std::cout<<passed<<" ";CQSMCLiquidityBook q;q.Add(10,true,90,100);QSMC_SweepResult ev;auto bad=B(300);bad.high=INFINITY;
bool rejected=!q.Process(0,bad,ev)&&q.Get(0).state==QSMC_LIQ_ACTIVE;
auto good=B(300);good.close=9.5;bool retry=q.Process(0,good,ev);std::cout<<rejected<<" "<<retry<<" "<<q.Get(0).transition_time<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'5 1 1 300')

    def test_invalid_decay_leaves_strength_and_invalid_invalidation_leaves_level(self):
        r=execute('Include/QSMC/QSMC_SvpEngine.mqh',BARS+r'''
int main(){CQSMCZones q;q.Add(QSMC_ZONE_FVG,QSMC_BIAS_BULL,90,100,9,11,8);q.Decay(300,std::nan(""));
std::cout<<(q.Get(0).temporal_strength==1)<<" ";q.Decay(50,100);std::cout<<(q.Get(0).temporal_strength==1)<<" ";
CQSMCLiquidityBook l;l.Add(10,true,90,100);l.Invalidate(0,50);std::cout<<(l.Get(0).state==QSMC_LIQ_ACTIVE)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1 1')


if __name__=='__main__':unittest.main()
