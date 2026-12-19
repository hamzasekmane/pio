#ifndef QSMC_SYMBOLPROXY_MQH
#define QSMC_SYMBOLPROXY_MQH
namespace QSMC_SymbolProxy {
// Resolve only among caller-provided candidates; no guessed broker suffix and no network request.
string Resolve(const string &candidates[],int n){for(int i=0;i<n&&i<ArraySize(candidates);i++){string s=candidates[i];if(s!=""&&SymbolInfoInteger(s,SYMBOL_EXIST))return s;}return "";}
}
#endif
