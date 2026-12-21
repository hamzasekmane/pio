"""Health diagnostics arithmetic guards, actual-source bridge, not native MT5."""
import unittest
from mql_subset_adapter import execute, ROOT

class HealthMetricsSafety(unittest.TestCase):
    def test_duration_rejects_nonfinite_negative_and_preserves_prior(self):
        r=execute('Include/QSMC/QSMC_SvpMetrics.mqh',r'''
int main(){CQSMCMetrics q;q.SetDuration(12.5);bool ok=q.Get().last_duration_ms==12.5;
q.SetDuration(INFINITY);ok=ok&&q.Get().last_duration_ms==12.5;
q.SetDuration(std::nan(""));ok=ok&&q.Get().last_duration_ms==12.5;
q.SetDuration(-1);ok=ok&&q.Get().last_duration_ms==12.5;
q.SetDuration(DBL_MAX);ok=ok&&q.Get().last_duration_ms==DBL_MAX;
q.SetDuration(0);ok=ok&&q.Get().last_duration_ms==0&&q.Get().data_valid;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_health_counters_saturate_without_signed_increment_overflow(self):
        # Require the bounds before executing the max-value fixture; undefined
        # signed overflow on the old source would not be valid numeric proof.
        text=(ROOT/'Include/QSMC/QSMC_SvpMetrics.mqh').read_text()
        for counter in ('processed','duplicate_count','reset_count'):
            self.assertIn(f'h.{counter}<2147483647',text)
        r=execute('Include/QSMC/QSMC_SvpMetrics.mqh',r'''
int main(){CQSMCMetrics q;q.SetDuration(12.5);q.SetValid(false);
q.h.processed=q.h.duplicate_count=q.h.reset_count=2147483646;
q.OnProcessed();q.OnDuplicate();q.OnReset();q.OnProcessed();q.OnDuplicate();q.OnReset();auto h=q.Get();
bool ok=h.processed==2147483647&&h.duplicate_count==2147483647&&h.reset_count==2147483647&&h.last_duration_ms==12.5&&!h.data_valid;
CQSMCMetrics fresh;fresh.OnProcessed();fresh.OnDuplicate();fresh.OnReset();h=fresh.Get();
std::cout<<(ok&&h.processed==1&&h.duplicate_count==1&&h.reset_count==1)<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1')

if __name__=='__main__':unittest.main()
