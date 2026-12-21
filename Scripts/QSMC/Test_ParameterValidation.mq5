// Native library-boundary counterpart. Compile/run in MT5; status UNVERIFIED.
// Indicator input rejection itself also requires an actual initialization run.
#include <QSMC/QSMC_SvpEngine.mqh>
void OnStart(){
QSMC_EngineParams p;QSMC_DefaultEngineParams(p);
Print(QSMC_ValidateEngineParams(p)?"PASS default engine parameters":"FAIL default engine parameters");
p.swing_left=-3;Print(!QSMC_ValidateEngineParams(p)?"PASS negative swing rejected":"FAIL negative swing rejected");
QSMC_DefaultEngineParams(p);p.temporal_half_life_seconds=-1;
Print(QSMC_ValidateEngineParams(p)?"PASS legacy decay disable preserved":"FAIL legacy decay disable preserved");
p.signal_expiry_bars=0;Print(!QSMC_ValidateEngineParams(p)?"PASS invalid expiry rejected":"FAIL invalid expiry rejected");
MqlRates bars[];ArrayResize(bars,2);QSMC_Swing sw;
Print(!QSMC_Core::ConfirmSwing(bars,-3,-3,3,sw)?"PASS invalid pivot guarded":"FAIL invalid pivot guarded");
}
