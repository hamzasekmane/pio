"""Auxiliary voting/AOI finite arithmetic and atomic rejection. NOT native MQL5."""
import unittest
from mql_subset_adapter import execute, ROOT

class AuxiliaryArithmetic(unittest.TestCase):
    def test_confluence_compensates_cancellation_without_turning_bullish_into_neutral(self):
        r=execute('Include/QSMC/QSMC_SvpConfluence.mqh',r'''
int main(){std::vector<QSMC_Bias> b{QSMC_BIAS_BULL,QSMC_BIAS_BULL,QSMC_BIAS_BEAR};std::vector<double> w{1e16,1,1e16};QSMC_Confluence o{};
bool ok=QSMC_ConfluenceMatrix::Evaluate(b,w,3,o);std::cout<<(ok&&o.bias==QSMC_BIAS_BULL&&o.score>0&&std::isfinite(o.score))<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_confluence_invalid_overflow_and_retry_are_transactional(self):
        r=execute('Include/QSMC/QSMC_SvpConfluence.mqh',r'''
int main(){int passed=0;for(int k=0;k<4;k++){std::vector<QSMC_Bias> b{QSMC_BIAS_BULL,QSMC_BIAS_BEAR};std::vector<double> w{1,1};QSMC_Confluence o{};o.score=123;o.available=456;
if(k==0)w={DBL_MAX,DBL_MAX};if(k==1)w[0]=std::nan("");if(k==2)w[0]=-1;if(k==3)b[0]=(QSMC_Bias)99;
bool bad=QSMC_ConfluenceMatrix::Evaluate(b,w,2,o);bool atomic=!bad&&o.score==123&&o.available==456;
b={QSMC_BIAS_BULL,QSMC_BIAS_BEAR};w={2,1};bool good=QSMC_ConfluenceMatrix::Evaluate(b,w,2,o);double saved=o.score;bool again=QSMC_ConfluenceMatrix::Evaluate(b,w,2,o);
if(atomic&&good&&again&&o.bias==QSMC_BIAS_BULL&&o.score==saved)passed++;}std::cout<<passed<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'4')

    def test_aoi_invalid_geometry_overflow_and_nan_do_not_mutate_then_retry(self):
        r=execute('Include/QSMC/QSMC_SvpAOI.mqh',r'''
int main(){int passed=0;for(int k=0;k<5;k++){std::vector<QSMC_Zone> z(2);for(auto &x:z){x.low=9;x.high=11;x.temporal_strength=1;x.state=QSMC_ZONE_ACTIVE;}double price=10,scale=1;
if(k==0)z[1].low=std::nan("");if(k==1)scale=std::nan("");if(k==2){z[1].low=DBL_MAX;z[1].high=DBL_MAX;price=-DBL_MAX;}if(k==3)z[1].temporal_strength=2;if(k==4){price=100;scale=DBL_MIN;}
QSMC_AOIResult o{};o.zone_index=123;o.distance=456;bool bad=QSMC_AOI::Nearest(z,2,price,scale,o);bool atomic=!bad&&o.zone_index==123&&o.distance==456;
for(auto &x:z){x.low=9;x.high=11;x.temporal_strength=1;}bool good=QSMC_AOI::Nearest(z,2,10,1,o);if(atomic&&good&&o.zone_index==0&&o.distance==0&&o.score==1)passed++;}std::cout<<passed<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'5')

    def test_array_bounds_precede_all_indexing(self):
        a=(ROOT/'Include/QSMC/QSMC_SvpAOI.mqh').read_text();c=(ROOT/'Include/QSMC/QSMC_SvpConfluence.mqh').read_text()
        self.assertIn('n>ArraySize(zones)',a);self.assertIn('n>ArraySize(biases)',c)
        for header,cpp in [('AOI','std::vector<QSMC_Zone> z;QSMC_AOIResult o{};o.distance=123;std::cout<<(!QSMC_AOI::Nearest(z,1,1,1,o)&&o.distance==123);'),('Confluence','std::vector<QSMC_Bias> b;std::vector<double> w{1};QSMC_Confluence o{};o.score=123;std::cout<<(!QSMC_ConfluenceMatrix::Evaluate(b,w,1,o)&&o.score==123);')]:
            r=execute('Include/QSMC/QSMC_Svp'+header+'.mqh','int main(){'+cpp+'}')
            self.assertEqual(r['stdout'].strip(),'1')

if __name__=='__main__':unittest.main()
