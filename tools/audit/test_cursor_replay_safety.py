"""Cursor/replay public boundaries; actual-source host bridge, NOT native MT5."""
import unittest
from mql_subset_adapter import execute, ROOT

RATES = r'''
std::vector<MqlRates> rates(){std::vector<MqlRates> r(3);
for(int i=0;i<3;i++){r[i].time=100+i*100;r[i].open=r[i].close=10;r[i].low=9;r[i].high=11;r[i].tick_volume=1;}return r;}
'''

class CursorReplaySafety(unittest.TestCase):
    def test_fast_cursor_rejects_invalid_prefix_without_consuming_clock(self):
        r=execute('Include/QSMC/QSMC_SvpFast.mqh',RATES+r'''
int main(){auto r=rates();CQSMCFastCursor q;bool ok=q.FirstUnprocessed(r,3)==0&&q.Commit(100);
r[2].time=200;ok=ok&&q.FirstUnprocessed(r,3)==-1&&q.Last()==100;
r[2].time=300;r[2].close=INFINITY;ok=ok&&q.FirstUnprocessed(r,3)==-1&&q.Last()==100;
r[2].close=10;ok=ok&&q.FirstUnprocessed(r,3)==1&&!q.Commit(100)&&q.Commit(200)&&q.FirstUnprocessed(r,3)==2;
q.Reset();ok=ok&&q.Last()==0&&q.FirstUnprocessed(r,0)==0&&!q.Commit(0)&&!q.Commit(-1);
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_replay_failed_validation_preserves_position_output_and_retry(self):
        r=execute('Include/QSMC/QSMC_SvpReplay.mqh',RATES+r'''
int main(){auto r=rates();CQSMCReplay q;int index=77;bool ok=q.Next(r,3,index)&&index==0;
r[2].tick_volume=-1;index=77;ok=ok&&!q.Next(r,3,index)&&index==77&&q.Position()==1&&q.IsValid();
r[2].tick_volume=1;ok=ok&&q.Next(r,3,index)&&index==1&&q.Next(r,3,index)&&index==2;
index=77;ok=ok&&!q.Next(r,3,index)&&index==77&&q.Position()==3&&q.IsValid();
q.Begin();ok=ok&&q.Position()==0&&q.IsValid()&&q.Next(r,3,index)&&index==0;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_replay_rejects_rewritten_boundary_and_nonchronological_suffix(self):
        r=execute('Include/QSMC/QSMC_SvpReplay.mqh',RATES+r'''
int main(){auto r=rates();CQSMCReplay q;int index=77;bool ok=q.Next(r,3,index);
r[0].time=99;index=77;ok=ok&&!q.Next(r,3,index)&&q.Position()==1&&index==77;
r[0].time=100;r[2].time=200;ok=ok&&!q.Next(r,3,index)&&q.Position()==1&&index==77;
r[2].time=300;ok=ok&&q.Next(r,3,index)&&index==1&&q.IsValid();std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_count_bounds_reject_before_any_array_access(self):
        # Do not execute the unsafe oversized baseline: require the bound first.
        for name in ('Fast','Replay'):
            text=(ROOT/f'Include/QSMC/QSMC_Svp{name}.mqh').read_text()
            self.assertIn('n>ArraySize(r)',text)
        a=execute('Include/QSMC/QSMC_SvpFast.mqh',RATES+r'''
int main(){auto r=rates();CQSMCFastCursor q;std::cout<<(q.FirstUnprocessed(r,-1)==-1&&q.FirstUnprocessed(r,2147483647)==-1&&q.Last()==0)<<"\n";}
''')
        b=execute('Include/QSMC/QSMC_SvpReplay.mqh',RATES+r'''
int main(){auto r=rates();CQSMCReplay q;int index=77;bool ok=!q.Next(r,-1,index)&&!q.Next(r,2147483647,index)&&q.Position()==0&&index==77;
std::vector<MqlRates> empty;ok=ok&&!q.Next(empty,0,index)&&index==77&&q.IsValid();std::cout<<ok<<"\n";}
''')
        self.assertEqual((a['stdout'].strip(),b['stdout'].strip()),('1','1'))

if __name__=='__main__':unittest.main()
