"""V170 three-element allocation failures; source bridge, NOT native MQL5 OOM."""
import unittest
from mql_subset_adapter import ROOT, execute
from test_context_evaluation_transactions import SIGNATURE, SETUP

FAULTS=r'''
#include <type_traits>
int fault_kind=0,fault_hits=0;
template<class T> int CheckedResize(std::vector<T> &v,int n){
if(n==3&&((fault_kind==1&&std::is_enum<T>::value)||(fault_kind==2&&std::is_same<T,double>::value))){fault_hits++;return -1;}
return ArrayResize(v,n);}
#define ArrayResize CheckedResize
'''

class V170SmallAllocations(unittest.TestCase):
    def check_failure(self, kind, guard):
        # Do not execute failed-allocation OOB on the unguarded baseline.
        source=(ROOT/'Include/QSMC/QSMC_SvpV170.mqh').read_text()
        self.assertIn(guard,source)
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',SIGNATURE+SETUP+r'''
int main(){auto r=Rates();std::vector<MqlRates> peer;QSMC_V170Snapshot out{},fresh{};bool ok=Eval(r,peer,out)&&Eval(r,peer,fresh);auto before=Sig(out);
fault_kind=KIND;bool rejected=!Eval(r,peer,out);ok=ok&&rejected&&fault_hits==1&&Sig(out)==before;
fault_kind=0;ok=ok&&Eval(r,peer,out)&&Sig(out)==before&&Sig(out)==Sig(fresh)&&Eval(r,peer,out)&&Sig(out)==before;
std::cout<<ok<<"\n";}
'''.replace('KIND',str(kind)),extra_prelude=FAULTS)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_bias_allocation_rejection_preserves_every_field_and_same_time_retry(self):
        self.check_failure(1,'ArrayResize(b,3)!=3')

    def test_weight_allocation_rejection_preserves_every_field_and_same_time_retry(self):
        self.check_failure(2,'ArrayResize(w,3)!=3')

if __name__=='__main__':unittest.main()
