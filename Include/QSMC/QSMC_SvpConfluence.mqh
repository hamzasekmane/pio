#ifndef QSMC_SVPCONFLUENCE_MQH
#define QSMC_SVPCONFLUENCE_MQH
#include "QSMC_Math.mqh"
struct QSMC_Confluence {double score;int aligned;int available;QSMC_Bias bias;};
namespace QSMC_ConfluenceMatrix {
// Weight-normalized diagnostic vote. Never mutate caller output on rejection.
// Neumaier compensation retains small residual votes around large opposing
// weights instead of falsely classifying them as an exact neutral tie.
bool Evaluate(const QSMC_Bias &biases[],const double &weights[],int n,QSMC_Confluence &o){
if(n<1||n>ArraySize(biases)||n>ArraySize(weights))return false;
for(int i=0;i<n;i++)if(!QSMC_ValidBias(biases[i])||!MathIsValidNumber(weights[i])||weights[i]<0)return false;
QSMC_Confluence next;ZeroMemory(next);double sum=0,correction=0,den=0;
for(int i=0;i<n;i++){
if(weights[i]==0||biases[i]==QSMC_BIAS_NEUTRAL)continue;
double x=(double)biases[i]*weights[i],t=sum+x,d=den+weights[i];
if(!MathIsValidNumber(t)||!MathIsValidNumber(d))return false;
double term=MathAbs(sum)>=MathAbs(x)?(sum-t)+x:(x-t)+sum;
double c=correction+term;
// If the compensation itself loses a component, cancellation is no longer
// trustworthy. Reject rather than silently converting a residual to neutral.
double lost=MathAbs(correction)>=MathAbs(term)?(correction-c)+term:(term-c)+correction;
if(!MathIsValidNumber(lost)||lost!=0)return false;
if(!MathIsValidNumber(c))return false;sum=t;correction=c;den=d;next.available++;
}
if(den<=0||!MathIsValidNumber(sum+correction))return false;
sum+=correction;next.score=sum/den;
if(!MathIsValidNumber(next.score)||MathAbs(next.score)>1||(sum!=0&&next.score==0))return false;
next.bias=sum>0?QSMC_BIAS_BULL:(sum<0?QSMC_BIAS_BEAR:QSMC_BIAS_NEUTRAL);
for(int i=0;i<n;i++)if(biases[i]==next.bias)next.aligned++;
o=next;return true;
}
}
#endif
