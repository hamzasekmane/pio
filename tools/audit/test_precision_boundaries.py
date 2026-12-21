"""Second-order rounding, counter and decay edges, actual source NOT native MT5."""
import unittest
from mql_subset_adapter import execute, ROOT

class PrecisionBoundaries(unittest.TestCase):
    def test_second_order_cancellation_must_not_silently_turn_into_neutral(self):
        r=execute('Include/QSMC/QSMC_SvpConfluence.mqh',r'''
int main(){std::vector<QSMC_Bias> b{QSMC_BIAS_BULL,QSMC_BIAS_BULL,QSMC_BIAS_BULL,QSMC_BIAS_BEAR,QSMC_BIAS_BEAR};std::vector<double> w{1e100,1,1e-100,1e100,1};QSMC_Confluence o{};o.score=123;
bool ok=QSMC_ConfluenceMatrix::Evaluate(b,w,5,o);std::cout<<((!ok&&o.score==123)||(ok&&o.bias==QSMC_BIAS_BULL&&o.score>0))<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_distinct_profile_bins_cannot_publish_identical_rounded_centers(self):
        r=execute('Include/QSMC/QSMC_SvpNodes.mqh',r'''
int main(){double lo=std::nextafter(1.0,INFINITY),hi=lo+32*DBL_EPSILON;std::vector<MqlRates> r(1);auto &b=r[0];b.time=100;b.open=b.close=lo;b.low=lo;b.high=hi;b.tick_volume=1;QSMC_NodeResult o{};o.poc=123;
std::cout<<(!QSMC_Nodes::Build(r,1,32,o)&&o.poc==123)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_large_signal_identity_is_not_truncated_to_signed_32_bits_in_text(self):
        r=execute('Include/QSMC/QSMC_SignalRegistry.mqh',r'''
int main(){CQSMCSignalRegistry q;q.seq=2147483647;q.Register(QSMC_BIAS_BULL,90,100,10,5,0);std::cout<<(QSMC_ExplainSignal(q.Get(0)).find("#2147483648 ")!=string::npos)<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_identity_space_exhaustion_cannot_wrap_or_consume_storage(self):
        r=execute('Include/QSMC/QSMC_SvpEngine.mqh',r'''
int main(){CQSMCSignalRegistry s;CQSMCZones z;CQSMCLiquidityBook l;s.seq=z.seq=l.seq=9223372036854775807ULL;
auto x=s.Register(QSMC_BIAS_BULL,90,100,10,5,0);bool y=z.Add(QSMC_ZONE_FVG,QSMC_BIAS_BULL,90,100,9,11,8);auto v=l.Add(10,true,90,100);
std::cout<<(x==0&&!y&&v==0&&s.Count()==0&&z.Count()==0&&l.Count()==0&&s.seq==9223372036854775807ULL&&z.seq==s.seq&&l.seq==s.seq)<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_merge_touch_counter_exhaustion_is_rejected_before_increment(self):
        text=(ROOT/'Include/QSMC/QSMC_SvpLiquidity.mqh').read_text();self.assertIn('touches>=2147483647',text)
        r=execute('Include/QSMC/QSMC_SvpLiquidity.mqh',r'''
int main(){CQSMCLiquidityBook q;q.Add(10,true,90,100);q.a[0].touches=2147483647;std::cout<<(q.Add(10,true,91,101)==0&&q.Get(0).touches==2147483647&&q.Count()==1)<<"\n";}
''',True)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_decay_overflow_rejection_preserves_every_zone_and_retry_works(self):
        r=execute('Include/QSMC/QSMC_SvpZones.mqh',r'''
int main(){CQSMCZones q;q.Add(QSMC_ZONE_FVG,QSMC_BIAS_BULL,90,100,9,11,8);q.Add(QSMC_ZONE_FVG,QSMC_BIAS_BULL,95,105,20,21,19);q.Decay(1000,DBL_MIN);
bool atomic=q.Get(0).temporal_strength==1&&q.Get(1).temporal_strength==1;q.Decay(1000,100);
std::cout<<atomic<<" "<<(q.Get(0).temporal_strength>0&&q.Get(0).temporal_strength<1&&q.Get(1).temporal_strength>0&&q.Get(1).temporal_strength<1)<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1 1')

if __name__=='__main__':unittest.main()
