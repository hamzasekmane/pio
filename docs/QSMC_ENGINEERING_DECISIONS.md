# Engineering decisions — reconstructed source continuation

## ED-1 · Existing lifecycle, not a parallel trigger engine

The comprehensive mission authorizes lifecycle implementation after the prior
publication audit. The surviving source is checkpointed as a new real commit;
the missing historical commits are not prerequisites to ordinary new work and
are not invented. Publication invariants and frozen scoring remain mandatory.

Registry owns signal identity and update clocks. Existing states already encode
candidate (DETECTED), preliminary (WATCHING/APPROACHING), validated contact
(ZONE_TOUCHED), pending (WAITING_CONFIRMATION), local close confirmation,
completion/mitigation, invalidation and expiration. Reuse them rather than add
incompatible numeric states or a second lifecycle.

- APPROACHING retreats to WATCHING when no longer within approach distance.
- Touched/waiting sequences retreat when price closes through the reference and
  outside approach distance. A new touch is needed before confirmation.
- CONFIRMED retracts to WATCHING on a close at/through the trigger against its
  direction. `confirmation_time` is the **last historical** confirmation, not a
  flag of current confirmation. Reconfirmation needs another touch/wait/close,
  uses the same identity and refreshes that timestamp.
- Invalidation wins over expiry, then retraction, then completion. Terminal
  states cannot revive. Duplicate timestamps do not advance the state machine.
- This is **closed-bar local price confirmation**, not MTF validation, an entry
  instruction or proof of opportunity quality. No intrabar provisional feed is
  introduced. MTF availability remains a separate explicit snapshot fact.
- Confirmed triggers remain **NOT SCORED**. No new event alert path is added;
  existing optional alerts concern authoritative scenario changes only.

Red/green and the 176-test full run are retained under
`tools/audit/evidence/final_engineering/`. The source-driven ownership map remains
valid: no registry/store/Engine ownership field was added in this change.

## ED-2 · Context is descriptive, not an empirically calibrated probability

New presentation should describe measured closed-bar facts and select reference
areas by explicit deterministic relevance, not attach fabricated predictive
weights. Frozen Engine.Decide/Assemble remains authoritative. Additional facts
may explain that decision or show contradictions but cannot override it. Zones
and liquidity/value references are analytical references, not executable targets.

Historical broker data, broker time-zone metadata and a native MT5 environment
are not present. No profitability, probability, news/calendar or centralized
volume claims are justified. Tick volume must always be named as such.


## ED-3 · Additive facts, bounded presentation and research separation

SmcX remains the single feature extractor. Its new fields are descriptive,
finite-validated and copied through V170 into the sole shared snapshot; absence
requires zero features. Existing hand-written old-field signatures are not
claimed to cover new fields, while generated whole-schema transaction
fingerprints do. The full suite caught removal of an allocation from its known
fault matrix; the original guarded allocation was restored, not its assertions
weakened. Failed intermediate evidence is preserved.

AOI owns the per-side selector. It returns valid absence distinctly from invalid
input. Ranking is nearest distance, fewer visits, newer availability, stable ID;
there is no new predictive weight or decision path. Snapshot consumers derive
reference explanations from those copied facts. Existing OB/FVG detection,
second-visit mitigation and aggregate-MTF scoring are not silently redesigned.

The live summary uses the existing typed TryRender contract and is limited to
2,000 characters; full raw-view diagnostics remain available for logs. This is
character-count logic verified on the host, not visual acceptance in MT5.

The offline exporter reads accepted snapshots at each prefix, exports new zone
identities once and requires a completion receipt. It does not harvest final
survivors, execute orders or claim a full-MTF backtest. Reaction labels are a
separate Python research layer, never inputs back into live decisions. No
training or probability calibration is asserted without data.
