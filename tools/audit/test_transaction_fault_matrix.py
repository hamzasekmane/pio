"""Adversarial real-shell boundary matrix with compile-time checkpoint injection.
C++ host control-flow proof only; not native allocation/terminal atomicity.
"""
import unittest
import re
from mql_subset_adapter import ROOT, execute
from test_calculation_freshness import MOCKS, RUN
from test_context_sync import SETUP
from transaction_state_adapter import serializers, ENGINE_SIGNATURE, SHELL_SIGNATURE, ENGINE_FIELDS

FAULTS=r'''
string audit_failure="";int audit_hits=0;int audit_occurrence=1;int audit_seen=0;int mock_audit_prints=0;
bool AuditAllow(const string &stage){if(stage==audit_failure&&++audit_seen==audit_occurrence){audit_hits++;return false;}return true;}
#define QSMC_TX_ALLOW(stage) AuditAllow(stage)
'''
# Observe Print call count instead of silently discarding it. This remains a
# host call ledger, not an Experts/Journal or operating-system audit log.
HOST=MOCKS.replace('template<class... A> void Print(A...){ }','template<class... A> void Print(A...){mock_audit_prints++;}')
SUPPORT=serializers()+ENGINE_SIGNATURE+RUN+SETUP+SHELL_SIGNATURE+r'''
void Prepare(){audit_failure="";audit_occurrence=1;audit_seen=0;Engine.Reset();Integrity.Reset();LatestMTF={};LatestV170={};g_last_dash_output=-1;g_last_closed_time=0;g_context_retry=false;g_context_retry_at=0;
mock_tf_rates.clear();mock_tf_unavailable.clear();mock_objects.clear();mock_comment="";mock_alerts=mock_audit_prints=0;mock_millis=1000;
ChartObjects.SetPrefix("TX_");AlertOnDecisionChange=true;ContextSetup();MockRun(0);}
void Advance(){auto b=mock_rates.back();b.time+=300;b.open+=.2;b.high+=.2;b.low+=.2;b.close+=.2;mock_rates.push_back(b);}
'''
STAGES=['registry_staged','engine_staged','context_staged','snapshot_constructed','narrative_constructing','dashboard_validated','dashboard_rendered','engine_precommit','integrity_precommit','before_final_commit']


ALLOC=r'''
#include <type_traits>
struct QSMC_BarStamp;struct QSMC_Signal;struct QSMC_Zone;struct QSMC_SignalDistances;struct QSMC_LiquidityLevel;
int alloc_fault=0;
template<class T> int AuditResize(std::vector<T> &v,int n){bool fail=false;
if(alloc_fault==1&&std::is_same<T,QSMC_BarStamp>::value&&n>96)fail=true;
if(alloc_fault==2&&std::is_same<T,MqlRates>::value&&n==161)fail=true;
if(alloc_fault==3&&std::is_same<T,QSMC_Zone>::value&&n>0&&n!=256)fail=true;
if(alloc_fault==4&&std::is_same<T,QSMC_Signal>::value&&n>0&&n!=128)fail=true;
if(alloc_fault==5&&std::is_same<T,QSMC_SignalDistances>::value&&n>0)fail=true;
if(alloc_fault==6&&std::is_same<T,QSMC_LiquidityLevel>::value&&n>0&&n!=256)fail=true;
if(alloc_fault==7&&std::is_same<T,QSMC_BarStamp>::value&&n==96)fail=true;
if(alloc_fault==8&&std::is_same<T,QSMC_Signal>::value&&n==128)fail=true;
if(fail){audit_hits++;return -1;}return ArrayResize(v,n);}
#define ArrayResize AuditResize
'''

