"""Current closed-price distance regressions; actual source, NOT native MT5."""
import unittest
from mql_subset_adapter import execute

SETUP=r'''
std::vector<MqlRates> History(double close){std::vector<MqlRates> r(40);for(int i=0;i<40;i++){r[i].time=(i+1)*300;r[i].open=10;r[i].high=12;r[i].low=8;r[i].close=10;r[i].tick_volume=1;}r[39].close=close;return r;}
'''


class DistanceReferences(unittest.TestCase):
    def test_confirmed_registry_trigger_distance_tracks_current_closed_close(self):
        r=execute('Include/QSMC/QSMC_SvpEngine.mqh',r'''
int main(){CQSMCSignalRegistry q;q.Register(QSMC_BIAS_BULL,90,100,10,5,100000,30);q.s[0].state=QSMC_SIGNAL_CONFIRMED;q.s[0].distance=2.5;
MqlRates b{};b.time=300;b.open=b.close=9;b.high=9.5;b.low=8.5;MqlRates previous=b;previous.time=200;
q.Update(b,previous,1,.1);std::cout<<q.Get(0).distance<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_invalidation_distance_uses_same_snapshot_price_for_both_directions(self):
        r=execute('Include/QSMC/QSMC_SvpDashboard.mqh',SETUP+r'''
int main(){for(int dir=-1;dir<=1;dir+=2){CQSMCEngine e;double close=dir==1?9:11,inv=dir==1?5:15;
e.m_signals.Register((QSMC_Bias)dir,90,100,10,inv,100000);e.m_signals.s[0].state=QSMC_SIGNAL_CONFIRMED;e.m_signals.s[0].distance=2.5;
auto bars=History(close);QSMC_EngineParams p;QSMC_DefaultEngineParams(p);QSMC_MTFSnapshot mtf{};QSMC_V170Snapshot v{};
SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);QSMC_Analysis::Build(e,mtf,v,bars,40,14,p,"TEST",5,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE);
// Both views are rendered after the engine is changed: no mutable reread.
e.m_signals.s[0].invalidation=999;e.m_signals.s[0].distance=999;
QSMC_DashboardSnapshot view;QSMC_Dashboard::Build(s,view);
std::cout<<(view.invalidation_lines[0].find("invalidation_distance=4.00000")!=string::npos)<<" "<<(view.signal_lines[0].find("trigger_distance=1.00000")!=string::npos)<<"\n";}}
''',True)
        self.assertEqual(r['stdout'].splitlines(),['1 1','1 1'])

    def test_creation_distance_is_not_dblmax_and_absent_invalidation_is_na(self):
        r=execute('Include/QSMC/QSMC_SvpDashboard.mqh',SETUP+r'''
int main(){CQSMCEngine e;e.m_signals.Register(QSMC_BIAS_BULL,11900,12000,10,0,100000);
auto bars=History(10.25);QSMC_EngineParams p;QSMC_DefaultEngineParams(p);QSMC_MTFSnapshot mtf{};QSMC_V170Snapshot v{};
SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);QSMC_Analysis::Build(e,mtf,v,bars,40,14,p,"TEST",5,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE);
QSMC_DashboardSnapshot view;QSMC_Dashboard::Build(s,view);
std::cout<<(view.signal_lines[0].find("trigger_distance=0.25000")!=string::npos)<<" "<<(view.signal_lines[0].find("invalidation_distance=n/a")!=string::npos)<<" "<<view.invalidation_count<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1 1 0')


if __name__=='__main__':unittest.main()
