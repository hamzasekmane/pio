// HOST MOCKS ONLY for source-bridge control-flow tests. NOT a MetaTrader VM.
// CopyRates uses deterministic provided arrays for every timeframe, not a
// real broker. Chart APIs only acknowledge commands; no pixels/queue/timings.
#include <map>
using color=int;
using ENUM_TIMEFRAMES=int;
using ENUM_OBJECT=int;
using ENUM_OBJECT_PROPERTY_INTEGER=int;
using ENUM_OBJECT_PROPERTY_STRING=int;
const int _Period=5,PERIOD_CURRENT=0,PERIOD_D1=1440,PERIOD_H4=240,PERIOD_H1=60,PERIOD_M15=15,PERIOD_M5=5;
const int INIT_PARAMETERS_INCORRECT=2,INIT_FAILED=1,INIT_SUCCEEDED=0,INDICATOR_DATA=0,INDICATOR_SHORTNAME=1;
const int OBJ_RECTANGLE=1,OBJ_TREND=2,OBJPROP_COLOR=1,OBJPROP_BACK=2,OBJPROP_FILL=3,OBJPROP_STYLE=4,OBJPROP_WIDTH=5,OBJPROP_SELECTABLE=6,OBJPROP_TOOLTIP=7,OBJPROP_RAY_RIGHT=8;
const int STYLE_DASH=1,STYLE_SOLID=0;
const int DRAW_NONE=0,PLOT_DRAW_TYPE=1,PLOT_EMPTY_VALUE=2,PLOT_LABEL=3;
const double EMPTY_VALUE=DBL_MAX;
const int OBJ_RECTANGLE_LABEL=3,OBJ_LABEL=4,OBJPROP_TEXT=9,OBJPROP_BGCOLOR=10,OBJPROP_CORNER=11,OBJPROP_XDISTANCE=12,OBJPROP_YDISTANCE=13,OBJPROP_XSIZE=14,OBJPROP_YSIZE=15,OBJPROP_FONTSIZE=16,OBJPROP_FONT=17,OBJPROP_ANCHOR=18,OBJPROP_HIDDEN=19,OBJPROP_ZORDER=20;
const int CORNER_LEFT_UPPER=0,ANCHOR_LEFT_UPPER=0,CHART_WIDTH_IN_PIXELS=1,CHART_HEIGHT_IN_PIXELS=2,CHARTEVENT_CHART_CHANGE=9;
const color clrBlack=0,clrWhite=6;
bool mock_bind_ok=true,mock_plot_ok=true,mock_object_ok=true,mock_property_ok=true,mock_move_ok=true;
std::map<string,string> mock_object_text;
std::map<string,std::map<int,long>> mock_object_properties;
std::map<int,double> mock_plot_properties;
std::map<string,int> mock_object_windows;
int mock_redraws=0,mock_chart_width=1000,mock_chart_height=700;
long ChartGetInteger(long,int property){return property==CHART_WIDTH_IN_PIXELS?mock_chart_width:mock_chart_height;}
const color clrDimGray=1,clrDodgerBlue=2,clrOrangeRed=3,clrGray=4,clrGold=5;
std::vector<MqlRates> mock_rates;
std::map<int,std::vector<MqlRates>> mock_tf_rates;
std::map<int,bool> mock_tf_unavailable;
std::vector<MqlRates> mock_peer_rates;
bool mock_peer_unavailable=false;
int mock_copy_calls=0;
string mock_comment;
ulong mock_millis=1000;
int mock_alerts=0;
std::map<const void*,bool> mock_series;
std::map<string,std::vector<double>> mock_objects;
int PeriodSeconds(int p){return p>0?p*60:300;}
ulong GetTickCount64(){return mock_millis;}
ulong GetMicrosecondCount(){return mock_millis*1000;}
long ChartID(){return 1;}
int GetLastError(){return 0;}
void ResetLastError(){}
template<class... A> void Print(A...){ }
template<class... A> void Alert(A...){mock_alerts++;}
void Comment(const string &s){mock_comment=s;}
template<class T> bool SetIndexBuffer(int,std::vector<T>&,int){return mock_bind_ok;}
bool IndicatorSetString(int,const string&){return true;}
bool PlotIndexSetInteger(int,int property,int value){mock_plot_properties[property]=value;return mock_plot_ok;}
bool PlotIndexSetDouble(int,int property,double value){mock_plot_properties[property]=value;return mock_plot_ok;}
bool PlotIndexSetString(int,int,const string&){return mock_plot_ok;}
template<class T> bool ArraySetAsSeries(std::vector<T> &a,bool value){mock_series[&a]=value;return true;}
template<class T> bool ArrayGetAsSeries(const std::vector<T> &a){return mock_series[&a];}
int MockCopy(const string &symbol,int frame,int n,std::vector<MqlRates> &out,datetime cutoff=0){
mock_copy_calls++;out.clear();if(symbol!=_Symbol&&mock_peer_unavailable)return -1;
if(symbol==_Symbol&&mock_tf_unavailable[frame])return -1;
auto source=(symbol!=_Symbol&&!mock_peer_rates.empty())?mock_peer_rates:(mock_tf_rates.count(frame)?mock_tf_rates[frame]:mock_rates);
if(cutoff>0){while(!source.empty()&&source.back().time>cutoff)source.pop_back();}
int k=std::min(n,(int)source.size());out.assign(source.end()-k,source.end());return k;}
int CopyRates(const string &s,int tf,int,int n,std::vector<MqlRates> &out){return MockCopy(s,tf,n,out);}
int CopyRates(const string &s,int tf,datetime cutoff,int n,std::vector<MqlRates> &out){return MockCopy(s,tf,n,out,cutoff);}
int ObjectFind(long,const string &name){return mock_objects.count(name)?0:-1;}
bool ObjectCreate(long,const string &name,int,int window,datetime,double p1,datetime,double p2){if(!mock_object_ok)return false;mock_object_windows[name]=window;mock_objects[name]={p1,p2};return true;}
bool ObjectCreate(long,const string &name,int,int window,datetime,double){if(!mock_object_ok)return false;mock_object_windows[name]=window;mock_objects[name]={0,0};return true;}
bool ObjectMove(long,const string &name,int anchor,datetime,double p){if(!mock_move_ok)return false;mock_objects[name][anchor]=p;return true;}
template<class T> bool ObjectSetInteger(long,const string &name,int property,T value){if(!mock_property_ok)return false;mock_object_properties[name][property]=(long)value;return true;}
bool ObjectSetString(long,const string &name,int property,const string &value){if(!mock_property_ok)return false;if(property==OBJPROP_TEXT)mock_object_text[name]=value;return true;}
int ObjectsDeleteAll(long,const string &prefix){int n=0;for(auto i=mock_objects.begin();i!=mock_objects.end();){if(i->first.rfind(prefix,0)==0){i=mock_objects.erase(i);n++;}else ++i;}return n;}
void ChartRedraw(long){mock_redraws++;}
