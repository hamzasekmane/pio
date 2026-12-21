// Offline closed-bar observation export. NOT a trading backtest or native test.
// Files remain partial unless the matching _COMPLETE.txt receipt exists.
#include <QSMC/QSMC_Analysis.mqh>
input int ResearchBars=1500;
input string ExportName="QSMC_research";
void OnStart(){
if(ResearchBars<32||ResearchBars>100000||StringLen(ExportName)<1||StringLen(ExportName)>80||StringFind(ExportName,"/")>=0||StringFind(ExportName,"\\")>=0||StringFind(ExportName,":")>=0){Print("FAIL invalid research export configuration");return;}
string bars_name=ExportName+"_bars.csv",obs_name=ExportName+"_observations.csv",receipt=ExportName+"_COMPLETE.txt";
if(FileIsExist(bars_name)||FileIsExist(obs_name)||FileIsExist(receipt)){Print("FAIL choose a NEW ExportName; existing exports are preserved");return;}
MqlRates bars[];ArraySetAsSeries(bars,false);
int copied=CopyRates(_Symbol,_Period,0,ResearchBars+1,bars),n=copied-1;
if(copied!=ResearchBars+1||copied>ArraySize(bars)||!QSMC_ValidateRates(bars,n)){Print("FAIL full closed history not available; load it and retry");return;}
int out=FileOpen(bars_name,FILE_WRITE|FILE_CSV|FILE_ANSI,',',CP_UTF8);
int observations=FileOpen(obs_name,FILE_WRITE|FILE_CSV|FILE_ANSI,',',CP_UTF8);
if(out==INVALID_HANDLE||observations==INVALID_HANDLE){if(out!=INVALID_HANDLE)FileClose(out);if(observations!=INVALID_HANDLE)FileClose(observations);Print("FAIL file open; no COMPLETE receipt");return;}
bool ok=FileWrite(out,"time","open","high","low","close","spread","tick_volume")>0
&&FileWrite(observations,"id","symbol","period_seconds","available_at","direction","low","high","invalidation","session","regime")>0;
QSMC_EngineParams params;QSMC_DefaultEngineParams(params);params.period_seconds=PeriodSeconds(_Period);params.point=_Point;
// Match the indicator's unchanged default POINTS-to-price conversions.
params.equal_tolerance=10*_Point;params.approach_distance=20*_Point;
CQSMCEngine engine;ulong last_exported_id=0;
QSMC_MTFSnapshot mtf;ZeroMemory(mtf);MqlRates no_peer[];
for(int i=0;i<n&&ok;i++){
MqlRates bar=bars[i];
ok=FileWrite(out,IntegerToString((long)bar.time),DoubleToString(bar.open,16),DoubleToString(bar.high,16),DoubleToString(bar.low,16),DoubleToString(bar.close,16),bar.spread,bar.tick_volume)>0;
if(!ok||!engine.Process(bars,i+1,params)){ok=false;break;}
if(i<1)continue;
QSMC_V170Snapshot context;ZeroMemory(context);
QSMC_ContextOutcome outcome=QSMC_V170::EvaluateOutcome(bars,no_peer,i+1,0,14,engine.StructureBias(),engine.ZoneBias(),engine.LiquidityBias(),context);
if(outcome==QSMC_CONTEXT_REJECTED){ok=false;break;}
SAnalysisSnapshot snapshot;QSMC_ResetAnalysisSnapshot(snapshot);
if(!QSMC_Analysis::Build(engine,mtf,context,bars,i+1,14,params,_Symbol,_Digits,_Point,snapshot,QSMC_CONTEXT_UNAVAILABLE,outcome)){ok=false;break;}
// Only contemporaneously accepted snapshot facts; never harvest final survivors.
for(int j=0;j<ArraySize(snapshot.zones)&&ok;j++){
QSMC_Zone zone=snapshot.zones[j];if(zone.id<=last_exported_id)continue;
MqlDateTime clock;if(!TimeToStruct(snapshot.available_at,clock)){ok=false;break;}
string session="server_hour_"+IntegerToString(clock.hour);
string regime=snapshot.context_ready?IntegerToString((int)snapshot.regime):"unavailable";
ok=FileWrite(observations,IntegerToString((long)zone.id),snapshot.symbol,snapshot.period_seconds,IntegerToString((long)snapshot.available_at),(int)zone.direction,DoubleToString(zone.low,16),DoubleToString(zone.high,16),DoubleToString(zone.invalidation,16),session,regime)>0;
last_exported_id=zone.id;
}}
FileFlush(out);FileFlush(observations);FileClose(out);FileClose(observations);
if(!ok){Print("FAIL export aborted; partial CSV files have NO COMPLETE receipt");return;}
int done=FileOpen(receipt,FILE_WRITE|FILE_TXT|FILE_ANSI,0,CP_UTF8);
if(done==INVALID_HANDLE){Print("FAIL receipt open; do not use partial export");return;}
uint written=FileWrite(done,"COMPLETE",QSMC_VERSION,_Symbol,PeriodSeconds(_Period),ResearchBars,_Point,"default local Engine; MTF unavailable; no peer; not profitability");
FileFlush(done);FileClose(done);
if(written==0){FileDelete(receipt);Print("FAIL receipt write");return;}
Print("Export complete; record broker/timezone/source commit and hash CSVs before research. No probability claim.");
}
