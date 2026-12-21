"""Real indicator lifecycle through host command ledgers, NOT MT5 pixels/runtime.
The old shell tests intentionally exercise OnCalculate directly. These tests
also execute OnInit, failures and cleanup with the diagnostics enabled.
"""
import unittest
from mql_subset_adapter import execute
from test_transaction_fault_matrix import FAULTS
from test_calculation_freshness import MOCKS, RUN
from test_context_sync import SETUP
from transaction_state_adapter import serializers, ENGINE_SIGNATURE, SHELL_SIGNATURE
from test_transaction_fault_matrix import STAGES

HOST = ('bool mock_reject_chart=false,mock_no_context=false;\n'
        'std::vector<string> display_logs;\n' + MOCKS
        .replace('template<class... A> void Print(A...){ }',
                 'template<class... A> void Print(A... a){std::ostringstream o;(o<<...<<a);display_logs.push_back(o.str());}')
        .replace('mock_copy_calls++;out.clear();',
                 'mock_copy_calls++;out.clear();if((mock_reject_chart&&cutoff==0)||(mock_no_context&&cutoff>0))return -1;'))
ANALYTICAL_SIGNATURE = SHELL_SIGNATURE.replace('Committed()', 'AnalyticalCommitted()').replace('Pack(s,mock_audit_prints);', 'Pack(s,g_chart_retry);').replace('for(auto &x:mock_objects){', 'for(auto &x:mock_objects){if(x.first.find("DIAG_")!=string::npos)continue;')
SUPPORT = serializers() + ENGINE_SIGNATURE + RUN + SETUP + ANALYTICAL_SIGNATURE + r'''
string DiagnosticText(){string s;for(auto &p:mock_object_text)if(mock_objects.count(p.first)&&p.first.find("DIAG_")!=string::npos)s+=p.second+"\n";return s;}
int Start(){int result=OnInit();ContextSetup();Dummy.resize(mock_rates.size());return result;}
'''

