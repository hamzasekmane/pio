#ifndef QSMC_SVPSTRONG_MQH
#define QSMC_SVPSTRONG_MQH
#include "QSMC_Types.mqh"
namespace QSMC_Strong {
// Strength score is a bounded, transparent heuristic from displacement/range and optional retest count.
double Score(double displacement_atr,int retests,bool fresh){if(!MathIsValidNumber(displacement_atr)||displacement_atr<0||retests<0)return 0;double d=MathMax(0,MathMin(3,displacement_atr))/3.0;double r=1.0/(1.0+MathMax(0,retests));return MathMax(0,MathMin(1,(0.75*d+0.25*r)*(fresh?1.0:0.8)));}
bool IsStrong(double score,double threshold){return MathIsValidNumber(score)&&MathIsValidNumber(threshold)&&score>=0&&score<=1&&threshold>=0&&threshold<=1&&score>=threshold;}
}
#endif
