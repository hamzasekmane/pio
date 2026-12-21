"""Focused static-checker capability tests, not MQL5 compilation."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import mql5_static_check as checker


class SnapshotTypeRecognition(unittest.TestCase):
    def check_source(self,body):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'Fixture.mq5').write_text(body)
            out=io.StringIO()
            with patch.object(checker,'ROOT',root),contextlib.redirect_stdout(out):result=checker.main()
            return result,out.getvalue()

    def test_reused_output_name_resolves_snapshot_not_previous_function_type(self):
        result,text=self.check_source('''
struct QSMC_Previous {double trigger;};
struct SAnalysisSnapshot {double price;};
void First(QSMC_Previous &o){o.trigger=0;}
void Second(SAnalysisSnapshot &o){o.price=1;}
''')
        self.assertEqual(result,0,text)

    def test_invalid_snapshot_field_is_not_silently_skipped(self):
        result,text=self.check_source('''
struct SAnalysisSnapshot {double price;};
void Second(SAnalysisSnapshot &o){o.missing=1;}
''')
        self.assertEqual(result,1,text)
        self.assertIn("field 'missing' not in SAnalysisSnapshot",text)


if __name__=='__main__':unittest.main()
