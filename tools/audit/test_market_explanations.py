"""Measured behavior/reference explanations, actual source, NOT native MT5."""
import unittest
from mql_subset_adapter import execute
from test_publication_transactions import SETUP

class MarketExplanations(unittest.TestCase):
    def test_behavior_is_causal_scaled_mirrored_and_transactional(self):
        r=execute('Include/QSMC/QSMC_SvpSmcX.mqh',r'''
int main(){std::vector<MqlRates> bars(12);for(int i=0;i<12;i++){auto &b=bars[i];b.time=(i+1)*300;b.open=100+i;b.close=b.open+1;b.high=b.close+.25;b.low=b.open-.5;b.tick_volume=1;}
QSMC_Features f{};bool ok=QSMC_SmcX::Extract(bars,11,2,f)&&f.pressure_bars==11&&f.efficiency==1&&f.lower_wick_ratio>f.upper_wick_ratio;
auto prefix=f;auto scaled=bars;for(auto &b:scaled){b.open*=10;b.high*=10;b.low*=10;b.close*=10;}
QSMC_Features g{};ok=ok&&QSMC_SmcX::Extract(scaled,11,20,g)&&g.return_atr==f.return_atr&&g.efficiency==f.efficiency;
auto mirror=bars;for(auto &b:mirror){auto lo=300-b.high;b.open=300-b.open;b.close=300-b.close;b.high=300-b.low;b.low=lo;}
ok=ok&&QSMC_SmcX::Extract(mirror,11,2,g)&&g.pressure_bars==-11&&g.efficiency==-1&&g.lower_wick_ratio==f.upper_wick_ratio;
bars[11].high=INFINITY;ok=ok&&QSMC_SmcX::Extract(bars,11,2,g)&&g.efficiency==prefix.efficiency;
g.efficiency=.123;ok=ok&&!QSMC_SmcX::Extract(bars,12,2,g)&&g.efficiency==.123;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_side_reference_selection_no_future_terminal_or_invalid_leak(self):
        r=execute('Include/QSMC/QSMC_SvpDashboard.mqh',r'''
int main(){CQSMCZones q;q.Add(QSMC_ZONE_OB,QSMC_BIAS_BULL,10,20,98,99,97);q.Add(QSMC_ZONE_FVG,QSMC_BIAS_BEAR,10,20,101,102,103);
std::vector<QSMC_Zone> z{q.Get(0),q.Get(1)};QSMC_AOIResult ref{};
bool ok=QSMC_AOI::Reference(z,2,100,QSMC_BIAS_BULL,30,ref)&&ref.found&&ref.zone_index==0&&ref.distance==1;
z[0].state=QSMC_ZONE_MITIGATED;ok=ok&&QSMC_AOI::Reference(z,2,100,QSMC_BIAS_BULL,30,ref)&&!ref.found&&ref.zone_index==-1;
z[0].state=QSMC_ZONE_ACTIVE;z[0].available_time=z[0].validation_time=40;ok=ok&&QSMC_AOI::Reference(z,2,100,QSMC_BIAS_BULL,30,ref)&&!ref.found;
z[1].high=INFINITY;ref.distance=123;ok=ok&&!QSMC_AOI::Reference(z,2,100,QSMC_BIAS_BEAR,30,ref)&&ref.distance==123;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_snapshot_narrative_references_and_no_stale_features(self):
        r=execute('Include/QSMC/QSMC_SvpDashboard.mqh',SETUP+r'''
int main(){auto r=R();CQSMCEngine e;e.m_zones.Add(QSMC_ZONE_OB,QSMC_BIAS_BULL,90,100,9,11,8);QSMC_EngineParams p;QSMC_DefaultEngineParams(p);QSMC_MTFSnapshot m{};QSMC_V170Snapshot v{};SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);
bool ok=QSMC_Analysis::Build(e,m,v,r,40,14,p,"XAUUSD",2,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE);
ok=ok&&s.narrative.find("Bullish reference")!=string::npos&&s.narrative.find("not a probability")!=string::npos&&s.narrative.find("unavailable")!=string::npos;
s.features.efficiency=1;QSMC_DashboardSnapshot d{};ok=ok&&!QSMC_Dashboard::Build(s,d);
std::cout<<ok<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_live_dashboard_fits_terminal_comment_budget_and_keeps_priority_facts(self):
        r=execute('Include/QSMC/QSMC_SvpDashboard.mqh',SETUP+r'''
int main(){auto r=R();CQSMCEngine e;QSMC_EngineParams p;QSMC_DefaultEngineParams(p);QSMC_MTFSnapshot m{};QSMC_V170Snapshot v{};SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);
bool ok=QSMC_Analysis::Build(e,m,v,r,40,14,p,"XAUUSD",2,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE);
string text;ok=ok&&QSMC_Dashboard::TryRender(s,text)&&text.size()<=2045&&text.find("Bullish reference")!=string::npos&&text.find("Bearish reference")!=string::npos&&text.find("NOT SCORED")!=string::npos&&text.find("available_at")!=string::npos;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

if __name__=='__main__':unittest.main()