class TransactionFaultMatrix(unittest.TestCase):
    def test_every_boundary_preserves_all_committed_state_then_retries_and_repeats(self):
        stages=','.join('"'+s+'"' for s in STAGES)
        main=r'''
int main(){for(string stage:std::vector<string>{STAGES}){Prepare();Advance();auto before=Committed();audit_failure=stage;audit_seen=audit_hits=0;
int returned=MockRun(161);bool atomic=audit_hits>0&&returned==161&&Committed()==before;
audit_failure="";MockRun(161);CQSMCEngine fresh;QSMC_EngineParams p;QSMC_InputEngineParams(p);fresh.Process(mock_rates,161,p);
bool retry=Engine.LastProcessed()==mock_rates[160].time&&EngineSig(Engine)==EngineSig(fresh);
auto saved=Committed();int alerts=mock_alerts;MockRun(162);bool repeat=Committed()==saved&&mock_alerts==alerts;
std::cout<<stage<<" "<<atomic<<" "<<retry<<" "<<repeat<<"\n";}}
'''.replace('STAGES',stages)
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',SUPPORT+main,True,FAULTS+HOST)
        lines=r['stdout'].splitlines()
        self.assertEqual(len(lines),len(STAGES))
        for stage,line in zip(STAGES,lines):
            with self.subTest(stage=stage):self.assertEqual(line,stage+' 1 1 1')

    def test_historical_rebuild_failure_and_repeated_success_match_fresh_state(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',SUPPORT+r'''
int main(){Prepare();mock_rates[15].high+=1000;auto before=Committed();audit_failure="before_final_commit";audit_hits=0;MockRun(0);
bool atomic=audit_hits>0&&Committed()==before;audit_failure="";MockRun(0);CQSMCEngine fresh;QSMC_EngineParams p;QSMC_InputEngineParams(p);fresh.Process(mock_rates,160,p);
bool rebuilt=EngineSig(Engine)==EngineSig(fresh);auto saved=Committed();int alerts=mock_alerts;MockRun(0);
std::cout<<atomic<<" "<<rebuilt<<" "<<(Committed()==saved&&mock_alerts==alerts)<<"\n";}
''',True,FAULTS+HOST)
        self.assertEqual(r['stdout'].strip(),'1 1 1')

    def test_direct_snapshot_and_dashboard_outputs_remain_wholly_unchanged(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',SUPPORT+r'''
string Snap(const SAnalysisSnapshot &v){std::ostringstream s;s<<std::setprecision(17);Pack(s,v);return s.str();}
string View(const QSMC_DashboardSnapshot &v){std::ostringstream s;s<<std::setprecision(17);Pack(s,v);return s.str();}
int main(){Prepare();QSMC_EngineParams p;QSMC_InputEngineParams(p);SAnalysisSnapshot s;QSMC_ResetAnalysisSnapshot(s);
bool ok=QSMC_Analysis::Build(Engine,LatestMTF,LatestV170,mock_rates,160,14,p,_Symbol,5,.01,s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY);auto before=Snap(s);
for(string stage:std::vector<string>{"snapshot_constructed","narrative_constructing"}){audit_failure=stage;audit_seen=audit_hits=0;
bool rejected=!QSMC_Analysis::Build(Engine,LatestMTF,LatestV170,mock_rates,160,14,p,_Symbol,5,.01,s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY);
ok=ok&&rejected&&audit_hits>0&&Snap(s)==before;audit_failure="";ok=ok&&QSMC_Analysis::Build(Engine,LatestMTF,LatestV170,mock_rates,160,14,p,_Symbol,5,.01,s,QSMC_CONTEXT_READY,QSMC_CONTEXT_READY)&&Snap(s)==before;}
QSMC_DashboardSnapshot view{};ok=ok&&QSMC_Dashboard::Build(s,view);auto old=View(view);audit_failure="dashboard_validated";audit_seen=audit_hits=0;
bool rejected=!QSMC_Dashboard::Build(s,view);ok=ok&&rejected&&audit_hits>0&&View(view)==old;audit_failure="";ok=ok&&QSMC_Dashboard::Build(s,view)&&View(view)==old;
std::cout<<ok<<"\n";}
''',True,FAULTS+HOST)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_invalid_acquisition_and_short_history_do_not_destroy_committed_output(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',SUPPORT+r'''
int main(){Prepare();auto before=Committed();double high=mock_rates[10].high;mock_rates[10].high=INFINITY;MockRun(0);bool invalid=Committed()==before;
mock_rates[10].high=high;MockRun(0);bool retry=Committed()==before;mock_rates.resize(2);MockRun(161);
std::cout<<invalid<<" "<<retry<<" "<<(Committed()==before)<<"\n";}
''',True,FAULTS+HOST)
        self.assertEqual(r['stdout'].strip(),'1 1 1')

    def test_second_dashboard_validation_failure_is_not_published_as_fallback_text(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',SUPPORT+r'''
int main(){Prepare();Advance();auto before=Committed();audit_failure="dashboard_validated";audit_occurrence=2;audit_seen=audit_hits=0;
int returned=MockRun(161);bool atomic=audit_hits==1&&returned==161&&Committed()==before;audit_failure="";MockRun(161);
std::cout<<atomic<<" "<<(Engine.LastProcessed()==mock_rates[160].time)<<"\n";}
''',True,FAULTS+HOST)
        self.assertEqual(r['stdout'].strip(),'1 1')

    def test_real_allocation_return_failures_in_stores_integrity_shell_and_snapshot(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',SUPPORT+r'''
int main(){for(int kind=1;kind<=8;kind++){Prepare();Advance();auto before=Committed();alloc_fault=kind;audit_hits=0;
int result=MockRun(161);bool atomic=audit_hits>0&&result==161&&Committed()==before;alloc_fault=0;
MockRun(161);CQSMCEngine fresh;QSMC_EngineParams p;QSMC_InputEngineParams(p);fresh.Process(mock_rates,161,p);
bool retry=EngineSig(fresh)==EngineSig(Engine)&&Engine.LastProcessed()==mock_rates[160].time;
std::cout<<kind<<" "<<atomic<<" "<<retry<<"\n";}}
''',True,FAULTS+HOST+ALLOC)
        self.assertEqual(r['stdout'].splitlines(),[f'{i} 1 1' for i in range(1,9)])

    def test_copy_preflight_and_state_map_cover_every_engine_scalar(self):
        text=(ROOT/'Include/QSMC/QSMC_SvpEngine.mqh').read_text()
        declarations=text.split('private:',1)[1].split('// Explicit bounded copies',1)[0]
        declarations=re.sub(r'//[^\n]*','',declarations)
        owned=[]
        for decl in declarations.split(';'):
            if decl.strip():owned.extend(x.strip() for x in decl.strip().split(None,1)[1].split(','))
        self.assertEqual(set(owned)-{'m_zones','m_signals','m_liquidity'},set(ENGINE_FIELDS))
        for field in ENGINE_FIELDS:
            self.assertIn('other.'+field+'='+field,text)
            self.assertIn(field+'=other.'+field,text)
        self.assertIn('CanCommitFrom',text)
        integrity=(ROOT/'Include/QSMC/QSMC_Buffer.mqh').read_text()
        self.assertIn('CanCopyFrom',integrity)
        shell=(ROOT/'Indicators/QSMC_SmcVpEngine.mq5').read_text()
        self.assertLess(shell.index('Integrity.CanCopyFrom(PendingIntegrity)'),shell.index('Engine.CommitFrom(Working)'))
        self.assertLess(shell.index('QSMC_Dashboard::TryRender(analysis,dashboard_text)'),shell.index('Engine.CommitFrom(Working)'))

if __name__=='__main__':unittest.main()
