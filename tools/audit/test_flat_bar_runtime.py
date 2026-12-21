"""Synthetic OHLC review: leaf -> V170 -> actual indicator lifecycle.
NOT native MT5, broker history, pixel visibility or entry-performance evidence.
"""
import unittest
from mql_subset_adapter import execute
from test_chart_display_pipeline import SUPPORT, FAULTS, HOST

ENTRY = 'Indicators/QSMC_SmcVpEngine.mq5'
FIXTURES = r'''
void FlatAt(int index,double price){auto &b=mock_rates[index];b.open=b.high=b.low=b.close=price;b.tick_volume=57;}
unsigned long market_seed=1;
int MarketNext(int bound){market_seed=market_seed*1664525UL+1013904223UL;return (int)((market_seed>>8)%bound);}
void Market(int seed,int n,int mode){
market_seed=seed;mock_rates.clear();mock_tf_rates.clear();mock_tf_unavailable.clear();mock_comment="";
int price=280004;datetime t=1736121600;
for(int i=0;i<n;i++){
MqlRates b{};int o=price;
int delta=mode==1?15:(mode==2?-15:MarketNext(401)-200);
if(i%7!=0)price+=delta;
b.open=o/100.0;b.close=price/100.0;
b.high=(MathMax(o,price)+(i%7==0?0:MarketNext(130)))/100.0;
b.low=(MathMin(o,price)-(i%7==0?0:MarketNext(130)))/100.0;
b.time=t+(long)i*300+(i>=n/2?172800:0); // session/weekend-like gap; still chronological
b.tick_volume=mode==3?0:1+MarketNext(1500);b.spread=10+MarketNext(40);
mock_rates.push_back(b);
}
}
void Fresh(){OnDeinit(0);Engine.Reset();Integrity.Reset();LatestMTF={};LatestV170={};mock_tf_rates.clear();mock_tf_unavailable.clear();mock_objects.clear();mock_comment="";OnInit();}
'''

