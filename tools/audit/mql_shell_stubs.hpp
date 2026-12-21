// HOST MOCKS ONLY for source-bridge control-flow tests. NOT a MetaTrader VM.
// CopyRates uses deterministic provided arrays for every timeframe, not a
// real broker. Chart APIs only acknowledge commands; no pixels/queue/timings.
#include <map>
using color=int;
using ENUM_TIMEFRAMES=int;
const int _Period=5,PERIOD_CURRENT=0,PERIOD_D1=1440,PERIOD_H4=240,PERIOD_H1=60,PERIOD_M15=15,PERIOD_M5=5;
const int INIT_PARAMETERS_INCORRECT=2,INIT_SUCCEEDED=0,INDICATOR_DATA=0,INDICATOR_SHORTNAME=1;
const int OBJ_RECTANGLE=1,OBJ_TREND=2,OBJPROP_COLOR=1,OBJPROP_BACK=2,OBJPROP_FILL=3,OBJPROP_STYLE=4,OBJPROP_WIDTH=5,OBJPROP_SELECTABLE=6,OBJPROP_TOOLTIP=7,OBJPROP_RAY_RIGHT=8;
const int STYLE_DASH=1,STYLE_SOLID=0;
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
template<class T> void SetIndexBuffer(int,std::vector<T>&,int){}
void IndicatorSetString(int,const string&){}
template<class T> void ArraySetAsSeries(std::vector<T> &a,bool value){mock_series[&a]=value;}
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
bool ObjectCreate(long,const string &name,int,int,datetime,double p1,datetime,double p2){mock_objects[name]={p1,p2};return true;}
bool ObjectMove(long,const string &name,int anchor,datetime,double p){mock_objects[name][anchor]=p;return true;}
template<class T> bool ObjectSetInteger(long,const string&,int,T){return true;}
bool ObjectSetString(long,const string&,int,const string&){return true;}
int ObjectsDeleteAll(long,const string &prefix){int n=0;for(auto i=mock_objects.begin();i!=mock_objects.end();){if(i->first.rfind(prefix,0)==0){i=mock_objects.erase(i);n++;}else ++i;}return n;}
void ChartRedraw(long){}
