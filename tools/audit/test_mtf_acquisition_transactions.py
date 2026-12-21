"""Direct MTF/acquisition output protection, actual-source host bridge NOT MT5."""
import unittest
from mql_subset_adapter import execute
from transaction_state_adapter import serializers
from test_context_evaluation_transactions import SETUP
from test_transaction_fault_matrix import FAULTS, HOST, SUPPORT

MTF=serializers('Include/QSMC/QSMC_SvpMTF.mqh')+r'''
std::vector<MqlRates> Rates(){std::vector<MqlRates> r(60);for(int i=0;i<60;i++){r[i].time=300*(i+1);r[i].open=r[i].close=10;r[i].high=11;r[i].low=9;r[i].tick_volume=1;}return r;}
string Sig(const QSMC_MTFSnapshot &o){std::ostringstream s;Pack(s,o);return s.str();}
string Level(const QSMC_MTFLevel &o){std::ostringstream s;Pack(s,o);return s.str();}
'''
RESOURCE=r'''
int acquisition_fault=0;
template<class T> int AcquisitionResize(std::vector<T> &v,int n){if(acquisition_fault==1)return -1;return ArrayResize(v,n);}
template<class T> int AcquisitionCopy(std::vector<T> &d,const std::vector<T> &s,int di=0,int si=0,int n=-1){if(acquisition_fault==2)return 0;return ArrayCopy(d,s,di,si,n);}
template<class T> bool AcquisitionSwap(std::vector<T> &a,std::vector<T> &b){if(acquisition_fault==3)return false;return ArraySwap(a,b);}
#define ArrayResize AcquisitionResize
#define ArrayCopy AcquisitionCopy
#define ArraySwap AcquisitionSwap
'''

