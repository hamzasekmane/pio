"""Context cutoff/recovery regressions on actual shell with host mocks, NOT MT5."""
import unittest
from mql_subset_adapter import execute
from test_calculation_freshness import MOCKS, RUN

SETUP=r'''
void ContextSetup(){Fill();for(auto &b:mock_rates)b.time+=10000000;
datetime cutoff=mock_rates[159].time+300;
int frames[]={PERIOD_D1,PERIOD_H4,PERIOD_H1,PERIOD_M15,PERIOD_M5};
for(int frame:frames){int seconds=PeriodSeconds(frame);auto &v=mock_tf_rates[frame];
for(int i=0;i<24;i++){MqlRates b{};b.time=cutoff-(24-i)*seconds;b.open=2000+i*.2;b.close=b.open+.1;b.high=b.open+1;b.low=b.open-1;b.tick_volume=1;v.push_back(b);}}
// Chart positional CopyRates must use chart data, not the M5 override.
mock_tf_rates.erase(PERIOD_M5);
}
'''


class ContextSynchronization(unittest.TestCase):
    def test_missing_mtf_retries_same_bar_with_backoff_and_no_late_alert(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',RUN+SETUP+r'''
int main(){ContextSetup();mock_tf_unavailable[PERIOD_H4]=true;MockRun(0);
std::cout<<LatestMTF.h4.ready<<" ";int calls=mock_copy_calls;
mock_millis+=100;MockRun(161);std::cout<<(mock_copy_calls==calls)<<" ";
mock_tf_unavailable[PERIOD_H4]=false;mock_millis+=1100;
AlertOnDecisionChange=true;g_last_dash_output=LatestMTF.bias==QSMC_BIAS_BULL?3:2;
MockRun(161);std::cout<<LatestMTF.h4.ready<<" "<<mock_alerts<<" ";
calls=mock_copy_calls;mock_millis+=2000;MockRun(161);std::cout<<(mock_copy_calls==calls)<<"\n";}
''',True,MOCKS)
        self.assertEqual(r['stdout'].strip(),'0 1 1 0 1')

    def test_context_bars_must_be_closed_by_chart_cutoff_not_terminal_now(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',RUN+SETUP+r'''
int main(){ContextSetup();auto &v=mock_tf_rates[PERIOD_H1];datetime cutoff=mock_rates[159].time+300;
auto b=v.back();b.time=cutoff;b.high+=1000;v.push_back(b);b.time+=3600;v.push_back(b);
MockRun(0);std::cout<<LatestMTF.h1.ready<<" "<<(LatestMTF.h1.asof+3600<=cutoff)<<"\n";}
''',True,MOCKS)
        self.assertEqual(r['stdout'].strip(),'1 1')

    def test_peer_recovers_without_another_chart_bar_and_uses_same_cutoff(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',RUN+SETUP+r'''
int main(){ContextSetup();PeerSymbol="PEER";mock_peer_rates=mock_rates;
mock_peer_unavailable=true;MockRun(0);std::cout<<LatestV170.smt.available<<" ";
mock_peer_unavailable=false;auto b=mock_peer_rates.back();b.time+=300;mock_peer_rates.push_back(b);b.time+=300;mock_peer_rates.push_back(b);
mock_millis+=1100;MockRun(161);std::cout<<LatestV170.smt.available<<" "<<(LatestV170.smt.event_time==mock_rates[159].time)<<"\n";}
''',True,MOCKS)
        self.assertEqual(r['stdout'].strip(),'0 1 1')


if __name__=='__main__':unittest.main()
