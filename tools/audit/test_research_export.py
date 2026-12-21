"""Actual exporter source under file/provider mocks; NOT native MT5 I/O proof."""
import unittest
from mql_subset_adapter import execute

HOST=r'''
#include <map>
const int _Period=5,FILE_WRITE=1,FILE_CSV=2,FILE_ANSI=4,FILE_TXT=8,CP_UTF8=65001,INVALID_HANDLE=-1;
std::map<string,int> names;std::map<int,std::vector<std::vector<string>>> files;bool write_fail=false;
int PeriodSeconds(int p){return p*60;}
int StringFind(const string &s,const string &x){auto p=s.find(x);return p==string::npos?-1:(int)p;}
template<class T> void ArraySetAsSeries(T &,bool){}
bool FileIsExist(const string &s){return names.count(s);}
int FileOpen(const string &s,int,int,int){int id=names.size()+1;names[s]=id;return id;}
void FileClose(int){} void FileFlush(int){}
bool FileDelete(const string &s){return names.erase(s)>0;}
template<class T> string Field(T x){std::ostringstream s;s<<x;return s.str();}
template<class... A> unsigned FileWrite(int h,A... a){if(write_fail)return 0;files[h].push_back({Field(a)...});return 1;}
template<class... A> void Print(A... a){}
int CopyRates(const string &,int,int,int n,std::vector<MqlRates> &r){r.resize(n);double price=2000;
for(int i=0;i<n;i++){auto &b=r[i];b.time=1740960000+i*300;b.open=price;b.close=price+((i/8)%2==0?1.25:-1.25);b.high=std::max(b.open,b.close)+.2;b.low=std::min(b.open,b.close)-.15;b.tick_volume=100;b.spread=2;price=b.close;}return n;}
'''

class ResearchExport(unittest.TestCase):
    def test_contemporaneous_snapshot_export_no_overwrite_or_success_receipt_on_failure(self):
        r=execute('Scripts/QSMC/Export_ResearchObservations.mq5',r'''
int main(){ResearchBars=64;OnStart();bool ok=names.count("QSMC_research_COMPLETE.txt")&&files[names["QSMC_research_bars.csv"]].size()==65;
auto &rows=files[names["QSMC_research_observations.csv"]];std::map<string,bool> ids;ok=ok&&rows.size()>1;
for(int i=1;i<(int)rows.size();i++){ok=ok&&rows[i].size()==10&&!ids[rows[i][0]];ids[rows[i][0]]=true;}
auto before=files;OnStart();ok=ok&&files==before;
ExportName="failed";write_fail=true;OnStart();ok=ok&&!names.count("failed_COMPLETE.txt");
std::cout<<ok<<"\n";}
''',extra_prelude=HOST)
        self.assertEqual(r['stdout'].strip(),'1')

if __name__=='__main__':unittest.main()