class MTFAcquisitionTransactions(unittest.TestCase):
    def test_structure_bias_preserves_output_on_invalid_or_insufficient_data(self):
        r=execute('Include/QSMC/QSMC_SvpMTF.mqh',MTF+r'''
int main(){auto r=Rates();QSMC_Bias out=QSMC_BIAS_BULL;bool ok=true;
for(int n:std::vector<int>{-1,0,5,61,2147483647})ok=ok&&!QSMC_MTF::StructureBias(r,n,3,3,out)&&out==QSMC_BIAS_BULL;
r[50].close=INFINITY;ok=ok&&!QSMC_MTF::StructureBias(r,60,3,3,out)&&out==QSMC_BIAS_BULL;r[50].close=10;
ok=ok&&QSMC_MTF::StructureBias(r,60,3,3,out)&&out==QSMC_BIAS_NEUTRAL;std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_set_level_preserves_all_fields_until_a_valid_ready_replacement(self):
        r=execute('Include/QSMC/QSMC_SvpMTF.mqh',MTF+r'''
int main(){auto r=Rates();QSMC_MTFLevel out{QSMC_BIAS_BULL,true,999,40};auto before=Level(out);bool ok=true;
for(int n:std::vector<int>{-1,0,5,61,2147483647}){QSMC_MTF::SetLevel(out,r,n,3,3);ok=ok&&Level(out)==before;}
r[50].close=INFINITY;QSMC_MTF::SetLevel(out,r,60,3,3);ok=ok&&Level(out)==before;r[50].close=10;
QSMC_MTF::SetLevel(out,r,60,3,3);ok=ok&&out.ready&&out.asof==r.back().time&&out.bars==60&&out.bias==QSMC_BIAS_NEUTRAL;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_three_and_five_frame_failure_preserve_snapshot_with_same_time_retry(self):
        r=execute('Include/QSMC/QSMC_SvpMTF.mqh',MTF+r'''
int main(){auto r=Rates(),bad=r;std::vector<MqlRates> empty;QSMC_MTFSnapshot out{};bool ok=QSMC_MTF::Evaluate(r,60,r,60,r,60,3,3,out);auto before=Sig(out);
bad[50].high=INFINITY;
ok=ok&&!QSMC_MTF::Evaluate(r,60,bad,60,r,60,3,3,out)&&Sig(out)==before;
ok=ok&&!QSMC_MTF::Evaluate5(r,60,r,60,r,60,bad,60,r,60,3,3,out)&&Sig(out)==before;
ok=ok&&!QSMC_MTF::Evaluate(r,60,r,60,r,60,-1,3,out)&&Sig(out)==before;
ok=ok&&!QSMC_MTF::Evaluate(empty,0,empty,0,empty,0,3,3,out)&&Sig(out)==before;
ok=ok&&QSMC_MTF::Evaluate(r,60,r,60,r,60,3,3,out)&&Sig(out)==before;
ok=ok&&QSMC_MTF::Evaluate5(r,60,r,60,r,60,empty,0,empty,0,3,3,out)&&Sig(out)==before;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_no_ready_aggregation_does_not_destroy_last_valid_aggregate(self):
        r=execute('Include/QSMC/QSMC_SvpMTF.mqh',MTF+r'''
int main(){QSMC_MTFSnapshot out{};out.bias=QSMC_BIAS_BULL;out.asof=999;out.conflict=true;auto before=Sig(out);
bool ok=!QSMC_MTF::Aggregate(out)&&Sig(out)==before;out.d1.ready=true;out.d1.bias=QSMC_BIAS_NEUTRAL;
ok=ok&&QSMC_MTF::Aggregate(out)&&out.bias==QSMC_BIAS_NEUTRAL&&!out.conflict;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_acquisition_allocation_short_copy_and_swap_failures_preserve_output_and_count(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',SUPPORT+r'''
string RatesSig(const std::vector<MqlRates> &v){std::ostringstream s;s<<std::setprecision(17);Pack(s,v);return s.str();}
int main(){Prepare();std::vector<MqlRates> out;int bars=0;auto cutoff=mock_rates[159].time+300;
bool ok=QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,out,bars)==QSMC_CONTEXT_READY;auto before=RatesSig(out);int previous=bars;
for(int k=1;k<=3;k++){acquisition_fault=k;bool rejected=QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,out,bars)==QSMC_CONTEXT_REJECTED;
ok=ok&&rejected&&RatesSig(out)==before&&bars==previous;acquisition_fault=0;
ok=ok&&QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,out,bars)==QSMC_CONTEXT_READY&&RatesSig(out)==before&&bars==previous;}
std::cout<<ok<<"\n";}
''',True,FAULTS+HOST+RESOURCE)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_unavailable_invalid_and_legacy_acquisition_are_non_destructive(self):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',SUPPORT+r'''
string RatesSig(const std::vector<MqlRates> &v){std::ostringstream s;s<<std::setprecision(17);Pack(s,v);return s.str();}
int main(){Prepare();std::vector<MqlRates> out;int bars=0;auto cutoff=mock_rates[159].time+300;
bool ok=QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,out,bars)==QSMC_CONTEXT_READY;auto before=RatesSig(out);int previous=bars;
mock_tf_unavailable[PERIOD_H1]=true;ok=ok&&QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,out,bars)==QSMC_CONTEXT_UNAVAILABLE&&RatesSig(out)==before&&bars==previous;
ok=ok&&QSMC_CopyClosedContext(_Symbol,PERIOD_H1,20,cutoff,out)==0&&RatesSig(out)==before;
mock_tf_unavailable[PERIOD_H1]=false;mock_tf_rates[PERIOD_H1][20].close=INFINITY;
ok=ok&&QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,out,bars)==QSMC_CONTEXT_REJECTED&&RatesSig(out)==before&&bars==previous;
mock_tf_rates[PERIOD_H1][20].close=mock_tf_rates[PERIOD_H1][20].open+.1;
ok=ok&&QSMC_CopyClosedContext(_Symbol,PERIOD_H1,20,cutoff,out)==previous&&RatesSig(out)==before;std::cout<<ok<<"\n";}
''',True,FAULTS+HOST)
        self.assertEqual(r['stdout'].strip(),'1')

if __name__=='__main__':unittest.main()
