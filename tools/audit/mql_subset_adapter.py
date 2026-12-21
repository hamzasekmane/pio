"""Limited C++ syntax bridge for source-derived regression tests, NOT MQL5.

Reads actual headers recursively. Rewrites MQL dynamic arrays to std::vector,
string literals/casts to std::string, and optionally exposes private fields for
fixture seeding. Supplies UTC/numeric/array primitives. Does NOT emulate MT5
initialization, CopyRates, chart queues, alerts, broker metadata or event ABI.
Never use its success as native compilation/execution evidence.
"""
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PRELUDE = r'''
#include <algorithm>
#include <cmath>
#include <cfloat>
#include <ctime>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
using string=std::string;
using datetime=long long;
const int _Digits=5;
const double _Point=.01;
const string _Symbol="TEST";
struct MqlRates { datetime time=0; double open=0,high=0,low=0,close=0; long tick_volume=0; int spread=0; long real_volume=0; };
struct MqlDateTime { int year,mon,day,hour,min,sec,day_of_week,day_of_year; };
bool TimeToStruct(datetime t,MqlDateTime &out){std::time_t tt=t;auto p=std::gmtime(&tt);if(!p)return false;out={p->tm_year+1900,p->tm_mon+1,p->tm_mday,p->tm_hour,p->tm_min,p->tm_sec,p->tm_wday,p->tm_yday};return true;}
string IntegerToString(long long v){return std::to_string(v);}
string DoubleToString(double v,int n){std::ostringstream s;s<<std::fixed<<std::setprecision(n)<<v;return s.str();}
int StringLen(const string &s){return s.size();}
string StringSubstr(const string &s,int start,int count=-1){return s.substr(start,count<0?string::npos:(size_t)count);}
void StringReplace(string &s,const string &a,const string &b){size_t p=0;while((p=s.find(a,p))!=string::npos){s.replace(p,a.size(),b);p+=b.size();}}
template<class A,class B> auto MathMax(A a,B b){return a>b?a:b;}
template<class A,class B> auto MathMin(A a,B b){return a<b?a:b;}
#define MathAbs std::abs
#define MathExp std::exp
#define MathPow std::pow
#define MathLog std::log
#define MathFloor std::floor
#define MathCeil std::ceil
#define MathRound std::round
#define MathSqrt std::sqrt
#define MathIsValidNumber std::isfinite
template<class T> void ZeroMemory(T &v){v=T{};}
template<class T> bool ArraySwap(std::vector<T> &a,std::vector<T> &b){a.swap(b);return true;}
template<class T> int ArraySize(const std::vector<T> &v){return v.size();}
template<class T,size_t N> int ArraySize(const T (&)[N]){return N;}
template<class T> int ArrayResize(std::vector<T> &v,int n){v.resize(n);return n;}
template<class T> void ArraySort(std::vector<T> &v){std::sort(v.begin(),v.end());}
template<class T,class V> void ArrayInitialize(std::vector<T> &v,V x){std::fill(v.begin(),v.end(),x);}
template<class T> int ArrayCopy(std::vector<T> &d,const std::vector<T> &s,int di=0,int si=0,int n=-1){if(n<0)n=s.size()-si;if((int)d.size()<di+n)d.resize(di+n);std::copy_n(s.begin()+si,n,d.begin()+di);return n;}
'''


def headers(entry, seen=None):
    if seen is None:
        seen = set()
    path = ROOT / entry
    if path in seen:
        return ''
    seen.add(path)
    def include(m):
        target = Path('Include') / m[2] if m[1] == '<' else path.parent.relative_to(ROOT) / m[2]
        return headers(target, seen)
    return re.sub(r'^\s*#include\s*([<"])([^>"\n]+)[>"]', include, path.read_text(), flags=re.M)


def translate(text, expose_private=False):
    # Tokenize comments/strings first: never rewrite comment contents.
    tokens = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"')
    text = tokens.sub(lambda m: '' if m[0].startswith(('/', '/*')) else 'string('+m[0]+')', text)
    text = re.sub(r'^\s*#property[^\n]*', '', text, flags=re.M)
    text = re.sub(r'^input\s+', '', text, flags=re.M)
    text = re.sub(r'\b(\w+)\s+(\w+\[\](?:,\s*\w+\[\])+);', lambda m: ''.join(m[1]+' '+v.strip()+';' for v in m[2].split(',')), text)
    text = re.sub(r'\b(const\s+)?(\w+)\s*&\s*(\w+)\[\]', lambda m: (m[1] or '')+'std::vector<'+m[2]+'> &'+m[3], text)
    text = re.sub(r'\b(\w+)\s+(\w+)\[\]', r'std::vector<\1> \2', text)
    # Fixed arrays also use vector so MQL's array-reference parameter model
    # works for both fixed and dynamic arrays in this limited bridge.
    text = re.sub(r'\b(?!return\b)(\w+)\s+(\w+)\[(\w+)\](?=;)', r'std::vector<\1> \2 = std::vector<\1>(\3)', text)
    text = re.sub(r'\(string\)\s*([\w.]+\(\s*\))', r'IntegerToString(\1)', text)
    text = re.sub(r'\(string\)\s*([\w.]+)', r'IntegerToString(\1)', text)
    if expose_private:
        text = re.sub(r'\bprivate\s*:', 'public:', text)
    return text


def execute(entry, main, expose_private=False, extra_prelude=''):
    code = PRELUDE + extra_prelude + translate(headers(entry), expose_private) + '\n' + main
    with tempfile.TemporaryDirectory(prefix='qsmc_source_') as td:
        src, exe = Path(td) / 'source.cpp', Path(td) / 'source'
        src.write_text(code)
        c = subprocess.run(['g++', '-std=c++17', '-O0', '-Wall', '-Wextra', str(src), '-o', str(exe)], capture_output=True, text=True)
        if c.returncode:
            raise RuntimeError('C++ syntax bridge failed (NOT a native MQL result):\n'+c.stderr)
        r = subprocess.run([str(exe)], capture_output=True, text=True)
        if r.returncode:
            raise AssertionError(r.stdout+'\n'+r.stderr)
        return {'stdout': r.stdout, 'compile_warnings': c.stderr,
                'scope': 'Actual source through limited C++ syntax bridge; NOT native MQL5 verification.'}
