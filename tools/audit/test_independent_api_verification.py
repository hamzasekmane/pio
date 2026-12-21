"""Independent closure challenges. Actual-source C++ bridge, NEVER native MT5.

The two publication-contract tests are intentionally ordinary RED regressions
while the payload-only publication APIs cannot receive rejection/absence. Do
not weaken them or convert them to expectedFailure to claim blocker closure.
"""
import unittest
from mql_subset_adapter import execute
from test_context_evaluation_transactions import SIGNATURE, SETUP
from test_mtf_acquisition_transactions import MTF
from test_ring_double_safety import HOST as RING_HOST
from test_transaction_fault_matrix import FAULTS, HOST, SUPPORT
from test_v170_small_allocations import FAULTS as SMALL_FAULTS

ORDINAL_FAULTS = r'''
int resource_kind=0,resource_fail=0,resource_seen=0,resource_hits=0;
bool FailResource(int kind){if(kind!=resource_kind)return false;resource_seen++;if(resource_seen!=resource_fail)return false;resource_hits++;return true;}
template<class T> int OrdinalResize(std::vector<T> &v,int n){if(FailResource(1))return -1;return ArrayResize(v,n);}
template<class T> int OrdinalCopy(std::vector<T> &d,const std::vector<T> &s,int di=0,int si=0,int n=-1){if(FailResource(2))return 0;return ArrayCopy(d,s,di,si,n);}
#define ArrayResize OrdinalResize
#define ArrayCopy OrdinalCopy
'''


