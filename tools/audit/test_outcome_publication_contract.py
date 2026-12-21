"""Outcome-aware publication acceptance. Actual-source host bridge, NOT MT5.

Legacy red regressions are retained byte-for-byte in the independent module.
These exercise the supported explicit-outcome APIs, rather than merely disabling
legacy calls. Serialized signatures cover every declared struct field.
"""
import unittest
from mql_subset_adapter import execute
from test_transaction_fault_matrix import FAULTS, HOST, SUPPORT

ENTRY = 'Indicators/QSMC_SmcVpEngine.mq5'
HELPERS = SUPPORT + r'''
string Snap(const SAnalysisSnapshot &v){std::ostringstream s;s<<std::setprecision(17);Pack(s,v);return s.str();}
string View(const QSMC_DashboardSnapshot &v){std::ostringstream s;s<<std::setprecision(17);Pack(s,v);return s.str();}
string Context(const QSMC_V170Snapshot &v){std::ostringstream s;s<<std::setprecision(17);Pack(s,v);return s.str();}
string Frames(const QSMC_MTFSnapshot &v){std::ostringstream s;Pack(s,v);return s.str();}
bool Publish(SAnalysisSnapshot &out,QSMC_ContextOutcome m,QSMC_ContextOutcome v){QSMC_EngineParams p;QSMC_InputEngineParams(p);return QSMC_Analysis::Build(Engine,LatestMTF,LatestV170,mock_rates,160,14,p,_Symbol,5,.01,out,m,v);}
bool Dashboard(QSMC_DashboardSnapshot &out,QSMC_ContextOutcome m,QSMC_ContextOutcome v){return QSMC_Dashboard::Build(Engine,LatestMTF,LatestV170,mock_rates,160,14,out,m,v);}
'''


