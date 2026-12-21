"""Finite extreme profile geometry/transactions. Actual-source host bridge, NOT MT5."""
import unittest
from mql_subset_adapter import execute, ROOT

SUPPORT=r'''
std::vector<MqlRates> Bars(double lo,double hi,double close){std::vector<MqlRates> r(3);for(int i=0;i<3;i++){auto &b=r[i];b.time=100*(i+1);b.low=lo;b.high=hi;b.open=b.close=close;b.tick_volume=10;}return r;}
'''

class ProfileArithmetic(unittest.TestCase):
    def test_extreme_typical_price_and_center_are_finite_and_correct(self):
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',SUPPORT+r'''
int main(){auto r=Bars(1e308,1.6e308,1.4e308);QSMC_NodeResult a{};QSMC_VolumeProfile b{};
bool x=QSMC_Nodes::Build(r,3,4,a),y=QSMC_VolumeProfileEngine::Build(r,3,4,.7,b);
std::cout<<(x&&y&&a.poc_bin==2&&std::isfinite(a.poc)&&std::isfinite(b.poc)&&a.poc==b.poc&&b.poc>=1e308&&b.poc<=1.6e308)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_invalid_fraction_and_unresolvable_geometry_do_not_change_output(self):
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',SUPPORT+r'''
int main(){int passed=0;for(int k=0;k<4;k++){auto r=Bars(9,11,10);double p=.7;int bins=32;
if(k==0)p=std::nan("");if(k==1)p=INFINITY;if(k==2){r=Bars(1e308,std::nextafter(1e308,INFINITY),1e308);}if(k==3)bins=1;
QSMC_VolumeProfile o{};o.poc=123;o.total_volume=456;bool bad=QSMC_VolumeProfileEngine::Build(r,3,bins,p,o);
if(!bad&&o.poc==123&&o.total_volume==456)passed++;}
std::cout<<passed<<" ";auto r=Bars(9,11,10);QSMC_NodeResult n{};n.poc=123;
bool bad=QSMC_Nodes::Build(r,3,1,n);std::cout<<(!bad&&n.poc==123)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'4 1')

    def test_huge_bins_rejected_before_allocation(self):
        # Do not execute the unbounded baseline allocation.
        text=(ROOT/'Include/QSMC/QSMC_Math.mqh').read_text()
        self.assertIn('QSMC_MAX_PROFILE_BINS',text)
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',SUPPORT+r'''
int main(){auto r=Bars(9,11,10);QSMC_NodeResult a{};a.poc=123;QSMC_VolumeProfile b{};b.poc=123;
std::cout<<(!QSMC_Nodes::Build(r,3,2147483647,a)&&a.poc==123)<<" "<<(!QSMC_VolumeProfileEngine::Build(r,3,2147483647,.7,b)&&b.poc==123)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1')

    def test_bin_index_rejects_nonfinite_or_unrepresentable_span_before_cast(self):
        # Guard assertion avoids unsafe baseline NaN-to-index conversions.
        text=(ROOT/'Include/QSMC/QSMC_Math.mqh').read_text().split('int BinIndex(',1)[1].split('// Contract:',1)[0]
        self.assertIn('MathIsValidNumber(p)',text)
        r=execute('Include/QSMC/QSMC_Math.mqh',r'''
int main(){std::cout<<QSMC_Math::BinIndex(std::nan(""),0,1,32)<<" "<<QSMC_Math::BinIndex(0,-DBL_MAX,DBL_MAX,32)<<" "<<QSMC_Math::BinIndex(-DBL_MAX,1e308,1.5e308,32)<<" "<<QSMC_Math::BinIndex(DBL_MAX,1e308,1.5e308,32)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'-1 -1 0 31')

if __name__=='__main__':unittest.main()
