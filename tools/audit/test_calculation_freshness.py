"""Actual OnCalculate source with deterministic host mocks, NOT MetaTrader.

Only verifies control flow/state rebuild and snapshot-to-chart command data.
Timeframes reuse provided rates; it does not validate real CopyRates, native
charts, alert delivery, performance, MQL ABI or broker history semantics.
"""
import unittest
from mql_subset_adapter import ROOT, execute

MOCKS=(ROOT/'tools/audit/mql_shell_stubs.hpp').read_text()
RUN=r'''
int MockRun(int prev,bool series=false){
int n=mock_rates.size();std::vector<datetime> t(n);std::vector<double> o(n),h(n),l(n),c(n);std::vector<long> tv(n),rv(n);std::vector<int> sp(n);
for(int i=0;i<n;i++){int k=series?n-1-i:i;t[i]=mock_rates[k].time;o[i]=mock_rates[k].open;h[i]=mock_rates[k].high;l[i]=mock_rates[k].low;c[i]=mock_rates[k].close;}
ArraySetAsSeries(t,series);return OnCalculate(n,prev,t,o,h,l,c,tv,rv,sp);
}
void Fill(){mock_rates.resize(161);for(int i=0;i<161;i++){auto &b=mock_rates[i];b.time=300*(i+1);b.open=2000+i*.2+3*std::sin(i*.6);b.close=b.open+.1;b.high=b.open+1;b.low=b.open-1;b.tick_volume=1;}}
string State(CQSMCEngine &e){std::ostringstream s;s<<std::setprecision(17)<<e.StructureBias()<<" "<<e.ZoneBias()<<" "<<e.LiquidityBias()<<" "<<e.m_last_high<<" "<<e.m_last_low<<" "<<e.SignalCount()<<" "<<e.ZoneCount();
for(int i=0;i<e.SignalCount();i++){auto x=e.SignalAt(i);s<<"|"<<x.id<<" "<<x.state<<" "<<x.level<<" "<<x.invalidation<<" "<<x.event_time;}
for(int i=0;i<e.ZoneCount();i++){auto x=e.ZoneAt(i);s<<"|"<<x.id<<" "<<x.state<<" "<<x.high<<" "<<x.low<<" "<<x.event_time;}return s.str();}
'''


class CalculationFreshness(unittest.TestCase):
    def test_constant_count_new_closed_bar_processed_both_array_orientations(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',RUN+r'''
int main(){for(int series=0;series<2;series++){
Engine.Reset();Integrity.Reset();Fill();MockRun(0,series);
// Sliding window, same161 bars but the last closed timestamp advances.
auto b=mock_rates.back();b.time+=300;b.open+=.2;b.high+=.2;b.low+=.2;b.close+=.2;mock_rates.erase(mock_rates.begin());mock_rates.push_back(b);
MockRun(161,series);std::cout<<Engine.m_last_processed<<" "<<mock_rates[159].time<<"\n";}}
''',True,MOCKS)
        for line in r['stdout'].splitlines():
            processed,expected=map(int,line.split());self.assertEqual(processed,expected)

    def test_platform_full_recalculation_rebuilds_deep_history(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',RUN+r'''
int main(){Fill();MockRun(0);mock_rates[15].high+=1000;
// Platform requests complete recalculation; the last96 stamps did not change.
MockRun(0);CQSMCEngine fresh;QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
p.equal_tolerance=EqualLevelTolerancePoints*_Point;p.approach_distance=ApproachDistancePoints*_Point;p.point=_Point;
fresh.Process(mock_rates,160,p);std::cout<<(State(Engine)==State(fresh))<<"\n";}
''',True,MOCKS)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_chart_commands_only_use_snapshot_copied_prices(self):
        r=execute('Include/QSMC/QSMC_SvpChart.mqh',r'''
int main(){SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);s.published=true;s.valid=true;s.asof=600;s.history_start=300;s.period_seconds=300;s.pdh=20;s.pdl=5;s.point=.01;s.digits=5;s.available_at=900;s.price=10;s.bar.time=600;s.bar.open=s.bar.close=10;s.bar.high=11;s.bar.low=9;s.previous=s.bar;s.previous.time=300;
ArrayResize(s.levels,1);auto &lv=s.levels[0];lv.id=99;lv.price=12.5;lv.event_time=300;lv.available_time=300;lv.touches=1;lv.state=QSMC_LIQ_ACTIVE;
CQSMCChart chart;chart.SetPrefix("OWN_");mock_objects["OTHER"]={1,2};chart.Render(s,false,0,0);
std::cout<<mock_objects["OWN_L_L99"][0]<<" "<<mock_objects["OWN_L_PDH"][0]<<" "<<mock_objects["OWN_L_PDL"][0]<<" "<<mock_objects.count("OTHER")<<"\n";}
''',False,MOCKS)
        self.assertEqual(r['stdout'].strip(),'12.5 20 5 1')


if __name__=='__main__':unittest.main()
