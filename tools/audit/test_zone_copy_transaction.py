"""Legacy diagnostic copy allocation guard, actual-source host regression."""
import unittest
from mql_subset_adapter import execute, ROOT

class ZoneCopyTransaction(unittest.TestCase):
    def test_allocation_failure_preserves_output_then_same_call_recovers(self):
        # Never execute the known pre-fix unchecked failed-resize OOB path.
        self.assertIn('bool CopyZones(', (ROOT/'Include/QSMC/QSMC_SvpDashboard.mqh').read_text())
        r=execute('Include/QSMC/QSMC_SvpDashboard.mqh',r'''
int main(){CQSMCEngine e;e.m_zones.Add(QSMC_ZONE_OB,QSMC_BIAS_BULL,10,20,98,99,97);std::vector<QSMC_Zone> out(1);out[0].id=999;
fail_copy=true;bool ok=!QSMC_Dashboard::CopyZones(e,out)&&out.size()==1&&out[0].id==999;
fail_copy=false;ok=ok&&QSMC_Dashboard::CopyZones(e,out)&&out.size()==1&&out[0].id==1;
std::cout<<ok<<"\n";}
''',True,extra_prelude=r'''
#include <type_traits>
bool fail_copy=false;
template<class T> int CopyResize(std::vector<T> &a,int n){if(fail_copy)return -1;return ArrayResize(a,n);}
#define ArrayResize CopyResize
''')
        self.assertEqual(r['stdout'].strip(),'1')

if __name__=='__main__':unittest.main()
