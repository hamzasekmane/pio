#property script_show_inputs
#include <QSMC/QSMC_Math.mqh>
// Native counterpart; no native compilation/execution claimed.
void OnStart(){
double empty[],one[1],a[3],extreme[2];one[0]=7;a[0]=30;a[1]=10;a[2]=20;
if(QSMC_Math::Percentile(empty,1,.5)!=0||QSMC_Math::Percentile(a,4,.5)!=0||QSMC_Math::Percentile(a,-1,.5)!=0)Print("FAIL count bounds");
if(QSMC_Math::Percentile(one,1,.5)!=7||QSMC_Math::Percentile(a,3,.5)!=20)Print("FAIL valid boundary/retry");
if(QSMC_Math::Percentile(a,3,1.1)!=0||QSMC_Math::Percentile(a,3,-.1)!=0)Print("FAIL percentile parameter");
if(a[0]!=30||a[1]!=10||a[2]!=20)Print("FAIL mutated source");
extreme[0]=-DBL_MAX;extreme[1]=DBL_MAX;
if(QSMC_Math::Percentile(extreme,2,.5)!=0||QSMC_Math::Percentile(extreme,2,1)!=DBL_MAX||QSMC_Math::Percentile(extreme,2,0)!=-DBL_MAX)Print("FAIL extreme interpolation");
double invalid=MathSqrt(-1.0);
if(MathIsValidNumber(invalid))Print("FAIL nonfinite fixture");
else {one[0]=invalid;if(QSMC_Math::Percentile(one,1,.5)!=0||QSMC_Math::Percentile(a,3,invalid)!=0)Print("FAIL nonfinite input");one[0]=7;if(QSMC_Math::Percentile(one,1,.5)!=7)Print("FAIL repaired retry");}
Print("Percentile safety checks finished; inspect every FAIL above.");
}
