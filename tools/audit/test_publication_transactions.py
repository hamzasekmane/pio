"""Publication rejection/repair and real-shell staged commit under host mocks. NOT MT5."""
import unittest
from mql_subset_adapter import execute
from test_calculation_freshness import MOCKS, RUN

SETUP=r'''
std::vector<MqlRates> R(){std::vector<MqlRates> r(40);for(int i=0;i<40;i++){auto &b=r[i];b.time=(i+1)*300;b.open=b.close=10;b.low=9;b.high=11;b.tick_volume=1;}return r;}
'''

class PublicationTransactions(unittest.TestCase):
    def test_external_nonfinite_context_rejection_preserves_prior_snapshot_and_narrative(self):
        r=execute('Include/QSMC/QSMC_SvpDashboard.mqh',SETUP+r'''
int main(){auto r=R();CQSMCEngine e;QSMC_EngineParams p;QSMC_DefaultEngineParams(p);e.Process(r,40,p);QSMC_MTFSnapshot m{};QSMC_V170Snapshot v{};SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);
QSMC_Analysis::Build(e,m,v,r,40,14,p,"TEST",5,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE);auto text=QSMC_Dashboard::Render(s);auto narrative=s.narrative;auto id=s.evaluation_id;
v.valid=true;v.volume_profile.poc=INFINITY;bool bad=QSMC_Analysis::Build(e,m,v,r,40,14,p,"TEST",5,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_READY);
bool atomic=!bad&&s.published&&s.evaluation_id==id&&s.narrative==narrative&&QSMC_Dashboard::Render(s)==text;
v={};bool good=QSMC_Analysis::Build(e,m,v,r,40,14,p,"TEST",5,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE);
std::cout<<atomic<<" "<<good<<" "<<(QSMC_Dashboard::Render(s)==text)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1 1')

    def test_dashboard_and_narrative_reject_forged_nonfinite_publication_without_mutating_view(self):
        r=execute('Include/QSMC/QSMC_SvpDashboard.mqh',SETUP+r'''
int main(){auto r=R();CQSMCEngine e;QSMC_EngineParams p;QSMC_DefaultEngineParams(p);QSMC_MTFSnapshot m{};QSMC_V170Snapshot v{};SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);
QSMC_Analysis::Build(e,m,v,r,40,14,p,"TEST",5,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE);QSMC_DashboardSnapshot o{};o.price=123;s.price=std::nan("");
bool a=!QSMC_Dashboard::Build(s,o)&&o.price==123;bool b=QSMC_Narrative::Build(s).empty();std::cout<<a<<" "<<b<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1')

    def test_invalid_cast_mtf_cannot_be_published_as_a_valid_scenario(self):
        r=execute('Include/QSMC/QSMC_SvpDashboard.mqh',SETUP+r'''
int main(){auto r=R();CQSMCEngine e;QSMC_EngineParams p;QSMC_DefaultEngineParams(p);QSMC_MTFSnapshot m{};m.bias=(QSMC_Bias)99;QSMC_V170Snapshot v{};SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);
std::cout<<(!QSMC_Analysis::Build(e,m,v,r,40,14,p,"TEST",5,.01,s,QSMC_CONTEXT_READY,QSMC_CONTEXT_UNAVAILABLE)&&!s.published)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_shell_failed_publication_does_not_commit_engine_integrity_or_evaluation_clock(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',RUN+r'''
int main(){Fill();MockRun(0);auto before=State(Engine);auto clock=Engine.m_last_processed;auto evaluation=g_last_closed_time;auto integrity=Integrity.LastTime();
auto b=mock_rates.back();b.time+=300;mock_rates.push_back(b);ATRPeriod=0;MockRun(161);
bool atomic=State(Engine)==before&&Engine.m_last_processed==clock&&g_last_closed_time==evaluation&&Integrity.LastTime()==integrity;
ATRPeriod=14;MockRun(161);bool recovered=Engine.m_last_processed==mock_rates[160].time;
CQSMCEngine fresh;QSMC_EngineParams p;QSMC_InputEngineParams(p);fresh.Process(mock_rates,161,p);
std::cout<<atomic<<" "<<recovered<<" "<<(State(Engine)==State(fresh))<<"\n";}
''',True,MOCKS)
        self.assertEqual(r['stdout'].strip(),'1 1 1')

if __name__=='__main__':unittest.main()
