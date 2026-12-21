"""Core/FVG/OB direct inputs and repaired retry. Actual source, NOT MT5."""
import unittest
from mql_subset_adapter import execute, ROOT

SUPPORT=r'''
std::vector<MqlRates> R(){std::vector<MqlRates> r(5);for(int i=0;i<5;i++){auto &b=r[i];b.time=100*(i+1);b.open=b.close=10;b.high=11;b.low=9;b.tick_volume=1;}return r;}
'''


class StructureDetectorRawSafety(unittest.TestCase):
    def test_swing_rejects_bad_sample_without_changing_output_then_recovers(self):
        r=execute('Include/QSMC/QSMC_SvpCore.mqh',SUPPORT+r'''
int main(){auto r=R();r[2].high=15;r[1].high=std::nan("");QSMC_Swing o{};o.price=123;o.event_time=42;
bool bad=QSMC_Core::ConfirmSwing(r,2,1,1,o);std::cout<<(!bad&&o.price==123&&o.event_time==42)<<" ";r[1].high=11;
bool good=QSMC_Core::ConfirmSwing(r,2,1,1,o);auto saved=o;bool twice=QSMC_Core::ConfirmSwing(r,2,1,1,o);
std::cout<<(good&&twice&&o.price==15&&saved.price==o.price&&o.available_time==400)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1')

    def test_scalar_structure_rejects_invalid_bars_levels_enums_and_swing_prices(self):
        r=execute('Include/QSMC/QSMC_SvpCore.mqh',SUPPORT+r'''
int main(){auto r=R();auto bad=r[4];bad.open=20;auto a=QSMC_Core::StructureBreak(bad,9,true,QSMC_BIAS_NEUTRAL);
auto b=QSMC_Core::BreakAt(r[4],9,true,(QSMC_Bias)99,100);
auto c=QSMC_Core::EvaluateBreaks(bad,9,100,12,100,QSMC_BIAS_NEUTRAL);
QSMC_Swing now{},prev{};now.event_time=prev.event_time=100;now.available_time=prev.available_time=200;now.price=std::nan("");prev.price=10;
std::cout<<(a.event==QSMC_EVENT_NONE)<<" "<<(b.event==QSMC_EVENT_NONE)<<" "<<(!c.broke_high&&!c.broke_low&&c.selected.event==QSMC_EVENT_NONE)<<" "<<(QSMC_Core::ClassifySwing(now,prev)==QSMC_SWING_NONE)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1 1 1')

    def test_fvg_invalid_middle_bar_does_not_publish_zone_then_same_index_recovers(self):
        r=execute('Include/QSMC/QSMC_SvpZones.mqh',SUPPORT+r'''
int main(){auto r=R();r[2].open=r[2].close=15;r[2].high=16;r[2].low=14;r[1].low=std::nan("");QSMC_Zone o{};o.id=123;o.low=456;
bool bad=QSMC_Zones::DetectFVG(r,2,o);std::cout<<(!bad&&o.id==123&&o.low==456)<<" ";r[1].low=9;
bool good=QSMC_Zones::DetectFVG(r,2,o);std::cout<<(good&&o.low==11&&o.high==14&&o.available_time==300)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1')

    def test_ob_overflow_safe_bounds_and_corrupt_history_recovery(self):
        body=(ROOT/'Include/QSMC/QSMC_SvpZones.mqh').read_text().split('bool DetectOB(',1)[1]
        self.assertIn('lookback<1',body)  # No unsafe INT_MAX baseline addition.
        r=execute('Include/QSMC/QSMC_SvpZones.mqh',SUPPORT+r'''
int main(){auto r=R();r[2].open=10.5;r[2].close=9.5;r[4].open=12;r[4].close=13;r[4].high=14;r[4].low=11;
QSMC_Zone o{};o.id=123;o.low=456;bool bounds=!QSMC_Zones::DetectOB(r,4,-1,o)&&!QSMC_Zones::DetectOB(r,4,2147483647,o);
r[3].time=r[2].time;bool bad=QSMC_Zones::DetectOB(r,4,3,o);std::cout<<(bounds&&!bad&&o.id==123&&o.low==456)<<" ";r[3].time=400;
bool good=QSMC_Zones::DetectOB(r,4,3,o);std::cout<<(good&&o.low==9&&o.high==11&&o.event_time==300&&o.available_time==500)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1')


if __name__=='__main__':unittest.main()
