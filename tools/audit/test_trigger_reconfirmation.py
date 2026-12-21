"""Mirrored actual-source lifecycle regressions. Host bridge, not MT5."""
import unittest
from mql_subset_adapter import execute

SUPPORT = r'''
MqlRates B(datetime t,double close,double low,double high){MqlRates b;ZeroMemory(b);b.time=t;b.open=b.close=close;b.low=low;b.high=high;b.tick_volume=1;return b;}
MqlRates Mirror(MqlRates b,int sign){if(sign<0){double low=200-b.high;b.open=200-b.open;b.close=200-b.close;b.high=200-b.low;b.low=low;}return b;}
'''

class TriggerReconfirmation(unittest.TestCase):
    def test_retreat_retract_reconfirm_identity_and_terminal_priority(self):
        out=execute('Include/QSMC/QSMC_SignalRegistry.mqh',SUPPORT+r'''
int main(){bool ok=true;for(int sign:std::vector<int>{1,-1}){
CQSMCSignalRegistry q;auto dir=sign>0?QSMC_BIAS_BULL:QSMC_BIAS_BEAR;
auto id=q.Register(dir,10,20,100,sign>0?90:110,1000,sign>0?120:80);
auto previous=B(20,105,104,106);
auto step=[&](datetime t,double c,double lo,double hi){auto bar=B(t,c,lo,hi);q.Update(Mirror(bar,sign),Mirror(previous,sign),2,.2);previous=bar;};
step(30,101,100.5,101.5);ok=ok&&q.Get(0).state==QSMC_SIGNAL_APPROACHING;
step(40,105,104,106);ok=ok&&q.Get(0).state==QSMC_SIGNAL_WATCHING;
step(50,100.5,99.5,101);ok=ok&&q.Get(0).state==QSMC_SIGNAL_ZONE_TOUCHED;
step(60,101,100.5,101.5);ok=ok&&q.Get(0).state==QSMC_SIGNAL_WAITING_CONFIRMATION;
step(70,103,101.5,103.5);ok=ok&&q.Get(0).state==QSMC_SIGNAL_CONFIRMED&&q.Get(0).confirmation_time==70;
// Close back through trigger: historical confirmation is not current confirmation.
step(80,99,98,101);ok=ok&&q.Get(0).state!=QSMC_SIGNAL_CONFIRMED&&q.Get(0).confirmation_time==70;
// A later retouch/wait/close reconfirms the SAME identity.
step(90,100.5,99.5,101);step(100,101,100.5,101.5);step(110,103,101.5,103.5);
ok=ok&&q.Count()==1&&q.Get(0).id==id&&q.Get(0).state==QSMC_SIGNAL_CONFIRMED&&q.Get(0).confirmation_time==110;
auto same=q.Get(0);q.Update(Mirror(previous,sign),Mirror(B(100,101,100.5,101.5),sign),2,.2);
ok=ok&&q.Get(0).confirmation_time==same.confirmation_time;
// Ambiguous bar hits invalidation AND target; conservative invalidation wins.
step(120,100,89,121);ok=ok&&q.Get(0).state==QSMC_SIGNAL_INVALIDATED;
step(130,105,104,106);ok=ok&&q.Get(0).state==QSMC_SIGNAL_INVALIDATED;
}std::cout<<ok<<"\n";}
''')
        self.assertEqual(out['stdout'].strip(),'1')

    def test_waiting_retreat_requires_new_touch_and_expiry_is_terminal(self):
        out=execute('Include/QSMC/QSMC_SignalRegistry.mqh',SUPPORT+r'''
int main(){CQSMCSignalRegistry q;q.Register(QSMC_BIAS_BULL,10,20,100,90,100,120);
q.Update(B(30,100,99,101),B(20,100,99,101),2,.1);
q.Update(B(40,101,100,102),B(30,100,99,101),2,.1);
q.Update(B(50,95,94,96),B(40,101,100,102),2,.1);
bool ok=q.Get(0).state==QSMC_SIGNAL_WATCHING;
q.Update(B(60,105,104,106),B(50,95,94,96),2,.1);
ok=ok&&q.Get(0).state==QSMC_SIGNAL_WATCHING;
q.Update(B(100,100,99,101),B(60,105,104,106),2,.1);
ok=ok&&q.Get(0).state==QSMC_SIGNAL_EXPIRED&&q.Get(0).confirmation_time==0;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(out['stdout'].strip(),'1')

if __name__=='__main__':unittest.main()
