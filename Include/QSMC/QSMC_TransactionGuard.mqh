#ifndef QSMC_TRANSACTIONGUARD_MQH
#define QSMC_TRANSACTIONGUARD_MQH
// Compile-time adversarial-test seam; no input, state or runtime fault switch
// in normal builds. Test translation units may define the predicate first.
// Checkpoints are exclusively BEFORE committed state/terminal side effects.
#ifndef QSMC_TX_ALLOW
#define QSMC_TX_ALLOW(stage) true
#endif
#endif