class IndependentAPIVerification(unittest.TestCase):
    def test_every_reached_v170_resize_and_copy_failure_is_non_destructive(self):
        r = execute('Include/QSMC/QSMC_SvpV170.mqh', SIGNATURE + SETUP + r'''
int main(){auto r=Rates(),peer=r;QSMC_V170Snapshot out{},fresh{};bool ok=Eval(r,peer,out)&&Eval(r,peer,fresh);auto before=Sig(out);
for(int kind=1;kind<=2;kind++){resource_kind=kind;resource_fail=0;resource_seen=0;ok=ok&&Eval(r,peer,out);int total=resource_seen;
for(int ordinal=1;ordinal<=total;ordinal++){resource_seen=resource_hits=0;resource_fail=ordinal;
bool rejected=QSMC_V170::EvaluateOutcome(r,peer,60,60,14,QSMC_BIAS_BULL,QSMC_BIAS_BULL,QSMC_BIAS_NEUTRAL,out)==QSMC_CONTEXT_REJECTED;
ok=ok&&rejected&&resource_hits==1&&Sig(out)==before;resource_fail=0;
ok=ok&&Eval(r,peer,out)&&Sig(out)==Sig(fresh)&&Sig(out)==before;}
std::cout<<kind<<" "<<total<<" "<<ok<<"\n";}
}
''', extra_prelude=ORDINAL_FAULTS)
        rows = [list(map(int, line.split())) for line in r['stdout'].splitlines()]
        self.assertEqual([x[0] for x in rows], [1, 2])
        self.assertGreaterEqual(rows[0][1], 8)
        self.assertEqual(rows[1][1], 2)
        self.assertTrue(all(x[2] == 1 for x in rows), r['stdout'])

    def test_each_mtf_frame_rejects_late_invalid_data_without_partial_commit(self):
        r = execute('Include/QSMC/QSMC_SvpMTF.mqh', MTF + r'''
int main(){auto r=Rates();QSMC_MTFSnapshot out{};bool ok=QSMC_MTF::Evaluate5(r,60,r,60,r,60,r,60,r,60,3,3,out);auto before=Sig(out);
for(int frame=0;frame<5;frame++){auto a=r,b=r,c=r,d=r,e=r;
auto &bad=frame==0?a:frame==1?b:frame==2?c:frame==3?d:e;bad[59].spread=-1;
ok=ok&&QSMC_MTF::Evaluate5Outcome(a,60,b,60,c,60,d,60,e,60,3,3,out)==QSMC_CONTEXT_REJECTED&&Sig(out)==before;
ok=ok&&QSMC_MTF::Evaluate5(r,60,r,60,r,60,r,60,r,60,3,3,out)&&Sig(out)==before;}
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(), '1')

    def test_partial_mtf_rebuild_drops_previously_ready_non_neutral_missing_frames(self):
        r = execute('Include/QSMC/QSMC_SvpMTF.mqh', MTF + r'''
std::vector<MqlRates> Stair(){std::vector<MqlRates> r(120);double price=2000;
for(int i=0;i<120;i++){auto &b=r[i];b.time=1000000+i*300;b.open=price;b.close=price+((i%11)>=8?-.6:1);b.low=std::min(b.open,b.close)-(b.close>=b.open?.15:.2);b.high=std::max(b.open,b.close)+(b.close>=b.open?.2:.15);b.tick_volume=1;price=b.close;}return r;}
int main(){auto r=Stair();std::vector<MqlRates> absent;QSMC_MTFSnapshot out{};
bool ok=QSMC_MTF::Evaluate5(r,120,r,120,r,120,r,120,r,120,3,3,out)&&out.bias==QSMC_BIAS_BULL;
ok=ok&&QSMC_MTF::Evaluate5Outcome(absent,0,r,120,absent,0,r,120,absent,0,3,3,out)==QSMC_CONTEXT_READY;
ok=ok&&!out.d1.ready&&!out.h1.ready&&!out.m5.ready&&out.d1.bias==QSMC_BIAS_NEUTRAL&&out.h1.bars==0&&out.m5.asof==0&&out.bias==QSMC_BIAS_BULL;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(), '1')

    def test_acquisition_absence_error_matrix_preserves_entire_committed_state(self):
        host = HOST.replace('int GetLastError(){return 0;}', 'int GetLastError(){return acquisition_error;}').replace('void ResetLastError(){}', 'void ResetLastError(){acquisition_error=0;}').replace('if(symbol==_Symbol&&mock_tf_unavailable[frame])return -1;', 'if(symbol==_Symbol&&mock_tf_unavailable[frame]){acquisition_error=acquisition_failure;return -1;}')
        r = execute('Indicators/QSMC_SmcVpEngine.mq5', SUPPORT + r'''
string RatesSig(const std::vector<MqlRates> &v){std::ostringstream s;s<<std::setprecision(17);Pack(s,v);return s.str();}
int main(){Prepare();std::vector<MqlRates> out;int bars=0;auto cutoff=mock_rates[159].time+300;
bool ok=QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,out,bars)==QSMC_CONTEXT_READY;auto before=RatesSig(out);int count=bars;
mock_tf_unavailable[PERIOD_H1]=true;
for(int code:std::vector<int>{0,4301,4302,4401,4403,4405,4004,4003,9999}){acquisition_failure=code;
auto status=QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,out,bars);
bool missing=code==0||code==4301||code==4302||code==4401||code==4403||code==4405;
ok=ok&&status==(missing?QSMC_CONTEXT_UNAVAILABLE:QSMC_CONTEXT_REJECTED)&&bars==count&&RatesSig(out)==before;}
mock_tf_unavailable[PERIOD_H1]=false;
for(int want:std::vector<int>{-2147483647,-1,0,2147483647})ok=ok&&QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,want,cutoff,out,bars)==QSMC_CONTEXT_REJECTED&&bars==count&&RatesSig(out)==before;
ok=ok&&QSMC_AcquireClosedContext(_Symbol,PERIOD_H1,20,cutoff,out,bars)==QSMC_CONTEXT_READY&&bars==count&&RatesSig(out)==before;
std::cout<<ok<<"\n";}
''', True, 'int acquisition_error=0,acquisition_failure=0;\n' + FAULTS + host)
        self.assertEqual(r['stdout'].strip(), '1')

    def test_ring_randomized_order_matches_independent_fifo_including_capacity_ceiling(self):
        r = execute('Include/QSMC/QSMC_Buffer.mqh', r'''
int main(){bool ok=true;unsigned int seed=712367;
for(int capacity:std::vector<int>{1,2,7,31,257,QSMC_MAX_RING_CAPACITY}){CQSMCRingDouble ring;ok=ok&&ring.TryInit(capacity);std::deque<double> fifo;
int operations=capacity==QSMC_MAX_RING_CAPACITY?capacity+23:7000;
for(int k=0;k<operations;k++){seed=1664525u*seed+1013904223u;double value=(int)(seed%100000)-50000;
if(k%37==0){ok=ok&&!ring.TryPush(INFINITY);}else{ok=ok&&ring.TryPush(value);fifo.push_back(value);if((int)fifo.size()>capacity)fifo.pop_front();}
ok=ok&&ring.Size()==(int)fifo.size()&&ring.ValidState();
if(!fifo.empty()){int i=seed%fifo.size();double found=123;ok=ok&&ring.TryAt(i,found)&&found==fifo[i];}
}
for(int i=0;i<(int)fifo.size();i++)ok=ok&&ring.At(i)==fifo[i];}
std::cout<<ok<<"\n";}
''', extra_prelude='#include <deque>\n' + RING_HOST)
        self.assertEqual(r['stdout'].strip(), '1')

    def test_rejected_retained_v170_payload_cannot_reenter_direct_publication(self):
        r = execute('Indicators/QSMC_SmcVpEngine.mq5', SUPPORT + r'''
int main(){Prepare();QSMC_EngineParams p;QSMC_InputEngineParams(p);auto retained=LatestV170;std::vector<MqlRates> peer;
fault_kind=2;auto outcome=QSMC_V170::EvaluateOutcome(mock_rates,peer,160,0,14,Engine.StructureBias(),Engine.ZoneBias(),Engine.LiquidityBias(),retained);fault_kind=0;
SAnalysisSnapshot next;QSMC_ResetAnalysisSnapshot(next);
bool published=QSMC_Analysis::Build(Engine,LatestMTF,retained,mock_rates,160,14,p,_Symbol,5,.01,next);
QSMC_DashboardSnapshot view{};bool legacy=QSMC_Dashboard::Build(Engine,LatestMTF,retained,mock_rates,160,14,view);
std::cout<<(outcome==QSMC_CONTEXT_REJECTED)<<" "<<retained.valid<<" "<<published<<" "<<legacy<<"\n";}
''', True, FAULTS + HOST + SMALL_FAULTS)
        self.assertEqual(r['stdout'].strip(), '1 1 0 0',
                         'Rejected retained payload was accepted by payload-only publication APIs')

    def test_unavailable_retained_mtf_aggregate_cannot_reenter_direct_publication(self):
        r = execute('Indicators/QSMC_SmcVpEngine.mq5', SUPPORT + r'''
int main(){Prepare();QSMC_EngineParams p;QSMC_InputEngineParams(p);auto retained=LatestMTF;std::vector<MqlRates> missing;
auto outcome=QSMC_MTF::EvaluateOutcome(missing,0,missing,0,missing,0,3,3,retained);
SAnalysisSnapshot next;QSMC_ResetAnalysisSnapshot(next);
bool published=QSMC_Analysis::Build(Engine,retained,LatestV170,mock_rates,160,14,p,_Symbol,5,.01,next);
std::cout<<(outcome==QSMC_CONTEXT_UNAVAILABLE)<<" "<<retained.h1.ready<<" "<<published<<" "<<next.mtf_ready<<"\n";}
''', True, FAULTS + HOST)
        self.assertEqual(r['stdout'].strip(), '1 1 0 0',
                         'Unavailable retained aggregate was republished with ready frames')


if __name__ == '__main__':
    unittest.main()
