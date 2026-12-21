"""Direct diagnostic detector preflights, actual source host bridge, NOT MT5."""
import unittest
from mql_subset_adapter import execute, ROOT

SUPPORT=r'''
std::vector<MqlRates> R(){std::vector<MqlRates> r(60);for(int i=0;i<60;i++){auto &b=r[i];b.time=80000+(i+1)*300;b.open=b.close=10;b.high=11;b.low=9;b.tick_volume=1;}return r;}
'''

# Caller result sentinels must survive raw rejection, then corrected history
# (no new timestamp) must be accepted. Each case also repeats its valid call.
CASES={
'auction':('double o=123;', 'QSMC_Auction::Classify(r,60,20,2,o)!=QSMC_AUCTION_UNKNOWN', 'o==123'),
'regime':('double o=123;', 'QSMC_RegimeDetector::Detect(r,60,8,32,.65,1.35,o)!=QSMC_REGIME_UNKNOWN', 'o==123'),
'delta':('QSMC_DeltaResult o{};o.bars=123;', 'QSMC_Delta::Estimate(r,40,20,o)', 'o.bars==123'),
'nodes':('QSMC_NodeResult o{};o.poc=123;', 'QSMC_Nodes::Build(r,60,32,o)', 'o.poc==123'),
'profile':('QSMC_VolumeProfile o{};o.poc=123;', 'QSMC_VolumeProfileEngine::Build(r,60,32,.7,o)', 'o.poc==123'),
'wyckoff':('QSMC_WyckoffResult o{};o.range_position=123;', 'QSMC_Wyckoff::Detect(r,60,40,.1,o)', 'o.range_position==123'),
'midnight':('QSMC_MOResult o{};o.distance=123;', 'QSMC_MO::Get(r,60,o)', 'o.distance==123'),
'context':('QSMC_ContextResult o{};o.avwap=123;', 'QSMC_Context::Evaluate(r,60,0,7,10,o)', 'o.avwap==123'),
'features':('QSMC_Features o{};o.return_atr=123;', 'QSMC_SmcX::Extract(r,60,2,o)', 'o.return_atr==123'),
'session':('QSMC_SessionLevels o{};o.day_start=123;', 'QSMC_Session::Build(r,60,0,8,8,13,13,21,o)', 'o.day_start==123'),
'prior_day':('double h=123,l=456;', 'QSMC_Session::PriorDay(r,60,h,l)', 'h==123&&l==456'),
'smt':('QSMC_SMTResult o{};o.primary_change=123;', 'QSMC_SMT::Compare(r,peer,5,o)', 'o.primary_change==123'),
'hour_buckets':('std::vector<QSMC_TimeBucket> o(1);o[0].mean_range=123;', 'QSMC_TimeCycles::Build(r,60,o)==24', 'o.size()==1&&o[0].mean_range==123'),
}


class DiagnosticDetectorPreflight(unittest.TestCase):
    def test_count_guards_exist_before_unsafe_baseline_calls(self):
        for name in ['Auction','Regime','Nodes','VolumeProfile','Wyckoff','MO','Ctx','SmcX','Session','TimeCycles']:
            with self.subTest(detector=name):
                text=(ROOT/f'Include/QSMC/QSMC_Svp{name}.mqh').read_text()
                self.assertIn('QSMC_ValidateRates(r,n',text)
        text=(ROOT/'Include/QSMC/QSMC_SvpDelta.mqh').read_text()
        self.assertIn('count>n-start',text)


    def test_guarded_invalid_dimensions_execute_without_mutation(self):
        # This runtime extension is exercised only once all direct guards exist.
        self.test_count_guards_exist_before_unsafe_baseline_calls()
        fragments=[]
        for name,(setup,call,unchanged) in CASES.items():
            if name in ('smt','delta'):
                continue
            fragments.append('{'+setup+'for(int n:std::vector<int>{-1,0,61,2147483647}){bool ok=('+call.replace('r,60','r,n')+');if(!ok&&('+unchanged+'))passed++;}}')
        fragments.append('{QSMC_DeltaResult o{};o.bars=123;for(int start:std::vector<int>{-1,61,2147483647})if(!QSMC_Delta::Estimate(r,start,20,o)&&o.bars==123)passed++;}')
        cpp=SUPPORT+'int main(){auto r=R(),peer=R();int passed=0;'+''.join(fragments)+'std::cout<<passed<<"\\n";}'
        result=execute('Include/QSMC/QSMC_SvpV170.mqh',cpp)
        self.assertEqual(result['stdout'].strip(),str((len(CASES)-2)*4+3))


def case_test(setup,call,unchanged):
    def test(self):
        cpp=SUPPORT+'\nint main(){auto r=R(),peer=R();'+setup+'r[58].high=std::nan("");bool bad=('+call+');std::cout<<(!bad&&('+unchanged+'))<<" ";r[58].high=11;bool good=('+call+');bool again=('+call+');std::cout<<(good&&again)<<"\\n";}'
        result=execute('Include/QSMC/QSMC_SvpV170.mqh',cpp)
        self.assertEqual(result['stdout'].strip(),'1 1')
    return test

for name,args in CASES.items():
    setattr(DiagnosticDetectorPreflight,'test_'+name+'_invalid_then_same_time_repair',case_test(*args))

if __name__=='__main__':unittest.main()
