"""RingDouble structural/record/failed-resource invariants, NOT native MT5."""
import unittest
from mql_subset_adapter import ROOT, execute

ENTRY='Include/QSMC/QSMC_Buffer.mqh'
HOST='int _Period=5; int PeriodSeconds(int){return 300;}\n'
SIGNATURE=r'''
string Sig(CQSMCRingDouble &q){std::ostringstream s;s<<std::setprecision(17)<<q.m_cap<<"|"<<q.m_head<<"|"<<q.m_count<<"|"<<q.m_v.size();for(double x:q.m_v)s<<"|"<<x;return s.str();}
'''
FAULTS=r'''
bool fail_resize=false,fail_swap=false;
template<> int ArrayResize(std::vector<double> &v,int n){if(fail_resize)return -1;v.resize(n);return n;}
template<> bool ArraySwap(std::vector<double> &a,std::vector<double> &b){if(fail_swap)return false;a.swap(b);return true;}
'''

class RingDoubleSafety(unittest.TestCase):
    def require_checked_api(self):
        source=(ROOT/ENTRY).read_text()
        for text in ('bool TryInit(', 'bool TryPush(', 'bool TryAt(', 'bool ValidState()'):
            self.assertIn(text,source)

    def test_nonfinite_samples_never_consume_position_or_replace_records(self):
        r=execute(ENTRY,SIGNATURE+r'''
int main(){CQSMCRingDouble q;q.Init(3);q.Push(1);q.Push(2);auto before=Sig(q);bool ok=true;
for(double x:std::vector<double>{INFINITY,-INFINITY,std::nan("")}){q.Push(x);ok=ok&&Sig(q)==before;}
q.Push(3);ok=ok&&q.Size()==3&&q.At(0)==1&&q.At(1)==2&&q.At(2)==3;std::cout<<ok<<"\n";}
''',True,HOST)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_invalid_capacities_and_indexes_are_rejected_without_mutation(self):
        self.require_checked_api()
        source=(ROOT/ENTRY).read_text();self.assertIn('capacity>QSMC_MAX_RING_CAPACITY',source)
        r=execute(ENTRY,SIGNATURE+r'''
int main(){CQSMCRingDouble q;double out=123;bool ok=q.Size()==0&&!q.TryAt(0,out)&&out==123&&q.At(0)==0;
ok=ok&&q.TryInit(4)&&q.TryPush(1);auto before=Sig(q);
for(int capacity:std::vector<int>{-2147483647,-1,0,QSMC_MAX_RING_CAPACITY+1,2147483647})ok=ok&&!q.TryInit(capacity)&&Sig(q)==before;
for(int i:std::vector<int>{-2147483647,-1,1,4,2147483647})ok=ok&&!q.TryAt(i,out)&&out==123&&q.At(i)==0&&Sig(q)==before;
ok=ok&&q.TryInit(QSMC_MAX_RING_CAPACITY)&&q.Size()==0&&q.TryPush(DBL_MAX)&&q.TryAt(0,out)&&out==DBL_MAX;
std::cout<<ok<<"\n";}
''',True,HOST)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_failed_allocation_and_swap_preserve_full_ring_and_initial_empty_state(self):
        self.require_checked_api()
        r=execute(ENTRY,SIGNATURE+r'''
int main(){CQSMCRingDouble q;bool ok=q.TryInit(3)&&q.TryPush(1)&&q.TryPush(2);auto before=Sig(q);
fail_resize=true;ok=ok&&!q.TryInit(8)&&Sig(q)==before;fail_resize=false;
fail_swap=true;ok=ok&&!q.TryInit(8)&&Sig(q)==before;fail_swap=false;
ok=ok&&q.TryPush(3)&&q.Size()==3&&q.At(0)==1&&q.At(1)==2&&q.At(2)==3;
CQSMCRingDouble empty;auto initial=Sig(empty);fail_resize=true;ok=ok&&!empty.TryPush(7)&&Sig(empty)==initial;fail_resize=false;
fail_swap=true;ok=ok&&!empty.TryPush(7)&&Sig(empty)==initial;fail_swap=false;
ok=ok&&empty.TryPush(7)&&empty.Size()==1&&empty.At(0)==7&&q.TryInit(8)&&q.Size()==0;
std::cout<<ok<<"\n";}
''',True,HOST+FAULTS)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_invalid_capacity_head_count_or_storage_cannot_be_indexed_or_mutated(self):
        self.require_checked_api()
        r=execute(ENTRY,SIGNATURE+r'''
int main(){bool ok=true;for(int k=0;k<8;k++){CQSMCRingDouble q;q.TryInit(4);q.TryPush(1);q.TryPush(2);
if(k==0)q.m_cap=-1;if(k==1)q.m_cap=0;if(k==2)q.m_head=-1;if(k==3)q.m_head=4;
if(k==4)q.m_count=-1;if(k==5)q.m_count=5;if(k==6)q.m_head=3;if(k==7)q.m_v.resize(0);
auto before=Sig(q);double value=123;ok=ok&&!q.ValidState()&&!q.TryPush(3)&&!q.TryAt(0,value)&&value==123&&q.At(0)==0&&q.Size()==0&&Sig(q)==before;
ok=ok&&q.TryInit(4)&&q.TryPush(3)&&q.Size()==1&&q.At(0)==3;}
std::cout<<ok<<"\n";}
''',True,HOST)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_empty_full_singleton_and_thousands_of_wraps_match_record_sequence(self):
        r=execute(ENTRY,r'''
int main(){bool ok=true;for(int capacity:std::vector<int>{1,2,3,64,127}){CQSMCRingDouble q;q.Init(capacity);ok=ok&&q.Size()==0;
for(int record=1;record<=2048;record++){q.Push(record);int count=std::min(record,capacity);ok=ok&&q.Size()==count;
for(int i=0;i<count;i++)ok=ok&&q.At(i)==record-count+1+i;}
q.Init(capacity);ok=ok&&q.Size()==0;q.Push(999);ok=ok&&q.Size()==1&&q.At(0)==999;}
std::cout<<ok<<"\n";}
''',extra_prelude=HOST)
        self.assertEqual(r['stdout'].strip(),'1')

if __name__=='__main__':unittest.main()
