# Hand-authored oracle retirement audit

Date: 2026-07-20

## Policy

Tasks classified as `new_oracle` or `semantic_variant` contain benchmark-
authored transition semantics. They are retired under the artifact-first
dataset policy. Related papers and source notes may remain as research
material, but their task packages, golden submissions, and mutation corpora
must not enter the dataset.

Artifact-labelled tasks were also subjected to a file-level audit. That audit
found that 18 of the 24 survivors were independently transcribed or extended
despite carrying `oracle_kind: artifact`; those packages are retired too.

## Retired development tasks

| Task | Former classification |
|---|---|
| `disk-paxos` | new oracle |
| `token-ring-mutex` | new oracle |
| `worker-cycle` | new oracle |

## Retired private tasks

### New oracles

- `abd-read-repair-register`
- `abortable-queue-lock`
- `balanced-relaxed-fifo`
- `byzantine-transaction-fallback`
- `chase-lev-work-stealing-deque`
- `drift-fenced-quorum-lease`
- `hazard-protected-ms-queue`
- `hazard-snapshot-reclamation`
- `helped-faa-wait-free-queue`
- `lossy-hinted-handoff-register`
- `neutralized-epoch-reclamation`
- `overlap-versioned-log-reconfiguration`
- `phased-bidirectional-election`
- `publish-on-ping-reclamation`
- `quorum-reconfiguration`
- `scored-003`
- `scored-004`
- `scored-005`
- `term-log-recovery`
- `tso-buffered-peterson`
- `vertical-atomic-broadcast`
- `waste-efficient-worker-coordination`

### Benchmark-authored semantic variants

- `epoch-recovering-lossy-token-ring`
- `forgeable-echo-dissemination`
- `incarnation-fenced-termination`
- `recoverable-atomic-commit`
- `release-acquire-sequence-ring`
- `tso-fenced-owner-thief-deque`
- `unordered-cut-snapshot`

## Counts

- retired development families: 3;
- retired private families: 29;
- initially identified hand-authored families: 32.

The two uncommitted private packages,
`vertical-atomic-broadcast` and `waste-efficient-worker-coordination`, are
included in the retirement count even though they never reached `main`.

## Mislabelled artifact packages retired after file-level audit

### Development

- `asynchronous-byzantine-agreement`
- `bosco`
- `byzantine-broadcast`
- `byzantine-paxos`
- `fast-paxos`
- `flexible-paxos`
- `multipaxos-replicated-log`
- `paxos-single-decree`
- `raft`

### Private

- `certified-branch-locking`
- `dependency-sensitive-leaderless-commit`
- `failover-checkpoint-coordination`
- `ordered-delta-progress-tracking`
- `scored-001`
- `snapshot-conflict-key-value-transactions`
- `threshold-relay-dissemination`
- `two-phase-commit-with-backup-manager`
- `two-turnstile-barrier`

These 18 packages are classified and justified individually in
[`SURVIVING-ARTIFACT-AUDIT.md`](SURVIVING-ARTIFACT-AUDIT.md).

## Final retirement result

- total retired families: 50;
- verified mechanical upstream derivations retained: 6;
- retained development tasks: `chang-roberts-election`,
  `readers-writers-fifo`, and `transaction-commit`;
- retained private tasks: `priority-message-resource-pool`,
  `ring-credit-termination`, and `sequence-ring-multicast`.
