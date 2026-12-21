"""Regression-first Phase 2 checks on actual source; NOT native MQL5."""
import unittest
from mql_subset_adapter import execute


class LiquidityRetention(unittest.TestCase):
    def test_capacity_preserves_all_active_levels(self):
        r=execute('Include/QSMC/QSMC_SvpEngine.mqh',r'''
int main(){CQSMCLiquidityBook q;for(int i=0;i<QSMC_MAX_LIQUIDITY;i++)q.Add(100+i*2,true,100+i,200+i);
auto id=q.Add(100000,true,1,2);std::cout<<id<<" "<<q.Count()<<" "<<q.Get(0).id<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'0 256 1')

    def test_compaction_mixed_retains_live_ids_in_order(self):
        r=execute('Include/QSMC/QSMC_SvpEngine.mqh',r'''
int main(){CQSMCLiquidityBook q;for(int i=0;i<QSMC_MAX_LIQUIDITY;i++)q.Add(100+i*2,true,100+i,200+i);
for(int i=1;i<QSMC_MAX_LIQUIDITY;i+=2)q.Invalidate(i,1000);
auto id=q.Add(100000,true,1001,1002);std::cout<<id<<" "<<q.Count()<<"\n";
for(int i=0;i<q.Count();i++)std::cout<<q.Get(i).id<<" "<<q.Get(i).state<<"\n";}
''')
        rows=[tuple(map(int,l.split())) for l in r['stdout'].splitlines()]
        self.assertEqual(rows[0],(257,129))
        self.assertEqual(rows[1:],[(i,0) for i in range(1,257,2)]+[(257,0)])

    def test_compaction_all_terminal_recovers_capacity(self):
        r=execute('Include/QSMC/QSMC_SvpEngine.mqh',r'''
int main(){CQSMCLiquidityBook q;for(int i=0;i<QSMC_MAX_LIQUIDITY;i++)q.Add(100+i*2,true,100+i,200+i);
for(int i=0;i<QSMC_MAX_LIQUIDITY;i++)q.Invalidate(i,1000);
auto id=q.Add(100000,true,1001,1002);std::cout<<id<<" "<<q.Count()<<" "<<q.Get(0).id<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'257 1 257')



class SnapshotAuthority(unittest.TestCase):
    def test_snapshot_preserves_all54_policy_vectors_and_freezes_views(self):
        r=execute('Include/QSMC/QSMC_SvpDashboard.mqh',r'''
int main(){
std::vector<MqlRates> bars(40);for(int i=0;i<40;i++){bars[i].time=300*(i+1);bars[i].open=10;bars[i].close=10;bars[i].high=11;bars[i].low=9;bars[i].tick_volume=1;}
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);int count=0,disagreements=0;
for(int a=-1;a<=1;a++)for(int z=-1;z<=1;z++)for(int l=-1;l<=1;l++)for(int exp=0;exp<2;exp++){
CQSMCEngine e;e.m_bias=(QSMC_Bias)a;e.m_zone_bias=(QSMC_Bias)z;e.m_liq_bias=(QSMC_Bias)l;
QSMC_MTFSnapshot mtf{};QSMC_V170Snapshot v{};v.valid=true;v.regime=exp?QSMC_REGIME_EXPANSION:QSMC_REGIME_BALANCED;
QSMC_TreeInput ti{(QSMC_Bias)a,(QSMC_Bias)z,(QSMC_Bias)l,(bool)exp};int ts=0;v.tree_bias=QSMC_Tree::Decide(ti,ts);
SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);
if(!QSMC_Analysis::Build(e,mtf,v,bars,40,14,p,"TEST",5,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_READY))return 10;
auto expected=e.Decide();if(s.decision.output!=expected.output||s.decision.bias!=expected.bias||s.decision.score!=expected.score)return 11;
if(s.diagnostic_tree_bias!=s.decision.bias)disagreements++;
if(s.confirmed_trigger_score!=0||!s.published||s.price!=10||s.price_source!="LAST_CLOSED_CLOSE")return 12;
// Mutate engine after publication: all views must still use the frozen copy.
e.m_bias=QSMC_BIAS_BEAR;e.m_zone_bias=QSMC_BIAS_BEAR;e.m_liq_bias=QSMC_BIAS_BEAR;
QSMC_DashboardSnapshot view;if(!QSMC_Dashboard::Build(s,view))return 13;
if(view.decision_output!=expected.output||view.decision_score!=expected.score)return 14;
auto text=QSMC_Dashboard::Render(s);
if(text.find("NOT SCORED")==string::npos||s.narrative.find("diagnostic")==string::npos)return 15;
count++;}
std::cout<<count<<" "<<disagreements<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'54 24')

    def test_registry_uses_shared_evaluation_price_and_rejects_published_mutation(self):
        r=execute('Include/QSMC/QSMC_SvpEngine.mqh',r'''
int main(){CQSMCSignalRegistry q;q.Register(QSMC_BIAS_BULL,90,100,10,5,10000);
SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);s.bar.time=300;s.bar.high=13;s.bar.low=12;s.bar.close=12.5;s.bar.open=12.5;s.previous=s.bar;s.previous.time=200;s.approach_distance=3;s.touch_distance=.1;
q.Update(s);std::cout<<q.Get(0).state<<" "<<q.Get(0).distance<<"\n";
s.published=true;s.bar.time=600;s.bar.low=0;q.Update(s);std::cout<<q.Get(0).state<<" "<<q.Get(0).last_update_time<<"\n";}
''')
        self.assertEqual(r['stdout'].splitlines(),['2 2.5','2 300'])

    def test_missing_context_and_failed_build_preserves_prior_atomic_publication(self):
        r=execute('Include/QSMC/QSMC_SvpDashboard.mqh',r'''
int main(){CQSMCEngine e;QSMC_MTFSnapshot mtf{};QSMC_V170Snapshot v{};QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
std::vector<MqlRates> bars(2);bars[0].time=300;bars[1].time=600;for(auto &b:bars){b.open=10;b.close=10;b.high=11;b.low=9;}
SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);
bool ok=QSMC_Analysis::Build(e,mtf,v,bars,2,14,p,"TEST",5,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE);
std::cout<<ok<<" "<<s.decision.output<<" "<<s.decision.score<<" "<<s.context_ready<<" "<<s.atr_ready<<"\n";
QSMC_DashboardSnapshot view;QSMC_Dashboard::Build(s,view);
std::cout<<view.vp_valid<<" "<<view.asia_ready<<" "<<view.poc<<"\n";
ok=QSMC_Analysis::Build(e,mtf,v,bars,0,14,p,"TEST",5,.01,s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE);
std::cout<<ok<<" "<<s.valid<<" "<<s.published<<" "<<s.price<<" "<<ArraySize(s.signals)<<"\n";
std::cout<<QSMC_Dashboard::Build(s,view)<<"\n";}
''')
        self.assertEqual(r['stdout'].splitlines(),['1 0 0 0 0','0 0 0','0 1 1 10 0','1'])

    def test_published_snapshot_preserves_all405_htf_and_fallback_outcomes(self):
        r=execute('Include/QSMC/QSMC_SvpDashboard.mqh',r'''
