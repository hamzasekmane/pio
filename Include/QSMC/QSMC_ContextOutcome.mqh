#ifndef QSMC_CONTEXTOUTCOME_MQH
#define QSMC_CONTEXTOUTCOME_MQH
// Status is returned separately from the last committed payload. UNAVAILABLE
// is an expected absence/readiness condition, never a numeric neutral vote.
// REJECTED includes malformed data, invalid parameters and resource/arithmetic
// failure. Live publication must inspect this enum, not a legacy bool/count.
enum QSMC_ContextOutcome {QSMC_CONTEXT_REJECTED=-1,QSMC_CONTEXT_UNAVAILABLE=0,QSMC_CONTEXT_READY=1};
// Only these two outcomes can enter a NEW analytical publication.
// REJECTED and invalid enum casts always veto; no payload flag overrides them.
bool QSMC_PublicationEligible(const QSMC_ContextOutcome outcome){return outcome==QSMC_CONTEXT_READY||outcome==QSMC_CONTEXT_UNAVAILABLE;}
#endif
