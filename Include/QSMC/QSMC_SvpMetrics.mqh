#ifndef QSMC_SVPMETRICS_MQH
#define QSMC_SVPMETRICS_MQH
struct QSMC_Health {int processed;int duplicate_count;int reset_count;double last_duration_ms;bool data_valid;};
class CQSMCMetrics {private:QSMC_Health h;public:CQSMCMetrics(){h.processed=0;h.duplicate_count=0;h.reset_count=0;h.last_duration_ms=0;h.data_valid=true;}void OnProcessed(){h.processed++;}void OnDuplicate(){h.duplicate_count++;}void OnReset(){h.reset_count++;}void SetDuration(double ms){h.last_duration_ms=ms;}void SetValid(bool v){h.data_valid=v;}QSMC_Health Get(){return h;}};
namespace QSMC_FeatureMetrics {
// Normalized absolute feature weights; zero total yields all zeros.
bool Normalize(const double &raw[],int n,double &out[]){if(n<1||ArraySize(raw)<n)return false;ArrayResize(out,n);double sum=0;for(int i=0;i<n;i++)sum+=MathAbs(raw[i]);for(int i=0;i<n;i++)out[i]=sum>0?MathAbs(raw[i])/sum:0;return true;}
}
#endif