int main(){std::vector<MqlRates> bars(2);for(int i=0;i<2;i++){bars[i].time=(i+1)*300;bars[i].open=10;bars[i].close=10;bars[i].high=11;bars[i].low=9;}
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);int count=0;
for(int a=-1;a<=1;a++)for(int z=-1;z<=1;z++)for(int l=-1;l<=1;l++)for(int h=-1;h<=1;h++)for(int mode=0;mode<5;mode++){
CQSMCEngine e;e.m_bias=(QSMC_Bias)a;e.m_zone_bias=(QSMC_Bias)z;e.m_liq_bias=(QSMC_Bias)l;
if(mode==1)e.m_last_high=14;if(mode==2)e.m_last_low=5;
if(mode>=3){e.m_signals.Register(QSMC_BIAS_BULL,90,100,10,0,10000);if(mode==4)e.m_signals.s[0].state=QSMC_SIGNAL_CONFIRMED;}
QSMC_MTFSnapshot mtf{};mtf.d1.ready=true;mtf.d1.asof=bars.back().time;mtf.d1.bars=2;mtf.d1.bias=(QSMC_Bias)h;QSMC_MTF::Aggregate(mtf);
QSMC_V170Snapshot v{};SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);auto expected=e.Decide(mtf.bias);
if(!QSMC_Analysis::Build(e,mtf,v,bars,2,14,p,"TEST",5,.01,s,QSMC_CONTEXT_READY,QSMC_CONTEXT_UNAVAILABLE))return 1;
QSMC_DashboardSnapshot view;if(!QSMC_Dashboard::Build(s,view))return 2;
if(s.decision.output!=expected.output||s.decision.bias!=expected.bias||s.decision.score!=expected.score||view.decision_score!=expected.score||view.decision_output!=expected.output)return 3;
count++;}std::cout<<count<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'405')

    def test_live_entry_and_views_have_single_decision_boundary(self):
        from mql_subset_adapter import ROOT
        entry=(ROOT/'Indicators/QSMC_SmcVpEngine.mq5').read_text()
        self.assertEqual(entry.count('QSMC_Analysis::Build('),1)
        self.assertNotIn('Engine.Decide(',entry)
        self.assertIn('Working.Process(r,closed,p,analysis)',entry)
        self.assertIn('Engine.CommitFrom(Working)',entry)
        self.assertNotIn('bool did_process=Engine.Process(',entry)
        self.assertIn('QSMC_Dashboard::TryRender(analysis,dashboard_text)',entry)
        self.assertIn('ChartObjects.Render(analysis,',entry)
        chart=(ROOT/'Include/QSMC/QSMC_SvpChart.mqh').read_text()
        self.assertNotIn('Engine.',chart)
        self.assertNotIn('Decide(',chart)
        # Real include graph: no new snapshot/registry/narrative include cycle.
        import re
        active=[];done=set()
        def visit(file):
            self.assertNotIn(file,active)
            if file in done:return
            active.append(file)
            for kind,name in re.findall(r'^\s*#include\s*([<"])([^>"\n]+)[>"]',file.read_text(),re.M):
                target=ROOT/'Include'/name if kind=='<' else file.parent/name
                self.assertTrue(target.is_file());visit(target)
            active.pop();done.add(file)
        visit(ROOT/'Indicators/QSMC_SmcVpEngine.mq5')


if __name__=='__main__':unittest.main()
