"""Percentile direct boundary tests: actual-source host bridge, NOT native MT5."""
from pathlib import Path
import unittest
from mql_subset_adapter import execute

ROOT=Path(__file__).resolve().parents[2]


class PercentileRawSafety(unittest.TestCase):
    def test_count_bounds_empty_and_single_element(self):
        # Avoid invoking known baseline OOB/oversized allocations. Once the
        # missing guard is fixed, exercise both huge and small invalid counts.
        body=(ROOT/'Include/QSMC/QSMC_Math.mqh').read_text().split('double Percentile(',1)[1]
        self.assertRegex(body,r'count\s*>\s*ArraySize\(values\)')
        r=execute('Include/QSMC/QSMC_Math.mqh',r'''
int main(){std::vector<double> empty,one{7},a{2,4};
std::cout<<QSMC_Math::Percentile(empty,0,.5)<<" "<<QSMC_Math::Percentile(empty,1,.5)<<" "<<QSMC_Math::Percentile(one,1,.5)<<" "<<QSMC_Math::Percentile(a,-1,.5)<<" "<<QSMC_Math::Percentile(a,3,.5)<<" "<<QSMC_Math::Percentile(a,2147483647,.5)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'0 0 7 0 0 0')

    def test_invalid_percentiles_reject_then_corrected_retry_matches(self):
        # NaN index conversion is unsafe in the baseline. Assert guard first.
        body=(ROOT/'Include/QSMC/QSMC_Math.mqh').read_text().split('double Percentile(',1)[1]
        self.assertIn('MathIsValidNumber(p)',body)
        r=execute('Include/QSMC/QSMC_Math.mqh',r'''
int main(){std::vector<double> a{10,20,30};auto original=a;int passed=0;
for(double p:std::vector<double>{-.1,1.1,INFINITY,-INFINITY,std::nan("")}){
if(QSMC_Math::Percentile(a,3,p)==0&&a==original&&QSMC_Math::Percentile(a,3,.5)==20)passed++;}
std::cout<<passed<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'5')

    def test_nonfinite_values_do_not_escape_and_repaired_array_recovers(self):
        r=execute('Include/QSMC/QSMC_Math.mqh',r'''
int main(){int passed=0;for(double bad:std::vector<double>{INFINITY,-INFINITY,std::nan("")}){
std::vector<double> a{bad};double result=QSMC_Math::Percentile(a,1,.5);bool untouched=std::isnan(bad)?std::isnan(a[0]):a[0]==bad;
a[0]=7;if(result==0&&untouched&&QSMC_Math::Percentile(a,1,.5)==7)passed++;}
std::cout<<passed<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'3')

    def test_extreme_interpolation_and_prefix_idempotency(self):
        r=execute('Include/QSMC/QSMC_Math.mqh',r'''
int main(){std::vector<double> extreme{-DBL_MAX,DBL_MAX};int passed=0;
for(double p:std::vector<double>{0,.25,.5,.75,1}){double got=QSMC_Math::Percentile(extreme,2,p);double expected=p==0?-DBL_MAX:(p==1?DBL_MAX:(2*p-1)*DBL_MAX);if(std::isfinite(got)&&std::abs(got/DBL_MAX-expected/DBL_MAX)<=2*DBL_EPSILON&&((p>0&&p<1)||got==expected))passed++;}
std::vector<double> a{30,10,20,INFINITY};double x=QSMC_Math::Percentile(a,3,.25),y=QSMC_Math::Percentile(a,3,.25);
std::cout<<passed<<" "<<x<<" "<<y<<" "<<(a[0]==30&&a[1]==10&&a[2]==20&&a[3]==INFINITY)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'5 15 15 1')


if __name__=='__main__':unittest.main()