class ChartDisplayPipeline(unittest.TestCase):
    def run_source(self, body):
        r=execute('Indicators/QSMC_SmcVpEngine.mq5',SUPPORT+body,True,FAULTS+HOST)
        self.assertEqual(r['stdout'].strip(),'1',r['stdout'])

    def test_initialization_is_visible_before_any_tick_and_buffer_is_explicit(self):
        self.run_source(r'''
int main(){bool ok=OnInit()==INIT_SUCCEEDED;auto text=DiagnosticText();
ok=ok&&text.find("QSMC INITIALIZED")!=string::npos&&text.find("NOT_CALLED")!=string::npos&&mock_objects.size()>=9;
ok=ok&&mock_plot_properties.count(PLOT_EMPTY_VALUE)&&mock_plot_properties[PLOT_EMPTY_VALUE]==EMPTY_VALUE&&mock_plot_properties[PLOT_DRAW_TYPE]==DRAW_NONE;
for(auto &p:mock_objects)ok=ok&&mock_object_windows[p.first]==0;
std::cout<<ok<<"\n";}
''')

    def test_binding_and_plot_failures_cannot_return_initialization_success(self):
        self.run_source(r'''
int main(){mock_bind_ok=false;bool ok=OnInit()==INIT_FAILED&&!display_logs.empty();mock_bind_ok=true;OnDeinit(0);
mock_plot_ok=false;ok=ok&&OnInit()==INIT_FAILED;mock_plot_ok=true;OnDeinit(0);
std::cout<<ok<<"\n";}
''')

    def test_short_history_and_chart_copy_failure_are_visible_without_fake_analysis(self):
        self.run_source(r'''
int main(){bool ok=Start()==INIT_SUCCEEDED;mock_rates.resize(2);Dummy.resize(2);MockRun(0);
ok=ok&&DiagnosticText().find("CHART_HISTORY")!=string::npos&&Engine.LastProcessed()==0&&mock_comment.empty();
mock_rates.clear();mock_tf_rates.clear();ContextSetup();Dummy.resize(mock_rates.size());mock_reject_chart=true;MockRun(0);
ok=ok&&DiagnosticText().find("CHART_DATA")!=string::npos&&Engine.LastProcessed()==0&&g_last_closed_time==0;
auto logs=display_logs.size();MockRun(0);ok=ok&&display_logs.size()==logs;
mock_reject_chart=false;MockRun(0);ok=ok&&g_last_closed_time==mock_rates[159].time&&!mock_comment.empty();
std::cout<<ok<<"\n";}
''')

    def test_failed_preparation_updates_only_diagnostics_and_same_time_retry_recovers(self):
        self.run_source(r'''
int main(){bool ok=Start()==INIT_SUCCEEDED;MockRun(0);auto before=EngineSig(Engine);auto display=mock_comment;auto time=g_last_closed_time;
auto b=mock_rates.back();b.time+=300;mock_rates.push_back(b);Dummy.resize(mock_rates.size());
audit_failure="dashboard_rendered";audit_seen=audit_hits=0;MockRun(161);
ok=ok&&audit_hits==1&&EngineSig(Engine)==before&&mock_comment==display&&g_last_closed_time==time;
auto text=DiagnosticText();ok=ok&&text.find("DASHBOARD_TEXT")!=string::npos&&text.find("not committed")!=string::npos;
audit_failure="";MockRun(161);ok=ok&&g_last_closed_time==mock_rates[160].time&&DiagnosticText().find("PUBLISHED")!=string::npos;
std::cout<<ok<<"\n";}
''')

    def test_neutral_and_optional_unavailable_still_render_real_state(self):
        self.run_source(r'''
int main(){bool ok=Start()==INIT_SUCCEEDED;for(auto &b:mock_rates)b.open=b.close=b.low=b.high=2000;mock_no_context=true;MockRun(0);
auto text=DiagnosticText();ok=ok&&g_last_closed_time==mock_rates[159].time&&Engine.ZoneCount()==0&&!mock_comment.empty();
ok=ok&&text.find("UNAVAILABLE")!=string::npos&&text.find("PUBLISHED")!=string::npos&&text.find("score=0")!=string::npos;
for(double x:Dummy)ok=ok&&x==EMPTY_VALUE;
std::cout<<ok<<"\n";}
''')

    def test_zone_rendering_keeps_diagnostics_and_cleanup_is_owner_scoped(self):
        self.run_source(r'''
int main(){mock_objects["OTHER"]={1,2};bool ok=Start()==INIT_SUCCEEDED;MockRun(0);
int zones=0;for(auto &p:mock_objects)if(p.first.find("ANALYTIC_Z_")!=string::npos)zones++;
ok=ok&&Engine.ZoneCount()>0&&zones>0&&DiagnosticText().find("PUBLISHED")!=string::npos;
ChartObjects.Clear();ok=ok&&!DiagnosticText().empty();OnDeinit(0);ok=ok&&mock_objects.size()==1&&mock_objects.count("OTHER");
ok=ok&&OnInit()==INIT_SUCCEEDED&&mock_objects.size()==10;OnDeinit(0);ok=ok&&mock_objects.size()==1;
std::cout<<ok<<"\n";}
''')

    def test_object_failure_is_reported_and_does_not_claim_chart_success(self):
        self.run_source(r'''
int main(){bool ok=Start()==INIT_SUCCEEDED;mock_object_ok=false;MockRun(0);
auto text=DiagnosticText();ok=ok&&g_last_closed_time==mock_rates[159].time&&text.find("chart: FAILED")!=string::npos;
bool logged=false;for(auto &s:display_logs)if(s.find("ObjectCreate")!=string::npos)logged=true;ok=ok&&logged;
mock_object_ok=true;mock_millis+=1100;MockRun(161);ok=ok&&DiagnosticText().find("COMMANDS_OK")!=string::npos;
std::cout<<ok<<"\n";}
''')

    def test_diagnostic_resource_failure_rejects_attach_with_logs(self):
        self.run_source(r'''
int main(){mock_object_ok=false;bool ok=OnInit()==INIT_FAILED&&!display_logs.empty();OnDeinit(0);
mock_object_ok=true;mock_property_ok=false;ok=ok&&OnInit()==INIT_FAILED;OnDeinit(0);
std::cout<<ok<<"\n";}
''')

    def test_every_transaction_boundary_with_initialized_ui_preserves_analytical_state(self):
        body=r'''
int main(){bool ok=Start()==INIT_SUCCEEDED;MockRun(0);
for(auto stage:std::vector<string>{STAGES}){
auto b=mock_rates.back();b.time+=300;mock_rates.push_back(b);Dummy.resize(mock_rates.size(),EMPTY_VALUE);
auto before=AnalyticalCommitted();audit_failure=stage;audit_seen=audit_hits=0;
int previous=mock_rates.size()-1;MockRun(previous);
ok=ok&&audit_hits>0&&AnalyticalCommitted()==before&&DiagnosticText().find("BLOCKED")!=string::npos;
audit_failure="";MockRun(previous);ok=ok&&g_last_closed_time==mock_rates[mock_rates.size()-2].time;
}
std::cout<<ok<<"\n";}
'''.replace('STAGES',','.join('"'+stage+'"' for stage in STAGES))
        self.run_source(body)

    def test_chart_move_and_property_failures_propagate(self):
        self.run_source(r'''
int main(){bool ok=Start()==INIT_SUCCEEDED;
ok=ok&&ChartObjects.DrawZone(1,300,10,600,11,clrGold);
mock_move_ok=false;ok=ok&&!ChartObjects.DrawZone(1,300,10,900,11,clrGold);mock_move_ok=true;
mock_property_ok=false;ok=ok&&!ChartObjects.DrawZone(1,300,10,900,11,clrGold)&&!ChartObjects.DrawLevel("T",300,10,900,10,clrGold);
std::cout<<ok<<"\n";}
''')

    def test_resize_repositions_and_unchanged_idle_tick_avoids_repainting(self):
        self.run_source(r'''
int main(){bool ok=Start()==INIT_SUCCEEDED;MockRun(0);MockRun(161);auto redraws=mock_redraws;MockRun(161);ok=ok&&mock_redraws==redraws;
mock_chart_width=400;mock_chart_height=400;long l=0;double d=0;string s="";OnChartEvent(CHARTEVENT_CHART_CHANGE,l,d,s);
bool checked=false;for(auto &p:mock_object_properties)if(p.first.find("DIAG_BG")!=string::npos){checked=true;ok=ok&&p.second[OBJPROP_XSIZE]==384&&p.second[OBJPROP_YDISTANCE]==246;}
ok=ok&&checked;std::cout<<ok<<"\n";}
''')

if __name__=='__main__':unittest.main()
