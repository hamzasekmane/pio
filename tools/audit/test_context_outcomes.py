"""Explicit context availability vs rejection. Host bridge only, NOT MT5."""
import unittest
from mql_subset_adapter import ROOT, execute
from test_context_evaluation_transactions import SIGNATURE, SETUP
from test_transaction_fault_matrix import FAULTS, HOST, SUPPORT
from test_v170_small_allocations import FAULTS as SMALL_FAULTS

LEAF_FAULTS=r'''
#include <type_traits>
struct QSMC_TimeBucket;
int leaf_fault=0,leaf_hits=0;
template<class T> int LeafResize(std::vector<T> &v,int n){bool fail=(leaf_fault==1&&std::is_same<T,double>::value&&n==32)||(leaf_fault==2&&std::is_same<T,double>::value&&n==50)||(leaf_fault==3&&std::is_same<T,QSMC_TimeBucket>::value&&n==24);if(fail){leaf_hits++;return -1;}return ArrayResize(v,n);}
#define ArrayResize LeafResize
'''

class ContextOutcomes(unittest.TestCase):
    def require_outcomes(self):
        self.assertIn('EvaluateOutcome',(ROOT/'Include/QSMC/QSMC_SvpV170.mqh').read_text())
        self.assertIn('QSMC_AcquireClosedContext',(ROOT/'Include/QSMC/QSMC_ContextData.mqh').read_text())

    def test_shell_does_not_turn_v170_allocation_rejection_into_neutral_publication(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',SUPPORT+r'''
int main(){Prepare();Advance();auto prior=Committed();fault_kind=2;fault_hits=0;int returned=MockRun(161);
bool atomic=fault_hits>0&&returned==161&&Committed()==prior;fault_kind=0;MockRun(161);auto saved=Committed();MockRun(162);
std::cout<<atomic<<" "<<(Engine.LastProcessed()==mock_rates[160].time)<<" "<<(Committed()==saved)<<"\n";}
''',True,FAULTS+HOST+SMALL_FAULTS)
        self.assertEqual(r['stdout'].strip(),'1 1 1')

    def test_finite_vwap_overflow_is_not_silently_replaced_with_valid_zero(self):
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',SIGNATURE+SETUP+r'''
int main(){auto r=Rates();std::vector<MqlRates> peer;QSMC_V170Snapshot out{};bool ok=Eval(r,peer,out);auto before=Sig(out);
for(auto &b:r){b.open=b.close=1e307;b.low=.9e307;b.high=1.1e307;b.tick_volume=100;}
bool rejected=!Eval(r,peer,out);ok=ok&&rejected&&Sig(out)==before;r=Rates();ok=ok&&Eval(r,peer,out)&&Sig(out)==before;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_explicit_ready_unavailable_rejected_and_neutral_votes(self):
        self.require_outcomes()
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',SIGNATURE+SETUP+r'''
QSMC_ContextOutcome Outcome(const std::vector<MqlRates> &r,const std::vector<MqlRates> &peer,QSMC_V170Snapshot &out){return QSMC_V170::EvaluateOutcome(r,peer,r.size(),peer.size(),14,QSMC_BIAS_NEUTRAL,QSMC_BIAS_NEUTRAL,QSMC_BIAS_NEUTRAL,out);}
int main(){auto r=Rates();std::vector<MqlRates> peer;QSMC_V170Snapshot out{};bool ok=Outcome(r,peer,out)==QSMC_CONTEXT_READY&&out.valid&&out.confluence.score==0;auto before=Sig(out);
auto small=r;small.resize(5);ok=ok&&Outcome(small,peer,out)==QSMC_CONTEXT_UNAVAILABLE&&Sig(out)==before;
auto flat=r;for(auto &b:flat)b.open=b.close=b.low=b.high=10;ok=ok&&Outcome(flat,peer,out)==QSMC_CONTEXT_UNAVAILABLE&&Sig(out)==before;
peer=r;peer[5].close=INFINITY;ok=ok&&Outcome(r,peer,out)==QSMC_CONTEXT_REJECTED&&Sig(out)==before;
peer=r;ok=ok&&Outcome(r,peer,out)==QSMC_CONTEXT_READY&&out.smt.available;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_inner_leaf_allocation_rejections_propagate_without_any_commit(self):
        self.require_outcomes()
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',SUPPORT+r'''
int main(){for(int kind=1;kind<=3;kind++){Prepare();Advance();auto before=Committed();leaf_fault=kind;leaf_hits=0;int result=MockRun(161);
bool atomic=leaf_hits>0&&result==161&&Committed()==before;leaf_fault=0;MockRun(161);
std::cout<<kind<<" "<<atomic<<" "<<(Engine.LastProcessed()==mock_rates[160].time)<<"\n";}}
''',True,FAULTS+HOST+LEAF_FAULTS)
        self.assertEqual(r['stdout'].splitlines(),[f'{i} 1 1' for i in range(1,4)])

    def test_acquisition_absence_bad_data_and_resource_error_have_distinct_outcomes(self):
        self.require_outcomes()
        host=HOST.replace('int GetLastError(){return 0;}','int GetLastError(){return acquisition_error;}').replace('void ResetLastError(){}','void ResetLastError(){acquisition_error=0;}').replace('if(symbol==_Symbol&&mock_tf_unavailable[frame])return -1;', 'if(symbol==_Symbol&&mock_tf_unavailable[frame]){acquisition_error=acquisition_failure;return -1;}')
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',SUPPORT+r'''
int main(){Prepare();std::vector<MqlRates> out;int n=0;auto cutoff=mock_rates[159].time+300;
bool ok=QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,out,n)==QSMC_CONTEXT_READY&&n>0;
mock_tf_unavailable[PERIOD_H1]=true;acquisition_failure=0;ok=ok&&QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,out,n)==QSMC_CONTEXT_UNAVAILABLE;
acquisition_failure=4004;ok=ok&&QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,out,n)==QSMC_CONTEXT_REJECTED;
mock_tf_unavailable[PERIOD_H1]=false;mock_tf_rates[PERIOD_H1][20].high=INFINITY;
ok=ok&&QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,out,n)==QSMC_CONTEXT_REJECTED;
ok=ok&&QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,-1,cutoff,out,n)==QSMC_CONTEXT_REJECTED;std::cout<<ok<<"\n";}
''',True,FAULTS+'int acquisition_error=0,acquisition_failure=0;\n'+host)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_rejected_mtf_acquisition_preserves_shell_and_corrected_timestamp_retries(self):
        self.require_outcomes()
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',SUPPORT+r'''
int main(){Prepare();Advance();auto before=Committed();double high=mock_tf_rates[PERIOD_H4][20].high;mock_tf_rates[PERIOD_H4][20].high=INFINITY;
int returned=MockRun(161);bool atomic=returned==161&&Committed()==before;mock_tf_rates[PERIOD_H4][20].high=high;MockRun(161);
std::cout<<atomic<<" "<<(Engine.LastProcessed()==mock_rates[160].time)<<"\n";}
''',True,FAULTS+HOST)
        self.assertEqual(r['stdout'].strip(),'1 1')

if __name__=='__main__':unittest.main()
