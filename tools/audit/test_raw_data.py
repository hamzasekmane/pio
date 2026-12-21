"""Malformed-history/NaN rejection via actual source bridge, NOT native MT5."""
import unittest
from mql_subset_adapter import execute, ROOT
from test_calculation_freshness import MOCKS, RUN

BARS=r'''
std::vector<MqlRates> Bars(){std::vector<MqlRates> r(40);for(int i=0;i<40;i++){auto &b=r[i];b.time=(i+1)*300;b.open=10;b.high=11;b.low=9;b.close=10;b.tick_volume=1;}return r;}
'''


class RawDataSafety(unittest.TestCase):
    def test_invalid_prefix_is_rejected_before_engine_mutation(self):
        r=execute('Include/QSMC/QSMC_SvpEngine.mqh',BARS+r'''
int main(){for(int k=0;k<6;k++){auto r=Bars();switch(k){
case 0:r[10].high=std::nan("");break;case 1:r[10].close=INFINITY;break;
case 2:r[10].time=r[9].time;break;case 3:r[10].high=8;break;
case 4:r[10].tick_volume=-1;break;case 5:r[10].close=50;break;}
CQSMCEngine e;QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
std::cout<<e.Process(r,40,p)<<" "<<e.m_last_processed<<" "<<e.SignalCount()<<"\n";}}
''',True)
        self.assertEqual(r['stdout'].splitlines(),['0 0 0']*6)

    def test_publication_checks_entire_prefix_not_only_last_two_bars(self):
        r=execute('Include/QSMC/QSMC_Analysis.mqh',BARS+r'''
int main(){auto bars=Bars();bars[2].open=std::nan("");CQSMCEngine e;QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
QSMC_MTFSnapshot mtf{};QSMC_V170Snapshot v{};SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);
std::cout<<QSMC_Analysis::Build(e,mtf,v,bars,40,14,p,"TEST",5,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE)<<" "<<s.valid<<" "<<s.published<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'0 0 0')

    def test_atr_nonfinite_values_fail_with_zero_output(self):
        r=execute('Include/QSMC/QSMC_Math.mqh',BARS+r'''
int main(){auto r=Bars();r[30].close=INFINITY;double atr=123;
std::cout<<QSMC_Math::ATR_SMA(r,26,14,atr)<<" "<<atr<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'0 0')

    def test_zero_atr_and_short_context_preserve_prior_output(self):
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',BARS+r'''
int main(){auto r=Bars();for(auto &b:r)b.open=b.high=b.low=b.close=10;
std::vector<MqlRates> peer;QSMC_V170Snapshot o{};o.volume_profile.poc=99;o.sessions.asia_ready=true;
bool ok=QSMC_V170::Evaluate(r,peer,40,0,14,QSMC_BIAS_NEUTRAL,QSMC_BIAS_NEUTRAL,QSMC_BIAS_NEUTRAL,o);
std::cout<<ok<<" "<<o.valid<<" "<<o.volume_profile.poc<<" "<<o.sessions.asia_ready<<"\n";
o.volume_profile.poc=99;o.sessions.asia_ready=true;
ok=QSMC_V170::Evaluate(r,peer,2,0,14,QSMC_BIAS_NEUTRAL,QSMC_BIAS_NEUTRAL,QSMC_BIAS_NEUTRAL,o);
std::cout<<ok<<" "<<o.valid<<" "<<o.volume_profile.poc<<" "<<o.sessions.asia_ready<<"\n";}
''')
        # Failed direct context builds preserve prior output; callers must check
        # the bool result rather than infer success from retained facts.
        self.assertEqual(r['stdout'].splitlines(),['0 0 99 1','0 0 99 1'])

    def test_shell_invalid_history_recovers_and_short_history_preserves_committed_view(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',RUN+r'''
int main(){Fill();double original=mock_rates[10].high;mock_rates[10].high=std::nan("");MockRun(0);
std::cout<<Engine.m_last_processed<<" ";mock_rates[10].high=original;MockRun(161);std::cout<<(Engine.m_last_processed==mock_rates[159].time)<<" ";
auto prior_text=mock_comment;int prior_output=g_last_dash_output;mock_rates.resize(2);MockRun(161);std::cout<<(mock_comment==prior_text)<<" "<<(g_last_dash_output==prior_output)<<"\n";}
''',True,MOCKS)
        self.assertEqual(r['stdout'].strip(),'0 1 1 1')

    def test_mtf_bounds_guard_precedes_index_access(self):
        # Unsafe baseline out-of-range call is not executed.
        source=(ROOT/'Include/QSMC/QSMC_SvpMTF.mqh').read_text()
        section=source[source.index('void SetLevel'):source.index('// Higher-timeframe')]
        self.assertIn('n>ArraySize(r)',section)
        r=execute('Include/QSMC/QSMC_SvpMTF.mqh',BARS+r'''
int main(){auto r=Bars();QSMC_MTFLevel o{};o.ready=true;o.bias=QSMC_BIAS_BULL;o.asof=99;
QSMC_MTF::SetLevel(o,r,100,3,3);std::cout<<o.ready<<" "<<o.bias<<" "<<o.asof<<"\n";}
''')
        # Rejected direct MTF calls retain all prior valid output fields.
        self.assertEqual(r['stdout'].strip(),'1 1 99')


if __name__=='__main__':unittest.main()
