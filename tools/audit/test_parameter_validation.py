"""Source-bridge safety regressions. NOT native MQL5 or broker validation."""
import unittest
from mql_subset_adapter import ROOT, execute
from test_calculation_freshness import MOCKS


class ParameterValidation(unittest.TestCase):
    def test_oninit_rejects_bad_inputs_and_preserves_legacy_disable_values(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',r'''
void Defaults(){SwingLeft=3;SwingRight=3;ATRPeriod=14;EqualLevelTolerancePoints=10;ApproachDistancePoints=20;SignalExpiryBars=24;MTFContextBars=120;MaxHistoricalZones=30;ZoneExtendBars=12;TemporalHalfLifeDays=7;}
int main(){int rejected=0;
for(int k=0;k<14;k++){Defaults();switch(k){
case 0:SwingLeft=-3;break;case 1:SwingRight=-1;break;case 2:ATRPeriod=0;break;
case 3:EqualLevelTolerancePoints=-1;break;case 4:ApproachDistancePoints=-1;break;
case 5:SignalExpiryBars=0;break;case 6:MTFContextBars=0;break;
case 7:MaxHistoricalZones=-1;break;case 8:ZoneExtendBars=-1;break;
case 9:TemporalHalfLifeDays=std::nan("");break;case 10:ApproachDistancePoints=INFINITY;break;
case 11:SwingLeft=2147483647;break;case 12:ATRPeriod=2147483647;break;case 13:MTFContextBars=2147483647;break;}
if(OnInit()==INIT_PARAMETERS_INCORRECT)rejected++;}
Defaults();int normal=OnInit();TemporalHalfLifeDays=-1;EqualLevelTolerancePoints=0;ApproachDistancePoints=0;int disabled=OnInit();
std::cout<<rejected<<" "<<normal<<" "<<disabled<<"\n";}
''',False,MOCKS)
        self.assertEqual(r['stdout'].strip(),'14 0 0')

    def test_public_swing_api_has_negative_left_guard_before_indexing(self):
        # Do not execute the unsafe baseline path: its missing guard can
        # perform undefined/out-of-range native access. Source assertion red
        # first; safe boundary calls may run only once guard is implemented.
        core=(ROOT/'Include/QSMC/QSMC_SvpCore.mqh').read_text()
        self.assertIn('left<0',core)
        r=execute('Include/QSMC/QSMC_SvpCore.mqh',r'''
int main(){std::vector<MqlRates> r(2);QSMC_Swing out;
std::cout<<QSMC_Core::ConfirmSwing(r,-3,-3,3,out)<<" "<<QSMC_Core::ConfirmSwing(r,0,2147483647,1,out)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'0 0')


if __name__=='__main__':unittest.main()
