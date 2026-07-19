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

Forty-nine committed executable tasks were compared against their private
`Check.tla` modules and configurations. Scored task 5 was added after its
exact-contract lint and digest-consistent Red Belly evidence freeze.

## Results

| Classification | Tasks | Meaning |
|---|---:|---|
| PASS | 28 | Manifest and prompt expose the exact representation used privately. |
| PROMPT-ONLY | 21 | The prompt disambiguates an informal manifest type. Fair to attempt, but contrary to the exact-manifest policy. |
| BLOCKER | 0 | No remaining hidden representation choice in the audited set. |

No hidden action-name or action-arity mismatch was found.

### Pass

- `bosco`
- `byzantine-broadcast`
- `byzantine-paxos` (repaired and re-frozen after the initial audit)
- `chang-roberts-election`
- `certified-branch-locking`
- `disk-paxos` (repaired and re-frozen after the initial audit)
- `failover-checkpoint-coordination`
- `fast-paxos` (repaired and re-frozen)
- `hazard-snapshot-reclamation` (repaired and re-frozen)
- `flexible-paxos` (repaired and re-frozen)
- `multipaxos-replicated-log` (repaired and re-frozen)
- `ordered-delta-progress-tracking`
- `paxos-single-decree` (repaired and re-frozen)
- `overlap-versioned-log-reconfiguration`
- `quorum-reconfiguration` (repaired and re-frozen)
- `raft` (repaired and re-frozen)
- `readers-writers-fifo` (completed and re-frozen)
- `scored-001`
- `scored-003` (repaired and re-frozen)
- `scored-004` (repaired and re-frozen)
- `scored-005`
- `term-log-recovery` (repaired and re-frozen)
- `threshold-relay-dissemination`
- `token-ring-mutex` (repaired as the documented complete-graph abstraction)
- `transaction-commit` (repaired and re-frozen after the initial audit)
- `tso-buffered-peterson` (repaired and re-frozen)
- `two-phase-commit-with-backup-manager` (repaired and re-frozen)
- `worker-cycle` (repaired and re-frozen as an expert-designed anchor)

### Blockers

No blockers remain in the audited 49-task set.

### Prompt-only manifest contracts

The following tasks publish enough information in prose to avoid a hidden
choice, but their `tla_type` fields still contain undefined aliases, informal
record descriptions, or unquoted enums:

- development: `asynchronous-byzantine-agreement`;
- private: `abd-read-repair-register`, `abortable-queue-lock`,
  `byzantine-transaction-fallback`, `chase-lev-work-stealing-deque`,
  `dependency-sensitive-leaderless-commit`, `drift-fenced-quorum-lease`,
  `hazard-protected-ms-queue`, `helped-faa-wait-free-queue`,
  `incarnation-fenced-termination`, `lossy-hinted-handoff-register`,
  `neutralized-epoch-reclamation`, `phased-bidirectional-election`,
  `priority-message-resource-pool`, `recoverable-atomic-commit`,
  `ring-credit-termination`, `sequence-ring-multicast`,
  `snapshot-conflict-key-value-transactions`,
  `tso-fenced-owner-thief-deque`, `two-turnstile-barrier`, and
  `unordered-cut-snapshot`.

## Required candidate properties not evaluated

| Task | Required operator not evaluated |
|---|---|
| `byzantine-paxos` | `Safety` |
| `disk-paxos` | `Safety` |
| `ring-credit-termination` | `Safety`, `Liveness` |

These tasks evaluate authoritative hidden properties, which is correct for
protocol scoring, but do not test the separate public requirement that the
candidate write meaningful diagnostic properties. Each task must either add a
candidate-property configuration and counterfactual submission or remove the
operator from `required_operators`.

## Remediation plan

1. Keep the now-zero observable-contract blocker count at zero as new tasks
   enter the audited set. Transaction Commit, Byzantine Paxos, Disk Paxos,
   transferable-token exclusion, worker-cycle, hazard reclamation, quorum
   reconfiguration, term/log recovery, scored tasks 3 and 4, TSO Peterson, and
   backup-manager two-phase commit, Multi-Paxos, Raft, FIFO readers-writers,
   and failover checkpoint coordination have all been repaired and re-frozen.
2. Add candidate-property diagnostics and at least one bad-property
   counterfactual for the three affected tasks.
3. Promote the 21 prompt-only contracts into exact manifest `tla_type`
   expressions. Undefined records come before enum cleanup.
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
