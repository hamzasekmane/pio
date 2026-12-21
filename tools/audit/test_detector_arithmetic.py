"""Finite-derived rejection and corrected retry, host source bridge NOT MT5."""
import unittest
from mql_subset_adapter import execute

SETUP=r'''
std::vector<MqlRates> R(){std::vector<MqlRates> r(60);for(int i=0;i<60;i++){auto &b=r[i];b.time=80000+(i+1)*300;b.low=9;b.high=11;b.open=b.close=10;b.tick_volume=1;}return r;}
void Point(MqlRates &b,double x){b.open=b.close=b.low=b.high=x;}
'''

class DetectorArithmetic(unittest.TestCase):
    def test_accumulation_overflow_leaves_auction_regime_and_buckets_untouched(self):
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',SETUP+r'''
int main(){auto r=R();for(auto &b:r){b.low=0;b.high=1e308;b.open=b.close=5e307;}double a=123,g=456;std::vector<QSMC_TimeBucket> h(1);h[0].mean_range=789;
bool x=QSMC_Auction::Classify(r,60,20,2,a)==QSMC_AUCTION_UNKNOWN&&a==123;
bool y=QSMC_RegimeDetector::Detect(r,60,8,32,.65,1.35,g)==QSMC_REGIME_UNKNOWN&&g==456;
bool z=QSMC_TimeCycles::Build(r,60,h)==0&&h.size()==1&&h[0].mean_range==789;
r=R();std::cout<<x<<" "<<y<<" "<<z<<" "<<(QSMC_Auction::Classify(r,60,20,2,a)!=QSMC_AUCTION_UNKNOWN&&QSMC_RegimeDetector::Detect(r,60,8,32,.65,1.35,g)!=QSMC_REGIME_UNKNOWN&&QSMC_TimeCycles::Build(r,60,h)==24)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1 1 1')

    def test_wide_range_delta_is_bounded_not_infinite(self):
        r=execute('Include/QSMC/QSMC_SvpDelta.mqh',SETUP+r'''
int main(){auto r=R();for(auto &b:r){b.low=0;b.high=b.open=b.close=DBL_MAX;}QSMC_DeltaResult o{};bool ok=QSMC_Delta::Estimate(r,0,1,o);std::cout<<(ok&&o.estimated_delta==1&&o.absorption_score==1)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_atr_normalization_and_smt_percentage_reject_overflow_atomically(self):
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',SETUP+r'''
int main(){auto r=R();for(auto &b:r)Point(b,0);Point(r.back(),1e308);QSMC_Features f{};f.return_atr=123;
bool a=!QSMC_SmcX::Extract(r,60,DBL_MIN,f)&&f.return_atr==123;
for(auto &b:r)Point(b,1e-308);Point(r.back(),1e308);auto peer=r;QSMC_SMTResult s{};s.primary_change=456;
bool b=!QSMC_SMT::Compare(r,peer,5,s)&&s.primary_change==456;
r=R();peer=r;std::cout<<a<<" "<<b<<" "<<(QSMC_SmcX::Extract(r,60,2,f)&&QSMC_SMT::Compare(r,peer,5,s))<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1 1')

    def test_weighted_average_overflow_does_not_publish_partial_context(self):
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',SETUP+r'''
int main(){auto r=R();for(auto &b:r){Point(b,1e308);b.tick_volume=100;}QSMC_ContextResult o{};o.avwap=123;o.server_hour=456;
bool bad=QSMC_Context::Evaluate(r,60,0,7,10,o);bool atomic=!bad&&o.avwap==123&&o.server_hour==456;
r=R();std::cout<<atomic<<" "<<QSMC_Context::Evaluate(r,60,0,7,10,o)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1')

    def test_auxiliary_parameters_and_late_wyckoff_failure_are_atomic(self):
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',SETUP+r'''
int main(){auto r=R();QSMC_WyckoffResult w{};w.range_position=123;bool a=!QSMC_Wyckoff::Detect(r,60,40,std::nan(""),w)&&w.range_position==123;
for(auto &b:r){b.low=1e308;b.high=1.1e308;b.open=b.close=1.05e308;}bool b=!QSMC_Wyckoff::Detect(r,60,40,DBL_MAX,w)&&w.range_position==123;
r=R();QSMC_ContextResult c{};c.avwap=123;QSMC_SessionLevels s{};s.day_start=456;
bool d=!QSMC_Context::Evaluate(r,60,0,-1,25,c)&&c.avwap==123;
bool e=!QSMC_Session::Build(r,60,0,25,8,13,13,21,s)&&s.day_start==456;
std::cout<<a<<" "<<b<<" "<<d<<" "<<e<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1 1 1')

    def test_midnight_subtraction_overflow_and_bucket_get_failure_do_not_mutate(self):
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',SETUP+r'''
int main(){auto r=R();r.resize(4);r[0].time=80000;r[1].time=87000;r[2].time=88000;r[3].time=89000;Point(r[0],-DBL_MAX);Point(r[1],-DBL_MAX);Point(r[2],0);Point(r[3],DBL_MAX);
QSMC_MOResult o{};o.distance=123;bool a=!QSMC_MO::Get(r,4,o)&&o.distance==123;
std::vector<QSMC_TimeBucket> h(24);QSMC_TimeBucket b{};b.mean_range=456;bool c=!QSMC_TimeCycles::Get(h,0,b)&&b.mean_range==456;
std::cout<<a<<" "<<c<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1')

if __name__=='__main__':unittest.main()
