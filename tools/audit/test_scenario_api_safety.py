"""Scenario test/replay utility bounds and atomic result publication, NOT native MT5.
Baseline-only volume-token shim permits runtime regressions despite the known
schema typo; a separate test fails that typo, and no shim is used after repair.
"""
import unittest
from mql_subset_adapter import ROOT, execute

ENTRY='Include/QSMC/QSMC_SvpScenario.mqh'
SETUP=r'''
std::vector<QSMC_ScenarioStep> Steps(){std::vector<QSMC_ScenarioStep> s(5);for(int i=0;i<5;i++){s[i].time=(i+1)*300;s[i].o=s[i].c=10;s[i].h=11;s[i].l=9;}return s;}
std::vector<QSMC_ScenarioExpectation> Exps(){return {{4,0,0,0,-1,"quiet"}};}
string Sig(const QSMC_ScenarioResult &s){return std::to_string(s.total)+"|"+std::to_string(s.passed)+"|"+std::to_string(s.failed)+"|"+s.first_failure;}
'''
def run(main, extra=''):
    text=(ROOT/ENTRY).read_text()
    shim='#define volume real_volume\n' if '.volume=' in text else ''
    return execute(ENTRY,SETUP+main,extra_prelude=extra+shim)

class ScenarioAPISafety(unittest.TestCase):
    def test_native_rates_schema_uses_real_volume(self):
        text=(ROOT/ENTRY).read_text();self.assertNotIn('.volume=',text);self.assertIn('.real_volume=0',text)

    def test_invalid_prefix_params_and_derived_failure_preserve_result_then_retry(self):
        r=run(r'''
int main(){auto s=Steps();auto x=Exps();QSMC_EngineParams p;QSMC_DefaultEngineParams(p);QSMC_ScenarioResult o{7,6,1,"prior"};auto prior=Sig(o);bool ok=true;
for(int fault=0;fault<4;fault++){s=Steps();QSMC_DefaultEngineParams(p);
if(fault==0)s[2].c=INFINITY;if(fault==1)s[2].time=s[1].time;if(fault==2)p.point=0;
if(fault==3)for(int i=0;i<5;i++)s[i].time=9223372036854775000LL+i;
bool rejected=!QSMC_Scenario::Run(s,5,x,1,p,o);ok=ok&&rejected&&Sig(o)==prior;}
s=Steps();QSMC_DefaultEngineParams(p);ok=ok&&QSMC_Scenario::Run(s,5,x,1,p,o)&&o.total==1&&o.passed==1&&o.failed==0;
auto saved=Sig(o);ok=ok&&QSMC_Scenario::Run(s,5,x,1,p,o)&&Sig(o)==saved;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_count_allocation_guards_before_unsafe_calls_and_failed_allocation_retry(self):
        text=(ROOT/ENTRY).read_text()
        for guard in ('nsteps>ArraySize(steps)','nexps>ArraySize(exps)','ArrayResize(r,nsteps)!=nsteps','ArrayResize(touched,nexps)!=nexps'):
            self.assertIn(guard,text)
        r=run(r'''
int main(){auto s=Steps();auto x=Exps();QSMC_EngineParams p;QSMC_DefaultEngineParams(p);QSMC_ScenarioResult o{7,6,1,"prior"};auto old=Sig(o);bool ok=true;
for(int count:std::vector<int>{-1,0,6,2147483647})ok=ok&&!QSMC_Scenario::Run(s,count,x,1,p,o)&&Sig(o)==old;
for(int count:std::vector<int>{-1,0,2,2147483647})ok=ok&&!QSMC_Scenario::Run(s,5,x,count,p,o)&&Sig(o)==old;
for(int k:std::vector<int>{1,2}){allocation_fault=k;ok=ok&&!QSMC_Scenario::Run(s,5,x,1,p,o)&&Sig(o)==old;allocation_fault=0;}
ok=ok&&QSMC_Scenario::Run(s,5,x,1,p,o)&&o.passed==1;std::cout<<ok<<"\n";}
''',r'''
int allocation_fault=0;
template<> int ArrayResize(std::vector<MqlRates> &v,int n){if(allocation_fault==1)return -1;v.resize(n);return n;}
template<> int ArrayResize(std::vector<bool> &v,int n){if(allocation_fault==2)return -1;v.resize(n);return n;}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_invalid_expectation_domains_reject_but_unmet_expectations_are_valid_results(self):
        r=run(r'''
int main(){auto s=Steps();QSMC_EngineParams p;QSMC_DefaultEngineParams(p);QSMC_ScenarioResult o{7,6,1,"prior"};auto old=Sig(o);bool ok=true;
for(int k=0;k<5;k++){auto x=Exps();if(k==0)x[0].decision=4;if(k==1)x[0].last_event=4;if(k==2)x[0].min_active=-2;if(k==3)x[0].max_active=-2;if(k==4){x[0].min_active=2;x[0].max_active=1;}
ok=ok&&!QSMC_Scenario::Run(s,5,x,1,p,o)&&Sig(o)==old;}
auto x=Exps();x[0].step=999;ok=ok&&QSMC_Scenario::Run(s,5,x,1,p,o)&&o.total==1&&o.failed==1&&o.passed==0;
x=Exps();x[0].min_active=1;x[0].max_active=2;ok=ok&&QSMC_Scenario::Run(s,5,x,1,p,o)&&o.failed==1;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

if __name__=='__main__':unittest.main()
