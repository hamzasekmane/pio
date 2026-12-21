"""Final independent public-surface acceptance challenges; host bridge NOT MT5.
No prior test assertions/fixtures are modified. New predicates check internally
contradictory public views, NOT authentication of fabricated consistent data.
"""
import unittest
from mql_subset_adapter import execute
from test_transaction_fault_matrix import FAULTS, HOST, SUPPORT

ENTRY = 'Indicators/QSMC_SmcVpEngine.mq5'
FIXTURE = SUPPORT + r'''
string SnapshotSig(const SAnalysisSnapshot &s){std::ostringstream o;o<<std::setprecision(17);Pack(o,s);return o.str();}
string DashboardSig(const QSMC_DashboardSnapshot &s){std::ostringstream o;o<<std::setprecision(17);Pack(o,s);return o.str();}
bool Construct(SAnalysisSnapshot &s,QSMC_ContextOutcome m,QSMC_ContextOutcome v){QSMC_EngineParams p;QSMC_InputEngineParams(p);return QSMC_Analysis::Build(Engine,LatestMTF,LatestV170,mock_rates,160,14,p,_Symbol,5,.01,s,m,v);}
'''


class FinalPublicationAcceptance(unittest.TestCase):
    def run_source(self, body):
        return execute(ENTRY, FIXTURE + body, True, FAULTS + HOST)['stdout'].strip()

    def test_independent_transition_ledger_separates_acceptance_from_retained_display(self):
        result = self.run_source(r'''
int main(){Prepare();bool ok=true;
for(int input=0;input<2;input++)for(auto sequence:std::vector<std::vector<int>>{{1,-1,1},{1,0,1},{-1,-1,1},{0,0,1}}){
SAnalysisSnapshot snapshot;QSMC_ResetAnalysisSnapshot(snapshot);ok=ok&&Construct(snapshot,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY);
auto original=SnapshotSig(snapshot);string display=QSMC_Dashboard::Render(snapshot);auto time=snapshot.asof;int accepted=0,expected=0;
for(int next:sequence){auto before=SnapshotSig(snapshot);auto old_display=display;
auto m=(QSMC_ContextOutcome)(input==0?next:1),v=(QSMC_ContextOutcome)(input==1?next:1);
bool eligible=Construct(snapshot,m,v);
if(next==-1){ok=ok&&!eligible&&SnapshotSig(snapshot)==before&&display==old_display&&snapshot.published;}
else{expected++;ok=ok&&eligible&&snapshot.asof==time&&QSMC_Dashboard::TryRender(snapshot,display);
if(eligible)accepted++;
if(next==0){ok=ok&&snapshot.context_pending;if(input==0)ok=ok&&!snapshot.mtf_ready&&snapshot.mtf.asof==0&&snapshot.contrib_htf==0;else ok=ok&&!snapshot.context_ready&&!snapshot.volume_profile.valid;}
if(next==1)ok=ok&&SnapshotSig(snapshot)==original;
}
}
ok=ok&&accepted==expected;
}
std::cout<<ok<<"\n";}
''')
        self.assertEqual(result, '1')

    def test_leaf_outcomes_retries_and_unavailable_forwarding_not_validity_inference(self):
        result = self.run_source(r'''
int main(){Prepare();auto v=LatestV170;auto m=LatestMTF;std::ostringstream a,b;Pack(a,v);Pack(b,m);auto before_v=a.str(),before_m=b.str();std::vector<MqlRates> no_peer,none;
QSMC_EngineParams p;QSMC_InputEngineParams(p);bool ok=true;
for(int attempt=0;attempt<2;attempt++){
auto rejected_v=QSMC_V170::EvaluateOutcome(mock_rates,no_peer,160,0,0,Engine.StructureBias(),Engine.ZoneBias(),Engine.LiquidityBias(),v);
auto bad=mock_rates;bad[159].spread=-1;auto rejected_m=QSMC_MTF::EvaluateOutcome(bad,160,bad,160,bad,160,3,3,m);
std::ostringstream av,am;Pack(av,v);Pack(am,m);ok=ok&&rejected_v==QSMC_CONTEXT_REJECTED&&rejected_m==QSMC_CONTEXT_REJECTED&&av.str()==before_v&&am.str()==before_m;
SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);ok=ok&&!QSMC_Analysis::Build(Engine,m,v,mock_rates,160,14,p,_Symbol,5,.01,s,rejected_m,rejected_v)&&!s.published;
}
auto absent_v=QSMC_V170::EvaluateOutcome(mock_rates,no_peer,5,0,14,Engine.StructureBias(),Engine.ZoneBias(),Engine.LiquidityBias(),v);
auto absent_m=QSMC_MTF::EvaluateOutcome(none,0,none,0,none,0,3,3,m);
SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);ok=ok&&absent_v==QSMC_CONTEXT_UNAVAILABLE&&absent_m==QSMC_CONTEXT_UNAVAILABLE&&v.valid&&m.h1.ready;
ok=ok&&QSMC_Analysis::Build(Engine,m,v,mock_rates,160,14,p,_Symbol,5,.01,s,absent_m,absent_v)&&s.published&&!s.context_ready&&!s.mtf_ready&&s.contrib_htf==0;
auto ready_v=QSMC_V170::EvaluateOutcome(mock_rates,no_peer,160,0,14,Engine.StructureBias(),Engine.ZoneBias(),Engine.LiquidityBias(),v);
auto ready_m=QSMC_MTF::EvaluateOutcome(mock_rates,160,mock_rates,160,mock_rates,160,3,3,m);
ok=ok&&ready_v==QSMC_CONTEXT_READY&&ready_m==QSMC_CONTEXT_READY&&QSMC_Analysis::Build(Engine,m,v,mock_rates,160,14,p,_Symbol,5,.01,s,ready_m,ready_v)&&s.context_ready&&s.mtf.h1.ready;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(result, '1')

    def test_repeated_preparation_and_final_precommit_faults_preserve_shell_then_retry_at_t(self):
        result = self.run_source(r'''
int main(){bool ok=true;
for(string stage:std::vector<string>{"snapshot_constructed","dashboard_validated","dashboard_rendered","engine_precommit","integrity_precommit","before_final_commit"}){
Prepare();Advance();auto before=Committed();auto display=mock_comment;auto clock=g_last_closed_time;
for(int attempt=0;attempt<2;attempt++){audit_failure=stage;audit_seen=audit_hits=0;int result=MockRun(161);
ok=ok&&result==161&&audit_hits==1&&Committed()==before&&mock_comment==display&&g_last_closed_time==clock;}
audit_failure="";ok=ok&&MockRun(161)==162&&g_last_closed_time==mock_rates[160].time;
auto after=Committed();ok=ok&&MockRun(162)==162&&Committed()==after;
}
std::cout<<ok<<"\n";}
''')
        self.assertEqual(result, '1')

    def test_invalid_outcomes_legacy_and_both_typed_text_surfaces_refuse_new_publication(self):
        result = self.run_source(r'''
int main(){Prepare();SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);QSMC_DashboardSnapshot view{};QSMC_EngineParams p;QSMC_InputEngineParams(p);
bool ok=Construct(s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&QSMC_Dashboard::Build(s,view);auto original=SnapshotSig(s),old_view=DashboardSig(view);
for(int code:std::vector<int>{-2147483647,-1,2,2147483647}){
auto status=(QSMC_ContextOutcome)code;
ok=ok&&!Construct(s,status,QSMC_CONTEXT_READY)&&SnapshotSig(s)==original;
ok=ok&&!QSMC_Dashboard::Build(Engine,LatestMTF,LatestV170,mock_rates,160,14,view,QSMC_CONTEXT_READY,status)&&DashboardSig(view)==old_view;
auto bad=s;bad.v170_outcome=status;string text="preserved display";
ok=ok&&!QSMC_Dashboard::TryRender(bad,text)&&text=="preserved display"&&QSMC_Dashboard::Render(bad)=="QSMC: analysis unavailable";
auto raw=view;raw.mtf_outcome=status;ok=ok&&!QSMC_Dashboard::ValidView(raw)&&QSMC_Dashboard::Render(raw)=="QSMC: analysis unavailable";
}
ok=ok&&!QSMC_Analysis::Build(Engine,LatestMTF,LatestV170,mock_rates,160,14,p,_Symbol,5,.01,s)&&SnapshotSig(s)==original;
ok=ok&&!QSMC_Dashboard::Build(Engine,LatestMTF,LatestV170,mock_rates,160,14,view)&&DashboardSig(view)==old_view;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(result, '1')

    def test_raw_unavailable_dashboard_cannot_render_retained_duplicate_htf_facts(self):
        result = self.run_source(r'''
int main(){Prepare();auto bull=LatestMTF;std::vector<MqlRates> stair(120);double price=2000;auto cutoff=mock_rates[159].time;
for(int i=0;i<120;i++){auto &b=stair[i];b.time=cutoff-(120-i)*300;b.open=price;b.close=price+((i%11)>=8?-.6:1);b.low=std::min(b.open,b.close)-(b.close>=b.open?.15:.2);b.high=std::max(b.open,b.close)+(b.close>=b.open?.2:.15);b.tick_volume=1;price=b.close;}
auto ready=QSMC_MTF::Evaluate5Outcome(stair,120,stair,120,stair,120,stair,120,stair,120,3,3,bull);
QSMC_DashboardSnapshot prior{},current{};bool setup=ready==QSMC_CONTEXT_READY&&bull.bias==QSMC_BIAS_BULL;
setup=setup&&QSMC_Dashboard::Build(Engine,bull,LatestV170,mock_rates,160,14,prior,ready,QSMC_CONTEXT_READY);
setup=setup&&QSMC_Dashboard::Build(Engine,bull,LatestV170,mock_rates,160,14,current,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_READY)&&current.mtf.asof==0&&current.higher_tf==0&&current.contrib_htf==0;
auto duplicate_bias=current,duplicate_contribution=current;
duplicate_bias.higher_tf=prior.higher_tf;duplicate_contribution.contrib_htf=prior.contrib_htf;
std::cout<<setup<<" "<<QSMC_Dashboard::ValidView(duplicate_bias)<<" "<<(QSMC_Dashboard::Render(duplicate_bias)!="QSMC: analysis unavailable")<<" "<<QSMC_Dashboard::ValidView(duplicate_contribution)<<" "<<(QSMC_Dashboard::Render(duplicate_contribution)!="QSMC: analysis unavailable")<<"\n";}
''')
        self.assertEqual(result, '1 0 0 0 0',
                         'Raw Dashboard Render must reject HTF duplicates contradicting UNAVAILABLE/neutral MTF')

    def test_unavailable_snapshot_cannot_hide_pending_state_from_public_views(self):
        result = self.run_source(r'''
int main(){Prepare();SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);QSMC_DashboardSnapshot view{};
bool setup=Construct(s,QSMC_CONTEXT_UNAVAILABLE,QSMC_CONTEXT_UNAVAILABLE)&&s.context_pending&&QSMC_Dashboard::Build(s,view);auto preserved=DashboardSig(view);
auto bad=s;bad.context_pending=false;bad.unavailable_reason="";string display="prior committed display";
bool valid=QSMC_ValidSnapshotFacts(bad),accepted=QSMC_Dashboard::Build(bad,view),rendered=QSMC_Dashboard::TryRender(bad,display),narrated=!QSMC_Narrative::Build(bad).empty();
std::cout<<setup<<" "<<valid<<" "<<accepted<<" "<<rendered<<" "<<narrated<<" "<<(DashboardSig(view)==preserved&&display=="prior committed display")<<"\n";}
''')
        self.assertEqual(result, '1 0 0 0 0 1',
                         'Unavailable context cannot be represented as non-pending by an inconsistent typed snapshot')


if __name__ == '__main__':
    unittest.main()
