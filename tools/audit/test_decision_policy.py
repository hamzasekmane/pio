"""Approved policy A regressions on actual source via a LIMITED C++ bridge.

NOT native MQL5. Exposes private fields only in temporary C++ fixtures.
The baseline artifact is frozen BEFORE any production change. Default runs
never rewrite it. Run: python3 -m unittest discover -s tools/audit -p test_decision_policy.py
"""
import itertools
import json
from pathlib import Path
import unittest
from mql_subset_adapter import execute, ROOT

FIXTURE = ROOT / 'tools/audit/decision_policy_baseline.json'


def engine_vectors():
    return execute('Include/QSMC/QSMC_SvpEngine.mqh', r'''
int main(){
for(int s=-1;s<=1;s++)for(int z=-1;z<=1;z++)for(int l=-1;l<=1;l++)for(int h=-1;h<=1;h++)for(int mode=0;mode<5;mode++){
CQSMCEngine e;e.m_bias=(QSMC_Bias)s;e.m_zone_bias=(QSMC_Bias)z;e.m_liq_bias=(QSMC_Bias)l;
if(mode==1)e.m_last_high=14;
if(mode==2)e.m_last_low=5;
if(mode==3||mode==4){e.m_signals.Register(QSMC_BIAS_BULL,90,100,10,0,10000);if(mode==4)e.m_signals.s[0].state=QSMC_SIGNAL_CONFIRMED;}
auto d=e.Decide((QSMC_Bias)h);
std::cout<<s<<" "<<z<<" "<<l<<" "<<h<<" "<<mode<<" "<<(int)d.output<<" "<<(int)d.bias<<" "<<d.score<<"\n";
}}
''', True)


def scalar_vectors():
    # Reuse the prior scalar-header adapter; this does not run Engine.
    import tree_review
    return tree_review.scalar_adapter(
        (ROOT / tree_review.TREE).read_text(), (ROOT / tree_review.DECISION).read_text())[0]


class DecisionPolicy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = engine_vectors()
        cls.actual = [list(map(int, line.split())) for line in cls.evidence['stdout'].splitlines()]
        cls.baseline = json.loads(FIXTURE.read_text())
        cls.scalar = scalar_vectors()

    def test_all_existing_engine_outcomes_unchanged(self):
        # 81 fact/HTF combinations x5 pending-state branches; reasons may be
        # improved later, but output/bias/score must not silently change.
        self.assertEqual(len(self.actual), 405)
        self.assertEqual(self.actual, self.baseline['engine_vectors'])

    def test_all_54_legal_tree_fact_vectors_preserve_engine_authority(self):
        rows = {(s,z,l,h,mode):(out,bias,score) for s,z,l,h,mode,out,bias,score in self.actual}
        seen = set()
        for s,z,l,exp in itertools.product([-1,0,1],[-1,0,1],[-1,0,1],[0,1]):
            with self.subTest(s=s,z=z,l=l,exp=exp):
                score=2*s+z+l
                bias=1 if score>=3 else -1 if score<=-3 else 0
                out=2 if bias>0 else 3 if bias<0 else 0
                self.assertEqual(rows[s,z,l,0,0], (out,bias,score))
                self.assertEqual(self.scalar['D'][s,l,z,0], (bias,score))
                seen.add((s,z,l,exp))
        self.assertEqual(len(seen),54)

    def test_all_24_disagreements_are_retained_as_diagnostics(self):
        disagreements=[]
        for key,tree in self.scalar['T'].items():
            s,z,l,exp=key
            if tree[0] != self.scalar['D'][s,l,z,0][0]:
                disagreements.append(list(key))
        self.assertEqual(len(disagreements),24)
        self.assertEqual(sorted(disagreements),sorted(self.baseline['disagreement_vectors']))

    def test_empty_and_confirmed_trigger_conditions_do_not_add_score(self):
        rows = {(s,z,l,h,mode):(out,bias,score) for s,z,l,h,mode,out,bias,score in self.actual}
        self.assertEqual(rows[0,0,0,0,0], (0,0,0))  # empty => NO CLEAR SETUP
        self.assertEqual(rows[0,0,0,0,3], (1,0,0))  # pending => WATCH, not vote
        self.assertEqual(rows[0,0,0,0,4], (1,0,0))  # confirmed => WATCH, still0
        for s,z,l,h in itertools.product([-1,0,1],repeat=4):
            self.assertEqual(rows[s,z,l,h,0][1:], rows[s,z,l,h,4][1:])
        self.assertEqual(rows[1,0,0,-1,0], (1,0,1)) # contradiction => WATCH
        self.assertEqual(rows[1,1,1,-1,0], (2,1,3)) # tally remains decisive

    def test_missing_neutral_and_contradictory_mtf(self):
        result=execute('Include/QSMC/QSMC_SvpMTF.mqh',r'''
int main(){
QSMC_MTFSnapshot o{};
// Even stale stored biases on NOT READY levels must not contribute.
o.d1.bias=QSMC_BIAS_BULL;o.h4.bias=QSMC_BIAS_BEAR;
bool ready=QSMC_MTF::Aggregate(o);std::cout<<ready<<" "<<o.bias<<" "<<o.conflict<<"\n";
o.d1.ready=true;o.d1.bias=QSMC_BIAS_NEUTRAL;
ready=QSMC_MTF::Aggregate(o);std::cout<<ready<<" "<<o.bias<<" "<<o.conflict<<"\n";
o.d1.bias=QSMC_BIAS_BULL;o.h4.ready=true;
ready=QSMC_MTF::Aggregate(o);std::cout<<ready<<" "<<o.bias<<" "<<o.conflict<<"\n";
o.h4.bias=QSMC_BIAS_BULL;
ready=QSMC_MTF::Aggregate(o);std::cout<<ready<<" "<<o.bias<<" "<<o.conflict<<"\n";
}
''')
        self.assertEqual(result['stdout'].splitlines(),['0 0 0','1 0 0','1 0 1','1 1 0'])


if __name__=='__main__':
    unittest.main()
