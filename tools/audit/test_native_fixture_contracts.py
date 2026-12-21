"""Native fixture schema/argument regressions; NOT MetaEditor verification."""
from pathlib import Path
import unittest
from mql_subset_adapter import execute, ROOT

FILES = ['Test_Dashboard','Test_EngineDecision','Test_EngineNoLookahead',
         'Test_EngineReplayDeterminism','Test_MTFContext','Test_PriorDay',
         'Test_SMT','Test_Scenario','Test_SignalExplanation','Test_ZoneExplanation']

class NativeFixtureContracts(unittest.TestCase):
    def test_rate_only_fixtures_use_real_schema(self):
        for name in FILES:
            with self.subTest(name=name):
                source=(ROOT/'Scripts/QSMC'/f'{name}.mq5').read_text()
                self.assertNotRegex(source,r'\.volume\b')
                self.assertNotRegex(source,r'MqlRates\s*&\s*\w+\s*,\s*int\s+n')

    def test_scenario_native_fixture_runs_unmodified_through_limited_bridge(self):
        result=execute('Scripts/QSMC/Test_Scenario.mq5', 'int main(){OnStart();}',extra_prelude=r'''
template<class... A> void Print(A... a){(std::cout<<...<<a)<<"\n";}
''')
        self.assertNotIn('FAIL',result['stdout'])
        self.assertEqual(result['stdout'].count('PASS'),7,result['stdout'])

    def test_product_native_counterpart_through_limited_bridge(self):
        r=execute('Scripts/QSMC/Test_ProductContinuation.mq5','int main(){OnStart();}',extra_prelude=r'''
template<class... A> void Print(A... a){(std::cout<<...<<a)<<"\n";}
''')
        self.assertNotIn('FAIL',r['stdout'])
        self.assertEqual(r['stdout'].count('PASS'),7,r['stdout'])

if __name__=='__main__':unittest.main()