class OutcomePublicationContract(unittest.TestCase):
    def check(self, body, host=HOST):
        result = execute(ENTRY, HELPERS + body, True, FAULTS + host)
        self.assertEqual(result['stdout'].strip(), '1', result['stdout'])

    def test_all_checked_in_production_publication_call_sites_use_supported_arities(self):
        # No production caller may keep relying on the fail-closed migration stubs.
        import re
        from mql_subset_adapter import ROOT
        from mql5_static_check import strip_noise, split_top
        found = []
        for folder in ('Include', 'Indicators', 'Scripts'):
            for path in (ROOT / folder).rglob('*'):
                if path.suffix not in ('.mqh', '.mq5'):
                    continue
                text = strip_noise(path.read_text())
                for match in re.finditer(r'QSMC_(Analysis|Dashboard)::Build\s*\(', text):
                    start = match.end()
                    depth, end = 1, start
                    while depth:
                        self.assertLess(end, len(text))
                        depth += (text[end] == '(') - (text[end] == ')')
                        end += 1
                    count = len(split_top(text[start:end - 1]))
                    allowed = (13,) if match[1] == 'Analysis' else (2, 9)
                    self.assertIn(count, allowed, str(path.relative_to(ROOT)))
                    found.append((str(path.relative_to(ROOT)), match[1], count))
        self.assertGreaterEqual(len(found), 10)

    def test_repeated_rejection_preserves_whole_committed_snapshot_view_text_then_same_time_ready(self):
        self.check(r'''
int main(){Prepare();SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);QSMC_DashboardSnapshot d{};
bool ok=Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Dashboard(d,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY);
auto snapshot=Snap(s),view=View(d),text=QSMC_Dashboard::Render(s),context=Context(LatestV170),committed=Committed();
for(int i=0;i<3;i++){
ok=ok&&!Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_REJECTED)&&Snap(s)==snapshot;
ok=ok&&!Dashboard(d,QSMC_CONTEXT_READY,QSMC_CONTEXT_REJECTED)&&View(d)==view&&QSMC_Dashboard::Render(s)==text;
ok=ok&&!Publish(s,QSMC_CONTEXT_REJECTED,QSMC_CONTEXT_READY)&&Snap(s)==snapshot;
}
ok=ok&&Context(LatestV170)==context&&Committed()==committed;
ok=ok&&Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Snap(s)==snapshot&&Dashboard(d,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&View(d)==view;
std::cout<<ok<<"\n";}
''')

    def test_unavailable_ignores_retained_payload_and_recovers_same_timestamp_without_stale_readiness(self):
        self.check(r'''
int main(){Prepare();SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);QSMC_DashboardSnapshot d{};
bool ok=Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY);auto old=Snap(s),frames=Frames(LatestMTF),ctx=Context(LatestV170);auto clock=s.asof;
for(int i=0;i<3;i++){
ok=ok&&Publish(s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE)&&s.published&&s.asof==clock&&!s.mtf_ready&&!s.context_ready&&s.context_pending;
ok=ok&&s.mtf.bias==QSMC_BIAS_NEUTRAL&&s.contrib_htf==0&&!s.mtf.h1.ready&&s.mtf.h1.bars==0&&!s.volume_profile.valid&&s.regime==QSMC_REGIME_UNKNOWN;
ok=ok&&s.unavailable_reason.find("unavailable")!=string::npos&&s.narrative.find("context unavailable")!=string::npos;
ok=ok&&Dashboard(d,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE)&&d.mtf.bias==QSMC_BIAS_NEUTRAL&&!d.mtf.h1.ready&&!d.vp_valid;
}
ok=ok&&Frames(LatestMTF)==frames&&Context(LatestV170)==ctx;
ok=ok&&Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Snap(s)==old&&s.asof==clock;
// Feed intent can be carried as input, but a prior ready flag cannot survive absence.
s.peer_requested=true;s.peer_ready=true;
ok=ok&&Publish(s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE)&&!s.peer_ready&&s.context_pending;
ok=ok&&Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&s.peer_ready==LatestV170.smt.available;
std::cout<<ok<<"\n";}
''')

    def test_all_outcome_pairs_unknown_casts_and_invalid_ready_payloads_fail_closed(self):
        self.check(r'''
int main(){Prepare();SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);QSMC_DashboardSnapshot d{};bool ok=true;
for(int m=-2;m<=2;m++)for(int v=-2;v<=2;v++){
ok=ok&&Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Dashboard(d,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY);auto before=Snap(s),view=View(d);
bool eligible=(m==0||m==1)&&(v==0||v==1);
bool a=Publish(s,(QSMC_ContextOutcome)m,(QSMC_ContextOutcome)v),b=Dashboard(d,(QSMC_ContextOutcome)m,(QSMC_ContextOutcome)v);
ok=ok&&a==eligible&&b==eligible;if(!eligible)ok=ok&&Snap(s)==before&&View(d)==view;
}
ok=ok&&Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY);auto before=Snap(s);auto mtf=LatestMTF;auto ctx=LatestV170;
LatestV170.valid=false;ok=ok&&!Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Snap(s)==before;LatestV170=ctx;
LatestV170.context.avwap=INFINITY;ok=ok&&!Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Snap(s)==before;
// UNAVAILABLE deliberately ignores even invalid retained bytes; no neutral facts are inferred from them.
ok=ok&&Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_UNAVAILABLE)&&!s.context_ready;LatestV170=ctx;
for(int k=0;k<4;k++){LatestMTF=mtf;if(k==0)LatestMTF.bias=(mtf.bias==QSMC_BIAS_BULL?QSMC_BIAS_BEAR:QSMC_BIAS_BULL);if(k==1)LatestMTF.h1.bars=0;if(k==2)LatestMTF.h1.asof=mock_rates[159].time+300;if(k==3){LatestMTF.h1.ready=false;LatestMTF.h1.bias=QSMC_BIAS_BULL;}
auto prior=Snap(s);ok=ok&&!Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Snap(s)==prior;}
LatestMTF=mtf;
for(int k=0;k<3;k++){LatestV170=ctx;if(k==0)LatestV170.volume_profile.poc=LatestV170.volume_profile.value_area_high+1;if(k==1)LatestV170.volume_profile.total_volume=-1;if(k==2){LatestV170.sessions.asia_ready=true;LatestV170.sessions.asia_low=20;LatestV170.sessions.asia_high=10;}auto prior=Snap(s);ok=ok&&!Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Snap(s)==prior;}
LatestV170=ctx;ok=ok&&Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY);std::cout<<ok<<"\n";}
''')

    def test_snapshot_and_dashboard_after_actual_failed_acquisition_and_same_cutoff_recovery(self):
        host = HOST.replace('int GetLastError(){return 0;}', 'int GetLastError(){return acquisition_error;}').replace('void ResetLastError(){}', 'void ResetLastError(){acquisition_error=0;}').replace('if(symbol==_Symbol&&mock_tf_unavailable[frame])return -1;', 'if(symbol==_Symbol&&mock_tf_unavailable[frame]){acquisition_error=acquisition_failure;return -1;}')
        self.check(r'''
int main(){Prepare();SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);QSMC_DashboardSnapshot d{};std::vector<MqlRates> rates;int n=0;auto cutoff=mock_rates[159].time+300;
bool ok=QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,rates,n)==QSMC_CONTEXT_READY&&Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Dashboard(d,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY);auto before=Snap(s),view=View(d);auto frames=Frames(LatestMTF);
mock_tf_unavailable[PERIOD_H1]=true;acquisition_failure=4004;
auto failed=QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,rates,n);
ok=ok&&failed==QSMC_CONTEXT_REJECTED&&!Publish(s,failed,QSMC_CONTEXT_READY)&&Snap(s)==before&&!Dashboard(d,failed,QSMC_CONTEXT_READY)&&View(d)==view;
acquisition_failure=4401;failed=QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,rates,n);
ok=ok&&failed==QSMC_CONTEXT_UNAVAILABLE&&Publish(s,failed,QSMC_CONTEXT_READY)&&!s.mtf_ready&&s.mtf.asof==0&&s.contrib_htf==0;
ok=ok&&Dashboard(d,failed,QSMC_CONTEXT_READY)&&!d.mtf.h1.ready&&Frames(LatestMTF)==frames;
mock_tf_unavailable[PERIOD_H1]=false;
ok=ok&&QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,rates,n)==QSMC_CONTEXT_READY&&Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Snap(s)==before;
std::cout<<ok<<"\n";}
''', 'int acquisition_error=0,acquisition_failure=0;\n' + host)

    def test_publication_failure_after_successful_acquisition_preserves_outputs_and_allows_repeat(self):
        self.check(r'''
int main(){Prepare();SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);QSMC_DashboardSnapshot d{};std::vector<MqlRates> r;int n=0;
bool ok=QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,mock_rates[159].time+300,r,n)==QSMC_CONTEXT_READY&&Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Dashboard(d,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY);auto before=Snap(s),view=View(d),shell=Committed();
for(string stage:std::vector<string>{"snapshot_constructed","narrative_constructing"}){audit_failure=stage;audit_seen=audit_hits=0;
ok=ok&&!Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&audit_hits==1&&Snap(s)==before;audit_seen=audit_hits=0;
ok=ok&&!Dashboard(d,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&audit_hits==1&&View(d)==view;audit_failure="";
ok=ok&&Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Snap(s)==before;}
audit_failure="dashboard_validated";audit_seen=audit_hits=0;ok=ok&&!Dashboard(d,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&View(d)==view&&audit_hits==1;audit_failure="";
string text="previous committed display";audit_failure="dashboard_rendered";audit_seen=audit_hits=0;
ok=ok&&!QSMC_Dashboard::TryRender(s,text)&&text=="previous committed display";audit_failure="";
ok=ok&&Dashboard(d,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&View(d)==view&&QSMC_Dashboard::TryRender(s,text)&&text==QSMC_Dashboard::Render(s)&&Committed()==shell;
std::cout<<ok<<"\n";}
''')

    def test_tampered_snapshot_and_raw_view_cannot_escape_through_renderers(self):
        self.check(r'''
int main(){Prepare();SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);QSMC_DashboardSnapshot d{};
bool ok=Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&QSMC_Dashboard::Build(s,d);auto view=View(d);auto old=QSMC_Dashboard::Render(s);
for(int k=0;k<4;k++){auto bad=s;if(k==0)bad.v170_outcome=QSMC_CONTEXT_REJECTED;if(k==1)bad.mtf_outcome=QSMC_CONTEXT_REJECTED;if(k==2)bad.mtf_outcome=QSMC_CONTEXT_UNAVAILABLE;if(k==3)bad.v170_outcome=QSMC_CONTEXT_UNAVAILABLE;
string text="keep";ok=ok&&!QSMC_ValidSnapshotFacts(bad)&&!QSMC_Dashboard::Build(bad,d)&&View(d)==view&&!QSMC_Dashboard::TryRender(bad,text)&&text=="keep"&&QSMC_Narrative::Build(bad).empty();
CQSMCChart chart;ok=ok&&!chart.Render(bad,false,0,0);
}
for(int k=0;k<3;k++){auto bad=d;if(k==0)bad.v170_outcome=QSMC_CONTEXT_REJECTED;if(k==1)bad.mtf_outcome=QSMC_CONTEXT_UNAVAILABLE;if(k==2)bad.published=false;ok=ok&&!QSMC_Dashboard::ValidView(bad)&&QSMC_Dashboard::Render(bad).find("unavailable")!=string::npos;}
ok=ok&&QSMC_Dashboard::Render(s)==old;std::cout<<ok<<"\n";}
''')

    def test_legacy_publication_is_ineligible_even_with_valid_payload_and_retains_committed_display(self):
        self.check(r'''
int main(){Prepare();QSMC_EngineParams p;QSMC_InputEngineParams(p);SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);QSMC_DashboardSnapshot d{};
bool ok=Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Dashboard(d,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY);auto before=Snap(s),view=View(d);
for(int i=0;i<3;i++){ok=ok&&!QSMC_Analysis::Build(Engine,LatestMTF,LatestV170,mock_rates,160,14,p,_Symbol,5,.01,s)&&Snap(s)==before;
ok=ok&&!QSMC_Dashboard::Build(Engine,LatestMTF,LatestV170,mock_rates,160,14,d)&&View(d)==view;}
ok=ok&&Publish(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Snap(s)==before;
std::cout<<ok<<"\n";}
''')


if __name__ == '__main__':
    unittest.main()
