"""Direct diagnostic-context publication, actual-source host bridge NOT MT5.
Allocation/copy failures are injected in bridge primitives, not native OOM.
"""
import unittest
from mql_subset_adapter import execute

FIELDS = {
    'sessions': 'day_start asia_high asia_low london_high london_low ny_high ny_low pdh pdl asia_ready london_ready ny_ready prior_day_ready',
    'wyckoff': 'phase accumulation_bias distribution_bias range_position',
    'delta': 'estimated_delta cumulative_delta absorption_score bars',
    'smt': 'available bullish_divergence bearish_divergence event_time primary_change peer_change',
    'nodes': 'poc hvn lvn poc_bin',
    'volume_profile': 'poc value_area_high value_area_low total_volume bins valid',
    'midnight': 'midnight_open distance midnight_time ready',
    'context': 'kill_zone server_hour avwap avwap_ready',
    'features': 'return_atr close_location range_percentile body_ratio',
    'confluence': 'score aligned available bias',
}
SCALARS = 'regime regime_ratio auction auction_range_atr decision tree_bias strength narrative valid'.split()
SIGNATURE = 'string Sig(const QSMC_V170Snapshot &o){std::ostringstream s;s<<std::setprecision(17);'
for field in SCALARS + [f'{group}.{f}' for group, fields in FIELDS.items() for f in fields.split()]:
    SIGNATURE += f's<<o.{field}<<"|";'
SIGNATURE += 'for(auto &h:o.hours)s<<h.hour<<"|"<<h.samples<<"|"<<h.mean_range<<"|"<<h.mean_tick_volume<<"|";return s.str();}'
SETUP = r'''
std::vector<MqlRates> Rates(){std::vector<MqlRates> r(60);for(int i=0;i<60;i++){auto &b=r[i];b.time=1740960000+i*300;b.open=10+i*.01;b.close=b.open+.1;b.low=b.open-1;b.high=b.close+1;b.tick_volume=2;}return r;}
bool Eval(const std::vector<MqlRates> &r,const std::vector<MqlRates> &peer,QSMC_V170Snapshot &out){return QSMC_V170::Evaluate(r,peer,r.size(),peer.size(),14,QSMC_BIAS_BULL,QSMC_BIAS_BULL,QSMC_BIAS_NEUTRAL,out);}
'''
FAULTS = r'''
int resize_seen=0,resize_fail_at=0,copy_seen=0,copy_fail_at=0;
template<> int ArrayResize(std::vector<MqlRates> &v,int n){if(++resize_seen==resize_fail_at)return -1;v.resize(n);return n;}
template<> int ArrayCopy(std::vector<MqlRates> &d,const std::vector<MqlRates> &s,int di,int si,int n){if(++copy_seen==copy_fail_at)return n-1;if(n<0)n=s.size()-si;if((int)d.size()<di+n)d.resize(di+n);std::copy_n(s.begin()+si,n,d.begin()+di);return n;}
'''

class ContextEvaluationTransactions(unittest.TestCase):
    def test_failed_direct_evaluation_preserves_all_fields_then_recovers(self):
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',SIGNATURE+SETUP+r'''
int main(){auto r=Rates();std::vector<MqlRates> peer;QSMC_V170Snapshot o{};bool ok=Eval(r,peer,o)&&o.valid;auto before=Sig(o);
r[58].high=INFINITY;ok=ok&&!Eval(r,peer,o)&&Sig(o)==before;r[58].high=r[58].close+1;
ok=ok&&!QSMC_V170::Evaluate(r,peer,60,0,0,QSMC_BIAS_BULL,QSMC_BIAS_BULL,QSMC_BIAS_NEUTRAL,o)&&Sig(o)==before;
ok=ok&&!QSMC_V170::Evaluate(r,peer,60,0,14,(QSMC_Bias)99,QSMC_BIAS_BULL,QSMC_BIAS_NEUTRAL,o)&&Sig(o)==before;
QSMC_V170Snapshot fresh{};ok=ok&&Eval(r,peer,o)&&Eval(r,peer,fresh)&&Sig(o)==Sig(fresh)&&Sig(o)==before&&Eval(r,peer,o)&&Sig(o)==before;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_peer_allocation_failure_rejects_without_publishing_and_retries(self):
        self.check_fault('resize')

    def test_peer_short_copy_rejects_without_publishing_and_retries(self):
        self.check_fault('copy')

    def check_fault(self, kind):
        body=r'''
int main(){auto r=Rates(),peer=r;QSMC_V170Snapshot o{},fresh{};bool ok=Eval(r,peer,o)&&Eval(r,peer,fresh);auto before=Sig(o);
for(int failure:std::vector<int>{1,2}){resize_seen=copy_seen=0;FAIL=failure;
bool rejected=!Eval(r,peer,o);ok=ok&&rejected&&Sig(o)==before;FAIL=0;
ok=ok&&Eval(r,peer,o)&&Sig(o)==Sig(fresh)&&Sig(o)==before;}
std::cout<<ok<<"\n";}
'''.replace('FAIL',kind+'_fail_at')
        r=execute('Include/QSMC/QSMC_SvpV170.mqh',SIGNATURE+SETUP+body,extra_prelude=FAULTS)
        self.assertEqual(r['stdout'].strip(),'1')

if __name__=='__main__':unittest.main()