class FlatBarRuntime(unittest.TestCase):
    def test_typical_price_is_exact_for_valid_flat_prices_of_both_signs(self):
        r=execute('Include/QSMC/QSMC_Math.mqh',r'''
int main(){bool ok=true;
for(int p=1;p<500000;p++)for(int sign:std::vector<int>{-1,1}){
MqlRates b{};b.time=1;b.open=b.high=b.low=b.close=sign*p/100.0;
double out=123;ok=QSMC_Math::TypicalPrice(b,out)&&out==b.close&&ok;
}
MqlRates bad{};bad.low=bad.high=2800.04;bad.close=2801;bad.open=2800.04;double out=123;
ok=ok&&!QSMC_Math::TypicalPrice(bad,out)&&out==123;
bad.open=bad.close=bad.high=bad.low=INFINITY;ok=ok&&!QSMC_Math::TypicalPrice(bad,out)&&out==123;
std::cout<<ok<<"\n";}
''')
        self.assertEqual(r['stdout'].strip(),'1')

    def test_flat_bar_does_not_poison_nodes_profile_or_v170(self):
        r=execute(ENTRY,SUPPORT+FIXTURES+r'''
int main(){Start();for(auto &b:mock_rates){b.open+=800;b.high+=800;b.low+=800;b.close+=800;}
FlatAt(50,2800.04);QSMC_NodeResult nodes{};QSMC_VolumeProfile profile{};QSMC_V170Snapshot v{};
bool ok=QSMC_Nodes::Build(mock_rates,160,32,nodes)&&QSMC_VolumeProfileEngine::Build(mock_rates,160,32,.7,profile);
auto outcome=QSMC_V170::EvaluateOutcome(mock_rates,NoPeerRates,160,0,14,QSMC_BIAS_NEUTRAL,QSMC_BIAS_NEUTRAL,QSMC_BIAS_NEUTRAL,v);
ok=ok&&outcome==QSMC_CONTEXT_READY&&v.valid&&profile.valid&&nodes.poc==profile.poc;
std::cout<<ok<<"\n";}
''',True,FAULTS+HOST)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_attach_new_bar_same_count_replay_and_rejected_data_recovery(self):
        r=execute(ENTRY,SUPPORT+FIXTURES+r'''
int main(){Start();FlatAt(50,2800.04);MockRun(0);bool ok=g_last_closed_time==mock_rates[159].time&&!mock_comment.empty()&&LatestV170.valid;
auto before=AnalyticalCommitted();MockRun(161);ok=ok&&AnalyticalCommitted()==before;
// Rolling retained history advances with unchanged rates_total.
auto b=mock_rates.back();b.time+=300;mock_rates.erase(mock_rates.begin());mock_rates.push_back(b);MockRun(161,true);
ok=ok&&g_last_closed_time==mock_rates[159].time&&LatestV170.valid;
MockRun(0);ok=ok&&g_last_closed_time==mock_rates[159].time;before=AnalyticalCommitted();
// Invalid OHLC is still rejected atomically, never turned into neutral data.
auto valid=mock_rates[50];mock_rates[50].close=mock_rates[50].high+1;MockRun(0);
ok=ok&&AnalyticalCommitted()==before&&DiagnosticText().find("BLOCKED [CHART_DATA]")!=string::npos;
mock_rates[50]=valid;MockRun(0);ok=ok&&g_last_closed_time==mock_rates[159].time&&DiagnosticText().find("PUBLISHED")!=string::npos;
std::cout<<ok<<"\n";}
''',True,FAULTS+HOST)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_seeded_trending_ranging_gaps_zero_volume_and_flat_candles_publish(self):
        r=execute(ENTRY,SUPPORT+FIXTURES+r'''
int main(){bool ok=true;int published=0,with_zones=0;
for(int mode=0;mode<4;mode++)for(int seed=1;seed<=8;seed++){
Fresh();Market(seed,401,mode);Dummy.resize(mock_rates.size());MockRun(0);
bool accepted=g_last_closed_time==mock_rates[399].time&&!mock_comment.empty();
if(accepted)published++;if(Engine.ZoneCount()>0)with_zones++;
ok=ok&&accepted&&DiagnosticText().find("PUBLISHED")!=string::npos;
}
std::cout<<(ok&&published==32&&with_zones>0)<<"\n";}
''',True,FAULTS+HOST)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_distinct_timeframe_feeds_and_optional_peer_recover_without_stale_alert(self):
        # Positional chart copies use chart rates; cutoff context copies use
        # independent feeds. This is a host model, NOT broker acquisition.
        host=HOST.replace('(mock_tf_rates.count(frame)?mock_tf_rates[frame]:mock_rates)',
                          '((cutoff>0&&mock_tf_rates.count(frame))?mock_tf_rates[frame]:mock_rates)')
        r=execute(ENTRY,SUPPORT+FIXTURES+r'''
int main(){Fresh();Market(7,401,0);Dummy.resize(mock_rates.size());
datetime cutoff=mock_rates[399].time+300;
for(int frame:std::vector<int>{PERIOD_D1,PERIOD_H4,PERIOD_H1,PERIOD_M15,PERIOD_M5}){
long seconds=PeriodSeconds(frame);datetime end=cutoff-cutoff%seconds;auto &feed=mock_tf_rates[frame];
for(int i=0;i<132;i++){MqlRates b{};b.time=end+(i-130)*seconds;b.open=2800+i*.1;b.close=b.open+.05;b.high=b.open+.5;b.low=b.open-.5;b.tick_volume=30;feed.push_back(b);}
}
PeerSymbol="PEER";mock_peer_unavailable=true;MockRun(0);
bool ok=g_last_closed_time==mock_rates[399].time&&LatestMTF.d1.ready&&LatestMTF.h4.ready&&LatestMTF.h1.ready&&LatestMTF.m15.ready&&LatestMTF.m5.ready&&g_context_retry;
ok=ok&&LatestMTF.d1.asof+86400<=cutoff&&LatestMTF.h4.asof+14400<=cutoff&&LatestMTF.h1.asof+3600<=cutoff&&LatestMTF.m15.asof+900<=cutoff&&LatestMTF.m5.asof+300<=cutoff;
mock_peer_rates=mock_rates;mock_peer_unavailable=false;mock_millis+=1100;AlertOnDecisionChange=true;int alerts=mock_alerts;MockRun(401);
ok=ok&&LatestV170.smt.available&&!g_context_retry&&mock_alerts==alerts&&DiagnosticText().find("PUBLISHED")!=string::npos;
std::cout<<ok<<"\n";}
''',True,FAULTS+host)
        self.assertEqual(r['stdout'].strip(),'1')

    def test_native_counterpart_through_host_bridge_only(self):
        r=execute('Scripts/QSMC/Test_FlatBarPublication.mq5','int main(){OnStart();}',extra_prelude=r'''
#define MathSin std::sin
template<class... A> void Print(A... a){(std::cout<<...<<a)<<"\n";}
''')
        self.assertNotIn('FAIL',r['stdout'])
        self.assertEqual(r['stdout'].count('PASS'),6,r['stdout'])

if __name__=='__main__':unittest.main()
