# Surviving Artifact Provenance Audit

Date: 2026-07-20

## Decision rule

This audit asks a narrow question: does the package's executable oracle
preserve a cited upstream TLA+/PlusCal `Init`/`Next` relation, modulo a finite
constant scope, alpha-renaming, module inlining, record-field splitting, and
deterministic auxiliary history? A paper-derived rewrite, finite abstraction,
new protocol action, changed action atomicity, or independently implemented
state machine is **noncompliant**, even if it is semantically well motivated.

`verified` below means that the local pinned source and oracle admit a direct
operator/state mapping under that rule. It does not replace the future
hash-and-transform attestation required for release. `provisional` is reserved
for a plausible derivation whose transition mapping is not established.

## Result

- Audited: **24** packages (12 development, 12 private).
- Verified transition-preserving derivations: **6**.
- Provisional: **0**.
- Noncompliant authored/transcribed abstractions: **18**.
- Recommendation: retain the six verified packages, add reproducible
  source-hash/transform manifests, and remove or replace the other eighteen.

```yaml
audit_version: 1
date: "2026-07-20"
criterion: exact_upstream_transition_relation_modulo_mechanical_isomorphism
counts:
  audited: 24
  verified: 6
  provisional: 0
  noncompliant: 18
tasks:
  - id: chang-roberts-election
    split: dev
    status: verified
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/chang_roberts/ChangRoberts.tla
    evidence: "RATIONALE documents label renaming and scalar-to-Id configuration encoding only; Init, startup, message handling, and fairness preserve the generated PlusCal relation."
    recommendation: retain_and_attest_transform

  - id: readers-writers-fifo
    split: dev
    status: verified
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ReadersWriters/ReadersWriters.tla
    evidence: "Local source/oracle comparison gives TryRead->RequestRead, TryWrite->RequestWrite, ReadOrWrite->Admit, and StopActivity->Finish; guards, updates, Next, and fairness are preserved."
    recommendation: retain_and_attest_transform

  - id: transaction-commit
    split: dev
    status: verified
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit/TwoPhase.tla
    evidence: "Oracle reproduces TPInit and all seven TwoPhase actions; added domain guards are redundant and privateOracleTag is a constant auxiliary variable."
    recommendation: retain_fix_license_metadata_and_attest_transform

  - id: priority-message-resource-pool
    split: private
    status: verified
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/AllocatorImplementation.tla
    evidence: "RATIONALE supplies the complete action mapping and local comparison confirms Request/RReq/Schedule/Allocate/RAlloc/Return/RRet guards and updates under alpha-renamed state; SchedulingAllocator is mechanically inlined."
    recommendation: retain_and_attest_transform

  - id: ring-credit-termination
    split: private
    status: verified
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/EWD998.tla
    evidence: "Local comparison gives InitiateProbe->StartRound, PassToken->PassToken, SendMsg->Send, RecvMsg->Receive, and Deactivate->Deactivate; the token record is only split into three fields and the receiver choice is exposed as a parameter."
    recommendation: retain_and_attest_transform

  - id: sequence-ring-multicast
    split: private
    status: verified
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/Disruptor_MPMC.tla
    evidence: "BeginWrite/EndWrite/BeginRead/EndRead and reader fairness are preserved after inlining RingBuffer, alpha-renaming, and adding deterministic publishedSeq history; MaxSeq turns the upstream StateConstraint into an equivalent guard at the finite boundary."
    recommendation: retain_and_attest_transform

  - id: asynchronous-byzantine-agreement
    split: dev
    status: noncompliant
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/aba-asyn-byz/aba_asyn_byz.tla
    evidence: "RATIONALE explicitly says the identity-level oracle is newly authored and changes aggregate artifact fairness into per-action-instance fairness."
    recommendation: remove_replace_with_direct_artifact_task

  - id: bosco
    split: dev
    status: noncompliant
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bosco/bosco.tla
    evidence: "RATIONALE explicitly says the oracle is newly authored and adds a parity fallback case omitted by the executable artifact."
    recommendation: remove_replace_with_direct_artifact_task

  - id: byzantine-broadcast
    split: dev
    status: noncompliant
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz/bcastByz.tla
    evidence: "Oracle replaces the artifact's nondeterministic initial pc abstraction with Broadcast and splits the artifact's atomic Receive+Upon step into separate ReceiveEcho/SendEcho/Deliver transitions."
    recommendation: remove_replace_with_direct_artifact_task

  - id: byzantine-paxos
    split: dev
    status: noncompliant
    upstream: https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos
    evidence: "RATIONALE and license metadata explicitly identify the finite oracle as newly authored."
    recommendation: remove_replace_with_direct_artifact_task

  - id: fast-paxos
    split: dev
    status: noncompliant
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SimplifiedFastPaxos/FastPaxos.tla
    evidence: "RATIONALE says newly written; SOURCE_AUDIT says it replaces the artifact's simplified collision rule with the paper's general recovery rule and introduces a new finite message-set model."
    recommendation: remove_replace_with_direct_artifact_task

  - id: flexible-paxos
    split: dev
    status: noncompliant
    upstream: https://github.com/fpaxos/fpaxos-tlaplus/blob/89cab546f62172c8f346673983b09f7315561024/FPaxos.tla
    evidence: "SOURCE_AUDIT says the oracle is newly written and adds explicit submission, learner, finite-ballot, fairness, and benchmark record transitions."
    recommendation: remove_replace_with_direct_artifact_task

  - id: multipaxos-replicated-log
    split: dev
    status: noncompliant
    upstream: https://github.com/nano-o/MultiPaxos/blob/308ddb36fb5374bd95a0b5bfbeb934926234564d/DistributedMultiPaxos.tla
    evidence: "SOURCE_AUDIT says the benchmark adds immutable ballot ownership, phase 2b, learning, and ordered application absent from the executable artifact."
    recommendation: remove_replace_with_direct_artifact_task

  - id: paxos-single-decree
    split: dev
    status: noncompliant
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Paxos/Paxos.tla
    evidence: "SOURCE_AUDIT calls this a bounded adaptation and records a new explicit learner action and benchmark-facing message/state schemas."
    recommendation: remove_replace_with_direct_artifact_task

  - id: raft
    split: dev
    status: noncompliant
    upstream: https://github.com/ongardie/raft.tla/blob/6ecbdbcf1bcde2910367cdfd67f31b0bae447ddd/raft.tla
    evidence: "RATIONALE says independently authored; SOURCE_AUDIT records added explicit crash, recovery, and apply transitions."
    recommendation: remove_replace_with_direct_artifact_task

  - id: certified-branch-locking
    split: private
    status: noncompliant
    upstream: https://github.com/leandernikolaus/hotstuff-ivy/blob/21ef22e655338d70936807ea8689971e78888402/hotstuff.tla
    evidence: "SOURCE_AUDIT says the oracle is a separately executable finite abstraction, not a byte-for-byte/direct translation; FACT_SHEET says independently implemented."
    recommendation: remove_replace_with_direct_artifact_task

  - id: dependency-sensitive-leaderless-commit
    split: private
    status: noncompliant
    upstream: https://github.com/efficient/epaxos/blob/791b115669fca472d3136f6a2eda46c00b3f8251/tla%2B/EgalitarianPaxos.tla
    evidence: "FACT_SHEET records a new bounded recovery slice and omission of execution, try-pre-accept, and the upstream full recovery case analysis."
    recommendation: remove_replace_with_direct_artifact_task

  - id: failover-checkpoint-coordination
    split: private
    status: noncompliant
    upstream: https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/CheckpointCoordination
    evidence: "RATIONALE explicitly calls the oracle a new bounded presentation and separately licenses it as newly authored benchmark material."
    recommendation: remove_replace_with_direct_artifact_task

  - id: ordered-delta-progress-tracking
    split: private
    status: noncompliant
    upstream: https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/naiad
    evidence: "SOURCE_AUDIT calls the oracle an independently named two-stage finite transcription; the source entry is a report/index rather than a copied executable transition module."
    recommendation: remove_replace_with_direct_artifact_task

  - id: scored-001
    split: private
    status: noncompliant
    upstream: https://github.com/rusnikola/wfe/blob/936c332e7eb7feb5cc751d5966a1f67e8089d331/benchmark/src/trackers/WFETracker.hpp
    evidence: "There is no upstream TLA+/PlusCal oracle; RATIONALE identifies a newly constructed finite abstraction of C++ code."
    recommendation: remove_replace_with_direct_artifact_task

  - id: snapshot-conflict-key-value-transactions
    split: private
    status: noncompliant
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore/KVsnap.tla
    evidence: "RATIONALE and SOURCE_AUDIT call the oracle a bounded, independently named operational transcription rather than a mechanical transform."
    recommendation: remove_replace_with_direct_artifact_task

  - id: threshold-relay-dissemination
    split: private
    status: noncompliant
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz/bcastByz.tla
    evidence: "Uses the same rewritten oracle as byzantine-broadcast: explicit Broadcast plus split receive/send/deliver actions replace the artifact's initial abstraction and atomic Step."
    recommendation: remove_replace_with_direct_artifact_task

  - id: two-phase-commit-with-backup-manager
    split: private
    status: noncompliant
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit/2PCwithBTM.tla
    evidence: "Oracle removes the upstream PlusCal pc state and coarsens its TS/TC/F1, TA/F2, and BTS/BTC/BTA sequences into different atomic transitions."
    recommendation: remove_replace_with_direct_artifact_task

  - id: two-turnstile-barrier
    split: private
    status: noncompliant
    upstream: https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/barriers/Barriers.tla
    evidence: "Oracle replaces the 13-label generated PlusCal relation with ten new phases, coalesces branch/control steps, and adds new round counters and fairness."
    recommendation: remove_replace_with_direct_artifact_task
```

## Release implication

The current `oracle_kind: artifact` field is not reliable by itself: all 18
noncompliant packages carry that value. Future admission should require a
pinned upstream module hash plus a declared mechanical transform whose
projected `Init`/`Next` equivalence is checked automatically. Until that
attestation exists, even the six retained packages should be described as
locally verified rather than release-certified.
