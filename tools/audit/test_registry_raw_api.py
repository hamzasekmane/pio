"""Direct Registry raw-safety/retry tests. Actual-source C++ bridge, NOT MT5."""
import unittest
from mql_subset_adapter import execute

SUPPORT=r'''
string State(CQSMCSignalRegistry &q){std::ostringstream o;o<<std::setprecision(17)<<q.Count()<<" "<<q.seq<<" "<<q.last_evaluation_time;
for(int i=0;i<q.Count();i++){auto x=q.Get(i);o<<"|"<<x.id<<" "<<x.state<<" "<<x.direction<<" "<<x.event_time<<" "<<x.available_time<<" "<<x.touch_time<<" "<<x.confirmation_time<<" "<<x.termination_time<<" "<<x.last_update_time<<" "<<x.level<<" "<<x.distance<<" "<<x.invalidation<<" "<<x.target<<" "<<x.expiry_time<<" "<<x.kind<<" "<<x.watching_time<<" "<<x.approaching_time<<" "<<x.waiting_time<<" "<<x.zone_low<<" "<<x.zone_high;}return o.str();}
MqlRates Bar(datetime t){MqlRates b{};b.time=t;b.open=b.close=10;b.high=11;b.low=9;b.tick_volume=1;return b;}
'''


class RegistryRawSafety(unittest.TestCase):
    def test_invalid_registration_does_not_allocate_and_corrected_same_event_recovers(self):
        r=execute('Include/QSMC/QSMC_SignalRegistry.mqh',SUPPORT+r'''
int main(){int passed=0;for(int k=0;k<15;k++){CQSMCSignalRegistry q;auto before=State(q);
QSMC_Bias dir=QSMC_BIAS_BULL;QSMC_DetectionKind kind=QSMC_DETECT_NONE;datetime event=90,available=100,expiry=1000;double level=10,inv=5,target=30,lo=0,hi=0;
switch(k){case 0:level=std::nan("");break;case 1:inv=INFINITY;break;case 2:target=-INFINITY;break;case 3:lo=std::nan("");break;case 4:hi=INFINITY;break;
case 5:dir=(QSMC_Bias)2;break;case 6:kind=(QSMC_DetectionKind)99;break;case 7:event=-1;break;case 8:available=80;break;case 9:available=0;event=0;break;
case 10:expiry=100;break;case 11:lo=11;hi=9;break;case 12:lo=20;hi=21;break;case 13:inv=11;break;case 14:target=9;break;}
auto bad=q.Register(dir,event,available,level,inv,expiry,target,kind,lo,hi);
bool atomic=bad==0&&before==State(q);auto good=q.Register(QSMC_BIAS_BULL,90,100,10,5,1000,30);
auto stable=State(q);auto again=q.Register(QSMC_BIAS_BULL,90,100,10,5,1000,30);
if(atomic&&good==1&&again==1&&q.Count()==1&&State(q)==stable)passed++;}
std::cout<<passed<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'15')

    def test_invalid_registration_cannot_compact_full_terminal_storage(self):
        r=execute('Include/QSMC/QSMC_SignalRegistry.mqh',SUPPORT+r'''
int main(){CQSMCSignalRegistry q;for(int i=0;i<QSMC_MAX_SIGNALS;i++){q.Register(QSMC_BIAS_BULL,1+i,200+i,10+i,0,10000);q.s[i].state=QSMC_SIGNAL_EXPIRED;}
auto before=State(q);auto bad=q.Register(QSMC_BIAS_BULL,500,600,std::nan(""),0,10000);
bool atomic=bad==0&&before==State(q);auto good=q.Register(QSMC_BIAS_BULL,500,600,10,0,10000);
std::cout<<atomic<<" "<<good<<" "<<q.Count()<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1 129 1')

    def test_invalid_update_has_no_partial_mutation_and_same_timestamp_retry_works(self):
        r=execute('Include/QSMC/QSMC_SignalRegistry.mqh',SUPPORT+r'''
int main(){int passed=0;for(int k=0;k<11;k++){CQSMCSignalRegistry q;q.Register(QSMC_BIAS_BULL,90,100,10,5,10000,30);auto before=State(q);
auto b=Bar(300),p=Bar(200);double approach=1,touch=.1;
switch(k){case 0:b.close=std::nan("");break;case 1:b.high=INFINITY;break;case 2:b.open=20;break;case 3:b.tick_volume=-1;break;case 4:p.time=300;break;case 5:p.time=0;break;case 6:p.high=std::nan("");break;case 7:approach=INFINITY;break;case 8:touch=std::nan("");break;case 9:approach=-1;break;case 10:touch=-1;break;}
q.Update(b,p,approach,touch);bool atomic=State(q)==before;b=Bar(300);p=Bar(200);q.Update(b,p,1,.1);
auto stable=State(q);q.Update(b,p,1,.1);
if(atomic&&q.Get(0).last_update_time==300&&q.Get(0).state==QSMC_SIGNAL_ZONE_TOUCHED&&stable==State(q))passed++;}
std::cout<<passed<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'11')

    def test_stale_new_event_rejected_but_duplicate_identity_and_same_time_event_allowed(self):
        r=execute('Include/QSMC/QSMC_SignalRegistry.mqh',SUPPORT+r'''
int main(){CQSMCSignalRegistry q;auto id=q.Register(QSMC_BIAS_BULL,90,100,10,5,10000,30);q.Update(Bar(300),Bar(200),1,.1);
auto before=State(q);auto stale=q.Register(QSMC_BIAS_BULL,90,200,11,5,10000,30);
std::cout<<(stale==0&&before==State(q))<<" "<<(q.Register(QSMC_BIAS_BULL,90,100,10,5,10000,30)==id)<<" ";
auto good=q.Register(QSMC_BIAS_BULL,200,300,11,5,10000,30);std::cout<<good<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1 1 2')

    def test_extreme_update_rejects_overflow_atomically_then_recovers(self):
        r=execute('Include/QSMC/QSMC_SignalRegistry.mqh',SUPPORT+r'''
int main(){CQSMCSignalRegistry q;q.Register(QSMC_BIAS_BULL,90,100,DBL_MAX,0,10000);auto before=State(q);
auto b=Bar(300),p=Bar(200);b.open=b.high=b.low=b.close=-DBL_MAX;p.open=p.high=p.low=p.close=-DBL_MAX;
q.Update(b,p,0,0);std::cout<<(before==State(q))<<" ";b.open=b.high=b.low=b.close=DBL_MAX;p.open=p.high=p.low=p.close=DBL_MAX;
q.Update(b,p,0,0);std::cout<<q.Get(0).last_update_time<<" "<<q.Get(0).distance<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1 300 0')


    def test_late_overflow_rejects_whole_batch_and_clear_resets_clock(self):
        r=execute('Include/QSMC/QSMC_SignalRegistry.mqh',SUPPORT+r'''
int main(){CQSMCSignalRegistry q;q.Register(QSMC_BIAS_BULL,90,100,0,0,0);q.Register(QSMC_BIAS_BEAR,90,100,DBL_MAX,0,0);
auto before=State(q);auto b=Bar(300),p=Bar(200);b.open=b.high=b.low=b.close=-DBL_MAX;p.open=p.high=p.low=p.close=-DBL_MAX;
q.Update(b,p,0,0);std::cout<<(before==State(q))<<" ";
q.Update(Bar(300),Bar(200),0,0);std::cout<<(q.Get(0).last_update_time==300&&q.Get(1).last_update_time==300)<<" ";
q.Clear();std::cout<<q.Register(QSMC_BIAS_BEAR,90,100,-10,0,0)<<" "<<q.Count()<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1 1 1 1')


if __name__=='__main__':unittest.main()
