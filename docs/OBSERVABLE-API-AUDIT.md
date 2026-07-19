# Observable API and candidate-property audit

Date: 2026-07-19

## Purpose

This audit checks whether a semantically correct candidate can construct every
required observable value using only `task.yaml` and `prompt.md`. Hidden
wrappers may test the published representation; they may not privately choose
record fields, tuple order, quoted strings, sentinels, or derived domains.

The audit also checks whether required candidate-authored `Safety` and
`Liveness` operators are actually evaluated. Merely requiring the operator to
parse is not a property-quality test.

Forty-eight committed executable tasks were compared against their private
`Check.tla` modules and configurations. Current uncommitted work on
`scored-005` was excluded. Chang–Roberts was added after its exact-contract
lint and digest-consistent evidence freeze.

## Results

| Classification | Tasks | Meaning |
|---|---:|---|
| PASS | 10 | Manifest and prompt expose the exact representation used privately. |
| PROMPT-ONLY | 27 | The prompt disambiguates an informal manifest type. Fair to attempt, but contrary to the exact-manifest policy. |
| BLOCKER | 11 | A hidden wrapper chooses a representation not fixed publicly. Do not use for baseline scoring before repair. |

No hidden action-name or action-arity mismatch was found.

### Pass

- `bosco`
- `byzantine-broadcast`
- `chang-roberts-election`
- `certified-branch-locking`
- `failover-checkpoint-coordination`
- `ordered-delta-progress-tracking`
- `overlap-versioned-log-reconfiguration`
- `scored-001`
- `threshold-relay-dissemination`
- `transaction-commit` (repaired and re-frozen after the initial audit)

### Blockers

| Task | Hidden public-contract defect |
|---|---|
| `byzantine-paxos` | `task.yaml` leaves `Message` and relay records undefined; `Check.tla` privately fixes message fields and the tags `"1a"`, `"1b"`, `"1c"`, `"2av"`, and `"2b"`. |
| `disk-paxos` | The manifest uses an undefined `phase`; hidden checks require the quoted strings `"recovery"`, `"phase1"`, `"phase2"`, `"done"`, and `"crashed"`. |
| `token-ring-mutex` | Public material gives symbolic control states without declaring their representation; hidden checks require quoted strings. |
| `worker-cycle` | Public material lists symbolic phases; hidden checks require exact quoted strings. |
| `hazard-snapshot-reclamation` | Public material does not enumerate the exact quoted control states required privately. |
| `quorum-reconfiguration` | Public phase atoms are symbolic; hidden checks require quoted strings. |
| `scored-003` | `Phase` and `Op` are undefined, and the prompt does not enumerate private strings such as `"insertSearch"` and `"rangeValidatePrior"`. |
| `scored-004` | Lifecycle and phase atoms are not fixed as strings in either public artifact; hidden checks require exact quoted values. |
| `term-log-recovery` | Role labels are semantic prose, while hidden checks require quoted strings. |
| `tso-buffered-peterson` | Phase labels are not declared to be strings; hidden checks require quoted values. |
| `two-phase-commit-with-backup-manager` | Resource-manager and manager states are semantic labels publicly but exact quoted strings privately. |

### Prompt-only manifest contracts

The following tasks publish enough information in prose to avoid a hidden
choice, but their `tla_type` fields still contain undefined aliases, informal
record descriptions, or unquoted enums:

- development: `asynchronous-byzantine-agreement`, `fast-paxos`,
  `flexible-paxos`, `multipaxos-replicated-log`, `paxos-single-decree`,
  `raft`, and `readers-writers-fifo`;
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
| `fast-paxos` | `Safety`, `Liveness` |
| `multipaxos-replicated-log` | `Safety`, `Liveness` |
| `paxos-single-decree` | `Safety`, `Liveness` |
| `readers-writers-fifo` | `Safety`, `Liveness` |
| `token-ring-mutex` | `Safety`, `Liveness` |
| `worker-cycle` | `Safety`, `Liveness` |
| `hazard-snapshot-reclamation` | `Safety` |
| `quorum-reconfiguration` | `Safety`, `Liveness` |
| `ring-credit-termination` | `Safety`, `Liveness` |

These tasks evaluate authoritative hidden properties, which is correct for
protocol scoring, but do not test the separate public requirement that the
candidate write meaningful diagnostic properties. Each task must either add a
candidate-property configuration and counterfactual submission or remove the
operator from `required_operators`.

## Remediation plan

1. Repair and re-freeze the remaining 11 blockers before further baseline
   evaluation. Transaction Commit is complete; next repair Byzantine Paxos,
   then the ten enum/control-state defects.
2. Add candidate-property diagnostics and at least one bad-property
   counterfactual for the nine affected tasks.
3. Promote the 27 prompt-only contracts into exact manifest `tla_type`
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
