"""Regressions for user-supplied MetaEditor errors. NOT native compilation.
C++ accepts `input` as an identifier and aliases datetime to a signed integer,
so the host bridge alone cannot reproduce these MQL5 diagnostics.
"""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import mql5_static_check as checker
from mql_subset_adapter import execute, ROOT
from test_calculation_freshness import MOCKS
from test_registry_raw_api import SUPPORT


class NativeCompileFeedback(unittest.TestCase):
    def check_source(self, source):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'Fixture.mq5').write_text(source)
            output = io.StringIO()
            with patch.object(checker, 'ROOT', root), contextlib.redirect_stdout(output):
                result = checker.main()
            return result, output.getvalue()

    def test_checker_rejects_reserved_input_in_local_scope(self):
        for declaration in ('int input;', 'SAnalysisSnapshot input;', 'input int bad=1;'):
            with self.subTest(declaration=declaration):
                result, output = self.check_source('void OnStart(){' + declaration + '}')
                self.assertGreater(result, 0, output)
                self.assertIn("reserved 'input'", output)

    def test_checker_accepts_global_inputs_and_ignores_literals_comments(self):
        result, output = self.check_source('''
input int Bars=20;
input string Label="input { }";
// input inside comments is not a declaration.
void OnStart(){int evaluation=1; string text="input"; /* input { */}
''')
        self.assertEqual(result, 0, output)

    def test_registry_wrapper_does_not_use_mql_reserved_identifier(self):
        source = checker.strip_noise((ROOT / 'Include/QSMC/QSMC_SignalRegistry.mqh').read_text())
        self.assertNotRegex(source, r'\binput\b')

    def test_renamed_wrapper_matches_typed_update_and_duplicate_retry(self):
        result = execute('Include/QSMC/QSMC_SignalRegistry.mqh', SUPPORT + r'''
int main(){CQSMCSignalRegistry wrapper,typed;
wrapper.Register(QSMC_BIAS_BULL,90,100,10,5,10000,30);
typed.Register(QSMC_BIAS_BULL,90,100,10,5,10000,30);
auto bar=Bar(300),previous=Bar(200);
SAnalysisSnapshot evaluation;QSMC_ResetAnalysisSnapshot(evaluation);
evaluation.bar=bar;evaluation.previous=previous;evaluation.approach_distance=1;evaluation.touch_distance=.1;
wrapper.Update(bar,previous,1,.1);typed.Update(evaluation);
bool ok=State(wrapper)==State(typed)&&wrapper.Get(0).state==QSMC_SIGNAL_ZONE_TOUCHED;
auto before=State(wrapper);wrapper.Update(bar,previous,1,.1);
ok=ok&&State(wrapper)==before;std::cout<<ok<<"\n";}
''', True)
        self.assertEqual(result['stdout'].strip(), '1')

    def test_zone_end_has_explicit_datetime_conversion_after_overflow_guard(self):
        source = checker.strip_noise((ROOT / 'Include/QSMC/QSMC_SvpChart.mqh').read_text())
        self.assertRegex(source, r'end\s*=\s*\(datetime\)\s*\(asof\s*\+\s*delta\)')
        result = execute('Include/QSMC/QSMC_SvpChart.mqh', r'''
int main(){QSMC_Zone z{};z.id=1;z.kind=QSMC_ZONE_FVG;z.state=QSMC_ZONE_ACTIVE;
z.direction=QSMC_BIAS_BULL;z.event_time=90;z.available_time=z.validation_time=100;
z.low=9;z.high=11;z.invalidation=8;z.temporal_strength=1;
const datetime maximum=9223372036854775807LL;
bool ok=QSMC_Chart::ZoneEnd(z,1000,300,10)==4000;
ok=ok&&QSMC_Chart::ZoneEnd(z,maximum-300,300,1)==maximum;
ok=ok&&QSMC_Chart::ZoneEnd(z,maximum-299,300,1)==0;
ok=ok&&QSMC_Chart::ZoneEnd(z,1000,300,0)==1000;
ok=ok&&QSMC_Chart::ZoneEnd(z,1000,300,-1)==0;
z.state=QSMC_ZONE_MITIGATED;z.validation_time=700;
ok=ok&&QSMC_Chart::ZoneEnd(z,1000,300,10)==700;
std::cout<<ok<<"\n";}
''', extra_prelude=MOCKS)
        self.assertEqual(result['stdout'].strip(), '1')


if __name__ == '__main__':
    unittest.main()
