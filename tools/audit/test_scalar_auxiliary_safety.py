"""Scalar/helper boundary contracts. Actual-source bridge, NOT native MT5."""
import unittest
from mql_subset_adapter import execute

class ScalarAuxiliarySafety(unittest.TestCase):
    def test_scalar_math_and_strength_never_accept_nonfinite_or_invalid_domains(self):
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',r'''
int main(){std::cout<<(QSMC_Math::Lerp(-DBL_MAX,DBL_MAX,.5)==0)<<" "<<(QSMC_Math::Lerp(-DBL_MAX,DBL_MAX,1)==DBL_MAX)<<" "<<(QSMC_Math::Clamp(std::nan(""),0,1)==0)<<" "<<(QSMC_Math::Logistic(std::nan(""))==0)<<" "<<(QSMC_Math::TrueRange(DBL_MAX,-DBL_MAX,0)==0)<<" "<<(QSMC_Strong::Score(std::nan(""),0,true)==0&&!QSMC_Strong::IsStrong(2,1.5))<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1 1 1 1 1')

    def test_invalid_score_enums_reject_before_integer_arithmetic_or_narrative(self):
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',r'''
int main(){int score=123;auto bad=(QSMC_Bias)2147483647;int v=QSMC_Decision::Assemble(bad,bad,bad,bad,score);bool a=v==0&&score==123;
QSMC_TreeInput x{bad,bad,bad,true};auto t=QSMC_Tree::Decide(x,score);bool b=t==QSMC_BIAS_NEUTRAL&&score==123;
std::cout<<a<<" "<<b<<" "<<QSMC_Narrative::Build(bad,QSMC_EVENT_BOS,true,true,true).empty()<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1 1')

    def test_fund_ratio_and_future_data_rejection_are_atomic(self):
        r=execute('Include/QSMC/QSMC_SvpFund.mqh',r'''
int main(){int passed=0;for(int k=0;k<3;k++){QSMC_FundSnapshot c{100,0,100,false,true},p{90,0,90,false,true};QSMC_FundResult o{};o.oi_change=123;
if(k==0){c.open_interest=DBL_MAX;p.open_interest=DBL_MIN;}if(k==1)c.asof=300;if(k==2)c.open_interest=std::nan("");
bool bad=QSMC_Fund::Evaluate(c,p,200,1000,o);bool atomic=!bad&&o.oi_change==123;c={100,0,100,false,true};p={90,0,90,false,true};bool good=QSMC_Fund::Evaluate(c,p,200,1000,o);if(atomic&&good&&std::isfinite(o.oi_change))passed++;}std::cout<<passed<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'3')

    def test_large_integer_tick_volumes_cannot_collapse_profile_ordering(self):
        r=execute('Include/QSMC/QSMC_SvpVolumeProfile.mqh',r'''
int main(){std::vector<MqlRates> r(2);for(int i=0;i<2;i++){auto &b=r[i];b.time=100*(i+1);b.open=b.close=10+i;b.low=9;b.high=12;b.tick_volume=9007199254740992L+i;}
QSMC_VolumeProfile o{};o.poc=123;bool bad=QSMC_VolumeProfileEngine::Build(r,2,8,.7,o);bool atomic=!bad&&o.poc==123;
for(auto &b:r)b.tick_volume=1;std::cout<<atomic<<" "<<QSMC_VolumeProfileEngine::Build(r,2,8,.7,o)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1')

    def test_feature_normalization_rejects_overflow_without_resizing_output(self):
        r=execute('Include/QSMC/QSMC_SvpMetrics.mqh',r'''
int main(){std::vector<double> a{DBL_MAX,DBL_MAX},out{123};bool bad=QSMC_FeatureMetrics::Normalize(a,2,out);bool atomic=!bad&&out.size()==1&&out[0]==123;a={2,1};std::cout<<atomic<<" "<<QSMC_FeatureMetrics::Normalize(a,2,out)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1')

if __name__=='__main__':unittest.main()
