"""Engine staging: malformed/derived failure -> same-time retry/rebuild. NOT MT5."""
import re
import unittest
from mql_subset_adapter import execute, ROOT


def object_fields(typ,expr):
    text=(ROOT/'Include/QSMC/QSMC_Types.mqh').read_text()
    body=text.split('struct '+typ+' {',1)[1].split('};',1)[0]
    body=re.sub(r'//[^\n]*','',body)
    fields=[]
    for decl in body.split(';'):
        parts=decl.strip().split(None,1)
        if len(parts)==2:
            fields.extend(x.strip() for x in parts[1].split(','))
    return ''.join('o<<"|"<<'+expr+'.'+f+';' for f in fields)

SUPPORT=r'''
std::vector<MqlRates> R(int n){std::vector<MqlRates> r(n);for(int i=0;i<n;i++){auto &b=r[i];b.time=(i+1)*300;b.open=b.close=10;b.low=9;b.high=11;b.tick_volume=1;}return r;}
void Point(MqlRates &b,double x){b.open=b.close=b.low=b.high=x;}
string State(CQSMCEngine &e){std::ostringstream o;o<<std::setprecision(17);
'''+''.join('o<<"|"<<e.'+x+';' for x in ['m_last_processed','m_bias','m_zone_bias','m_liq_bias','m_last_high','m_last_low','m_prior_high','m_prior_low','m_pdh','m_pdl','m_high_event','m_low_event','m_high_class','m_low_class','m_last_structure_event','m_last_structure_time'])+r'''
auto high=e.m_prev_high_sw,low=e.m_prev_low_sw;
'''+object_fields('QSMC_Swing','high')+object_fields('QSMC_Swing','low')+r'''
o<<"|"<<e.m_signals.count<<"|"<<e.m_signals.seq<<"|"<<e.m_signals.last_evaluation_time;
for(int i=0;i<e.SignalCount();i++){auto x=e.SignalAt(i);
'''+object_fields('QSMC_Signal','x')+r'''}
o<<"|"<<e.m_zones.count<<"|"<<e.m_zones.seq<<"|"<<e.m_zones.last_evaluation_time<<"|"<<e.m_zones.last_decay_time;
for(int i=0;i<e.ZoneCount();i++){auto x=e.ZoneAt(i);
'''+object_fields('QSMC_Zone','x')+r'''}
o<<"|"<<e.m_liquidity.count<<"|"<<e.m_liquidity.seq<<"|"<<e.m_liquidity.last_evaluation_time;
for(int i=0;i<e.LevelCount();i++){auto x=e.LevelAt(i);
'''+object_fields('QSMC_LiquidityLevel','x')+r'''}return o.str();}
'''

class EngineTransactions(unittest.TestCase):
    def test_late_registry_arithmetic_failure_rolls_back_entire_engine_and_input_stage(self):
        r=execute('Include/QSMC/QSMC_SvpEngine.mqh',SUPPORT+r'''
int main(){CQSMCEngine e;QSMC_EngineParams p;QSMC_DefaultEngineParams(p);auto r=R(41);
e.m_signals.Register(QSMC_BIAS_BULL,90,100,DBL_MAX,0,0);e.Process(r,40,p);auto before=State(e);
SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);s.asof=123;s.narrative="unchanged";Point(r[40],-DBL_MAX);
bool bad=e.Process(r,41,p,s);bool atomic=!bad&&State(e)==before&&s.asof==123&&s.narrative=="unchanged";
r=R(41);bool good=e.Process(r,41,p,s);auto saved=State(e);auto saved_asof=s.asof;bool duplicate=e.Process(r,41,p,s);
CQSMCEngine rebuilt;rebuilt.m_signals.Register(QSMC_BIAS_BULL,90,100,DBL_MAX,0,0);rebuilt.Process(r,41,p);
std::cout<<atomic<<" "<<good<<" "<<(!duplicate&&State(e)==saved&&s.asof==saved_asof)<<" "<<(State(rebuilt)==State(e))<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1 1 1 1')

    def test_target_overflow_after_liquidity_transition_cannot_commit_any_state(self):
        r=execute('Include/QSMC/QSMC_SvpEngine.mqh',SUPPORT+r'''
int main(){CQSMCEngine e;auto r=R(41);QSMC_EngineParams p;QSMC_DefaultEngineParams(p);e.Process(r,40,p);e.m_liquidity.Add(10,true,11900,12000);auto before=State(e);
p.equal_tolerance=1e308;Point(r[40],1e308);bool bad=e.Process(r,41,p);bool atomic=!bad&&State(e)==before;
p.equal_tolerance=.1;r=R(41);bool good=e.Process(r,41,p);std::cout<<atomic<<" "<<good<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1 1')

    def test_expiry_overflow_and_partial_prefix_do_not_consume_timestamp(self):
        text=(ROOT/'Include/QSMC/QSMC_SvpEngine.mqh').read_text()
        self.assertIn('9223372036854775807',text)  # No signed-overflow baseline call.
        r=execute('Include/QSMC/QSMC_SvpEngine.mqh',SUPPORT+r'''
int main(){CQSMCEngine e;QSMC_EngineParams p;QSMC_DefaultEngineParams(p);auto r=R(2);auto before=State(e);r[1].time=9223372036854775800LL;
bool x=!e.Process(r,2,p)&&State(e)==before;bool y=!e.Process(r,3,p)&&State(e)==before;r=R(2);std::cout<<x<<" "<<y<<" "<<e.Process(r,2,p)<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1 1 1')

if __name__=='__main__':unittest.main()
