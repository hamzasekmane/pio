"""View reuse and last-mile invalid arithmetic rejection; NOT native MT5."""
import unittest
from mql_subset_adapter import execute, ROOT
from test_calculation_freshness import MOCKS
from test_publication_transactions import SETUP

class ViewReuseSafety(unittest.TestCase):
    def test_snapshot_reuse_does_not_retain_removed_aoi(self):
        r=execute('Include/QSMC/QSMC_SvpDashboard.mqh',SETUP+r'''
int main(){auto r=R();CQSMCEngine e;e.m_zones.Add(QSMC_ZONE_FVG,QSMC_BIAS_BULL,90,100,9,11,8);QSMC_EngineParams p;QSMC_DefaultEngineParams(p);QSMC_MTFSnapshot m{};QSMC_V170Snapshot v{};SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);
bool a=QSMC_Analysis::Build(e,m,v,r,40,14,p,"TEST",5,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE)&&s.aoi.found;e.m_zones.Clear();bool b=QSMC_Analysis::Build(e,m,v,r,40,14,p,"TEST",5,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE);
std::cout<<a<<" "<<(b&&!s.aoi.found&&s.aoi.zone_index==-1&&s.zones.empty())<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1 1')

    def test_forged_aoi_index_and_nonfinite_raw_dashboard_view_reject(self):
        r=execute('Include/QSMC/QSMC_SvpDashboard.mqh',SETUP+r'''
int main(){auto r=R();CQSMCEngine e;QSMC_EngineParams p;QSMC_DefaultEngineParams(p);QSMC_MTFSnapshot m{};QSMC_V170Snapshot v{};SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);QSMC_Analysis::Build(e,m,v,r,40,14,p,"TEST",5,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE);s.aoi.found=true;s.aoi.zone_index=2147483647;
QSMC_DashboardSnapshot view{};view.price=123;bool a=!QSMC_Dashboard::Build(s,view)&&view.price==123;view.price=INFINITY;
std::cout<<a<<" "<<(QSMC_Dashboard::Render(view).find("unavailable")!=string::npos)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1')

    def test_chart_rejects_nonfinite_input_before_object_mutation(self):
        r=execute('Include/QSMC/QSMC_SvpChart.mqh',r'''
int main(){CQSMCChart chart;chart.SetPrefix("OWN_");mock_objects["OWN_existing"]={1,2};
bool a=!chart.DrawZone(1,100,std::nan(""),200,11,clrDimGray)&&mock_objects.size()==1;
bool b=!chart.DrawLevel("X",100,INFINITY,200,INFINITY,clrGray)&&mock_objects.size()==1;
SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);s.valid=s.published=true;s.price=std::nan("");bool c=!chart.Render(s,false,0,0)&&mock_objects.size()==1;
std::cout<<a<<" "<<b<<" "<<c<<"\n";}
''',False,MOCKS)
        self.assertEqual(r['stdout'].strip(),'1 1 1')

    def test_zone_end_rejects_signed_time_overflow_instead_of_wrapping(self):
        self.assertIn("9223372036854775807",(ROOT/"Include/QSMC/QSMC_SvpChart.mqh").read_text())
        r=execute('Include/QSMC/QSMC_SvpChart.mqh',r'''
int main(){QSMC_Zone z{};z.id=1;z.kind=QSMC_ZONE_FVG;z.state=QSMC_ZONE_ACTIVE;z.direction=QSMC_BIAS_BULL;z.event_time=90;z.available_time=z.validation_time=100;z.low=9;z.high=11;z.invalidation=8;z.temporal_strength=1;
std::cout<<(QSMC_Chart::ZoneEnd(z,9223372036854775800LL,300,10)==0)<<"\n";}
''',False,MOCKS)
        self.assertEqual(r['stdout'].strip(),'1')

if __name__=='__main__':unittest.main()
