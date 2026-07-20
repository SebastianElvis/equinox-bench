# Observable API and candidate-property audit

Date: 2026-07-20

## Purpose

This audit checks whether a semantically correct candidate can construct every
required observable value using only `task.yaml` and `prompt.md`. Hidden
wrappers may test the published representation; they may not privately choose
record fields, tuple order, quoted strings, sentinels, or derived domains.

The audit also checks whether required candidate-authored `Safety` and
`Liveness` operators are actually evaluated. Merely requiring the operator to
parse is not a property-quality test.

Fifty-four committed tasks were compared against their private `Check.tla`
modules and configurations. The newest additions are the epoch-recovering
lossy token-ring variant, the forgeable-identity threshold-dissemination
variant, Publish-on-Ping reclamation, the release/acquire sequence ring, and
the bounded balanced relaxed FIFO queue.

## Results

| Classification | Tasks | Meaning |
|---|---:|---|
| PASS | 49 | Manifest and prompt expose the exact representation used privately, with current executable evidence. |
| STATIC-READY | 5 | Exact manifest contract passes static lint; digest-bound traces, mutants, goldens, and property controls still require executable refreeze. |
| PROMPT-ONLY | 0 | No remaining task relies on prose to repair an informal manifest type. |
| BLOCKER | 0 | No remaining hidden representation choice in the audited set. |

No hidden action-name or action-arity mismatch was found.

### Pass

- `abd-read-repair-register` (repaired and re-frozen with genuine PlusCal
  parity)
- `balanced-relaxed-fifo` (paper/artifact-derived deterministic-scan variant,
  frozen with genuine PlusCal parity and delivery-redaction evidence)
- `abortable-queue-lock` (repaired and re-frozen with genuine PlusCal parity
  and isolated candidate-property controls)
- `asynchronous-byzantine-agreement` (repaired and re-frozen)
- `bosco`
- `byzantine-broadcast`
- `byzantine-paxos` (repaired and re-frozen after the initial audit)
- `chang-roberts-election`
- `certified-branch-locking`
- `chase-lev-work-stealing-deque` (repaired and re-frozen with genuine PlusCal
  parity)
- `disk-paxos` (repaired and re-frozen after the initial audit)
- `drift-fenced-quorum-lease` (repaired and re-frozen with fixed-quorum
  liveness and genuine PlusCal parity)
- `epoch-recovering-lossy-token-ring`
- `failover-checkpoint-coordination`
- `fast-paxos` (repaired and re-frozen)
- `hazard-snapshot-reclamation` (repaired and re-frozen)
- `flexible-paxos` (repaired and re-frozen)
- `forgeable-echo-dissemination`
- `incarnation-fenced-termination` (repaired and re-frozen with genuine PlusCal
  parity)
- `multipaxos-replicated-log` (repaired and re-frozen)
- `neutralized-epoch-reclamation` (repaired and re-frozen with genuine PlusCal
  parity)
- `ordered-delta-progress-tracking`
- `paxos-single-decree` (repaired and re-frozen)
- `phased-bidirectional-election` (repaired and re-frozen with genuine PlusCal
  parity and isolated candidate-property controls)
- `priority-message-resource-pool` (repaired and re-frozen with genuine
  PlusCal parity)
- `publish-on-ping-reclamation`
- `overlap-versioned-log-reconfiguration`
- `quorum-reconfiguration` (repaired and re-frozen)
- `raft` (repaired and re-frozen)
- `readers-writers-fifo` (completed and re-frozen)
- `release-acquire-sequence-ring`
- `recoverable-atomic-commit` (repaired and re-frozen with genuine PlusCal
  parity)
- `scored-001`
- `scored-003` (repaired and re-frozen)
- `scored-004` (repaired and re-frozen)
- `scored-005`
- `sequence-ring-multicast` (repaired and re-frozen with genuine PlusCal
  parity)
- `snapshot-conflict-key-value-transactions` (repaired and re-frozen after a
  stale PlusCal commit-decision race was found)
- `term-log-recovery` (repaired and re-frozen)
- `threshold-relay-dissemination`
- `ring-credit-termination` (exact contract, candidate properties, and genuine
  PlusCal parity repaired)
- `token-ring-mutex` (repaired as the documented complete-graph abstraction)
- `transaction-commit` (repaired and re-frozen after the initial audit)
- `tso-buffered-peterson` (repaired and re-frozen)
- `tso-fenced-owner-thief-deque` (repaired and re-frozen with genuine PlusCal
  weak-memory parity)
- `two-turnstile-barrier` (repaired and re-frozen with genuine PlusCal parity
  and isolated candidate-property controls)
- `two-phase-commit-with-backup-manager` (repaired and re-frozen)
- `unordered-cut-snapshot` (repaired and re-frozen with genuine PlusCal parity
  and isolated candidate-property controls)
- `worker-cycle` (repaired and re-frozen as an expert-designed anchor)

### Blockers

No blockers remain in the audited 54-task set.

### Static-ready contracts awaiting executable refreeze

The following tasks now publish exact, lint-clean aliases and `tla_type`
expressions. Their previous machine evidence predates the contract change, so
they remain non-release-ready until the serial refreeze described in
[`STATIC-CONTRACT-MIGRATION.md`](STATIC-CONTRACT-MIGRATION.md):

- private: `byzantine-transaction-fallback`,
  `dependency-sensitive-leaderless-commit`, `hazard-protected-ms-queue`,
  `helped-faa-wait-free-queue`,
  and `lossy-hinted-handoff-register`.

## Required candidate properties

Every task that requires candidate-authored `Safety` or `Liveness` now
executes those operators independently of the authoritative hidden
properties. Byzantine Paxos, Disk Paxos, and ring-credit termination have
controlled false-property submissions that fail only their corresponding
gate. Ring-credit additionally tests the candidate liveness formula under an
unfair stuttering schedule and checks the required system fairness directly.

## Remediation plan

1. Keep the now-zero observable-contract blocker count at zero as new tasks
   enter the audited set. Transaction Commit, Byzantine Paxos, Disk Paxos,
   transferable-token exclusion, worker-cycle, hazard reclamation, quorum
   reconfiguration, term/log recovery, scored tasks 3 and 4, TSO Peterson, and
   backup-manager two-phase commit, Multi-Paxos, Raft, FIFO readers-writers,
   and failover checkpoint coordination have all been repaired and re-frozen.
2. Preserve the completed candidate-property diagnostics and counterfactuals
   as task contracts evolve.
3. Executably refreeze the five remaining static-ready contracts in the
   predeclared serial order. Do not relabel pre-migration evidence.
4. Apply the implemented `lint-contract` command to every repaired task. It
   rejects undefined type aliases, ambiguous enum atoms, informal prose types,
   and cyclic aliases unless an explicit public type-definition section
   defines them.
5. For every changed task, regenerate trace and mutant audit evidence and
   rerun direct TLA+ and PlusCal goldens at the final task digest. A prose-only
   correction still changes the package digest and invalidates older evidence.

Until remediation is complete, the classification in this document is
authoritative for baseline readiness; an old all-gate score does not override
a public-contract blocker.
