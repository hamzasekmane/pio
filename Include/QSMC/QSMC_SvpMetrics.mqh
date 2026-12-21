#ifndef QSMC_SVPMETRICS_MQH
#define QSMC_SVPMETRICS_MQH
struct QSMC_Health {int processed;int duplicate_count;int reset_count;double last_duration_ms;bool data_valid;};
// Diagnostic counts saturate at INT_MAX; they must never wrap negative.
// Invalid timing samples preserve the last complete finite observation.
class CQSMCMetrics {private:QSMC_Health h;public:CQSMCMetrics(){h.processed=0;h.duplicate_count=0;h.reset_count=0;h.last_duration_ms=0;h.data_valid=true;}void OnProcessed(){if(h.processed<2147483647)h.processed++;}void OnDuplicate(){if(h.duplicate_count<2147483647)h.duplicate_count++;}void OnReset(){if(h.reset_count<2147483647)h.reset_count++;}void SetDuration(double ms){if(MathIsValidNumber(ms)&&ms>=0)h.last_duration_ms=ms;}void SetValid(bool v){h.data_valid=v;}QSMC_Health Get(){return h;}};
namespace QSMC_FeatureMetrics {
// Normalized absolute feature weights; zero total yields all zeros.
bool Normalize(const double &raw[],int n,double &out[]){if(n<1||ArraySize(raw)<n)return false;double sum=0;for(int i=0;i<n;i++){if(!MathIsValidNumber(raw[i])||!MathIsValidNumber(sum+MathAbs(raw[i])))return false;sum+=MathAbs(raw[i]);}if(ArrayResize(out,n)!=n)return false;for(int i=0;i<n;i++)out[i]=sum>0?MathAbs(raw[i])/sum:0;return true;}
}
#endif
