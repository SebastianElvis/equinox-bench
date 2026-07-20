# Static contract migration inventory

Date: 2026-07-20

## Scope and evidence status

This document inventories the 19 tasks that entered this migration as
`PROMPT-ONLY` in
[`OBSERVABLE-API-AUDIT.md`](OBSERVABLE-API-AUDIT.md). It records the committed
static-contract milestone, not an executable evidence freeze.

Unless explicitly marked `V:`, every digest, trace count, mutant count,
fairness count, candidate-property result, and PlusCal status below remains
provisional. The `P:` prefix means
“observed statically in the current worktree, not regenerated and verified at
this task digest.” `V:` records a later executable refreeze with SANY, TLC,
evaluator, and pinned-Docker evidence. A static `PASS` means only that
`validate-task --private` and `lint-contract` accept the current files.

The current static migration has:

- 19/19 tasks passing task-schema validation and exact-contract lint;
- 19/19 tasks declaring direct candidate `Safety` and `Liveness` diagnostics;
- 9/19 tasks with a task-specific `PRE-TLC-AUDIT.md`;
- 5/19 tasks with a non-null oracle digest in `checks.yaml`;
- 4/19 tasks with a local benchmark PlusCal submission package; and
- 4/19 tasks executably refrozen at exact final digests.

The remaining tasks move from `PROMPT-ONLY` to `STATIC-READY`, not
release-ready `PASS`, until each completes its serial executable refreeze.

## Status and provisional evidence

Candidate diagnostics use these abbreviations:

- `S`: candidate-authored `Safety` is checked directly;
- `L`: candidate-authored `Liveness` is checked directly;
- `HP`: candidate `Spec` is checked against hidden/source progress; and
- `WF`: candidate `Spec` is checked against required fairness.

All diagnostic entries describe the current check plan, not a verified result.

| Task | Static migration status | Proposed task digest | Aliases / variables | Provisional evidence | Candidate diagnostics |
|---|---|---|---|---|---|
| `abd-read-repair-register` | EXECUTABLE PASS; direct/PlusCal/Docker parity | V: `sha256:48974cc1fb1bd777087d396432a478b97b85b95f7b9804b4140cd900faaa11f2` | 6 aliases / 17 variables | V: 20+ / 20- traces; 12/12 killed; 4 fairness cases | V: S, L, HP, WF |
| `abortable-queue-lock` | EXECUTABLE PASS; direct/PlusCal/Docker parity | V: `sha256:b6ff4d6ec20cc9068bcaa6af651df70907ca5d3306d490350c190c0afcc92478` | 7 aliases / 17 variables | V: 20+ / 20-; 12/12 killed; 4 fairness cases | V: isolated S and L controls |
| `byzantine-transaction-fallback` | DIRECT EVIDENCE PASS; genuine PlusCal signature blocker remains | V: `sha256:adc0282a11dbbfd0b79af6ab7da34dd93aa0af262b16b1d3655ec42ad9591027` | 4 aliases / 19 variables | V: 27+ / 24-; 15/15 killed; 5 fairness cases | V: isolated S and L controls |
| `chase-lev-work-stealing-deque` | EXECUTABLE PASS; direct/PlusCal/Docker parity | V: `sha256:8e0aca3c4c09a6df1e6c3ea2ffa7e48196d66853e11f35a60f9bca770dae16c2` | 3 aliases / 17 variables | V: 20+ / 20-; 12/12 killed; 4 fairness cases | V: isolated S and L controls |
| `dependency-sensitive-leaderless-commit` | DIRECT EVIDENCE PASS; genuine PlusCal blocker remains | V: `sha256:2820645100593a4c8d11103650ace92d1fe14d3039db4329c351dd3eacda9438` | 3 aliases / 13 variables | V: 20+ / 22-; 13/13 killed; 6 fairness cases | V: S, L, HP, WF |
| `drift-fenced-quorum-lease` | EXECUTABLE PASS; repaired fixed-quorum liveness and direct/PlusCal/Docker parity | V: `sha256:058ca6be0d70c8336ae463015c08d59897e1e0c2b3ec2b31afb7d9d4a540bda0` | 1 alias / 14 variables | V: 20+ / 20-; 12/12 killed; 4 fairness cases | V: isolated S and L controls |
| `hazard-protected-ms-queue` | DIRECT EVIDENCE PASS; genuine PlusCal blocker remains | V: `sha256:faabd27b516f0b80c8f6a5b3c451bae8cb695882de4edfb9d6a76e3088dda4d6` | 4 aliases / 26 variables | V: 20+ / 20-; 12/12 killed; 5 fairness cases | V: S, L, HP, WF |
| `helped-faa-wait-free-queue` | DIRECT EVIDENCE PASS; genuine PlusCal signature blocker remains | V: `sha256:471d5aad3b1fe2ae60477db049b8304697f5449c1810dff6225484cbc76609ec` | 10 aliases / 17 variables | V: 23+ / 22-; 13/13 killed; 5 fairness cases | V: isolated S and L controls |
| `incarnation-fenced-termination` | EXECUTABLE PASS; direct/PlusCal/Docker parity | V: `sha256:6ff33fb0ebe725b043b5a8246096d86daed214285cb7ee9886d7157baa3bec72` | 2 aliases / 11 variables | V: 20+ / 20-; 12/12 killed; 4 fairness cases | V: isolated S and L controls |
| `lossy-hinted-handoff-register` | DIRECT EVIDENCE PASS; genuine PlusCal blocker remains | V: `sha256:f5c438734e038ebf1122c4155e7d22cdd72ae4bc2ee518a856f583541f6281b5` | 6 aliases / 11 variables | V: 21+ / 22-; 12/12 killed; 7 fairness cases | V: S, L, WF |
| `neutralized-epoch-reclamation` | EXECUTABLE PASS; direct/PlusCal/Docker parity | V: `sha256:2ef4d96840b2a6e59078ad47e5e3e290fbd0a9f5b33e858f74c04f904dee76f1` | 5 aliases / 13 variables | V: 20+ / 20-; 12/12 killed; 4 fairness cases | V: isolated S and L controls |
| `phased-bidirectional-election` | EXECUTABLE PASS; direct/PlusCal/Docker parity | V: `sha256:61644cac579ff143b501fc6e298bfa16ee98b6e62dcfaf062cba82974d2c4f08` | 5 aliases / 4 variables | V: 20+ / 20-; 12/12 killed; 4 fairness cases | V: isolated S and L controls |
| `priority-message-resource-pool` | EXECUTABLE PASS; direct/PlusCal/Docker parity | V: `sha256:e2378dd8393934710326cd8f03ec1ef27ed11df67981904727c120869c2ddeb1` | 1 alias / 6 variables | V: 20+ / 20-; 12/12 killed; 8/8 fairness | V: S, L, HP, WF |
| `recoverable-atomic-commit` | EXECUTABLE PASS; direct/PlusCal/Docker parity | V: `sha256:e54fa93a50715f6d14245af18cb3800ac1c888cc5039df85e0d545f1b5385cd9` | 10 aliases / 12 variables | V: 20+ / 20-; 12/12 killed; 4 fairness cases | V: isolated S and L controls |
| `sequence-ring-multicast` | EXECUTABLE PASS; direct/PlusCal/Docker parity | V: `sha256:94a662b12996ffed7002d3f742cfcb0cd27fd071e98c49062fa564c2cf9d66e0` | 4 aliases / 10 variables | V: 20+ / 20-; 12/12 killed; 4 fairness cases | V: isolated S and L controls |
| `snapshot-conflict-key-value-transactions` | EXECUTABLE PASS; repaired PlusCal/Docker parity | V: `sha256:e681997c42d8430c2c3cebb05b58c9e138d00662d387ab7493bc37e6c2df47a9` | 5 aliases / 10 variables | V: 21+ / 22-; 12/12 killed; 5 fairness checks | V: S, L, WF |
| `tso-fenced-owner-thief-deque` | EXECUTABLE PASS; direct/PlusCal/Docker projected parity | V: `sha256:767cc7146d8e13585cf558b58154b1c99f551523ce2d5e8c6d0016ba958695b1` | 5 aliases / 16 variables | V: 20+ / 20-; 12/12 killed; 5 fairness cases | V: isolated S and L controls |
| `two-turnstile-barrier` | EXECUTABLE PASS; direct/PlusCal/Docker parity | V: `sha256:35f7522425111dbcfbd495e7a406d465713bf4200565d99681762eceb44bb8e8` | 4 aliases / 7 variables | V: 20+ / 20-; 12/12 killed; 5 liveness checks | V: isolated S and L controls |
| `unordered-cut-snapshot` | EXECUTABLE PASS; direct/PlusCal/Docker parity | V: `sha256:7d977b07cccd2286918f9f436b596c85362610ad1e869ebc8730874a28c062d5` | 3 aliases / 10 variables | V: 20+ / 20-; 12/12 killed; 4 fairness cases | V: isolated S and L controls |

## Observable contract inventory

These alias and variable names are the current public manifest contract. They
are statically linted but remain provisional until executable refreeze.

- `abd-read-repair-register` — aliases: `Phase`, `Operation`, `Timestamp`,
  `MaybeValue`, `ReplicaTimestampMap`, `ReplicaValueMap`; variables: `phase`,
  `operation`, `pendingValue`, `responses`, `responseSeq`, `responseValue`,
  `propSeq`, `propValue`, `writeAcks`, `replicaSeq`, `replicaValue`, `up`,
  `result`, `done`, `startSeq`, `lastCompletedSeq`, `lastCompletedValue`.
- `abortable-queue-lock` — aliases: `Phase`, `Outcome`, `MaybeProc`,
  `AttemptCount`, `Delay`, `ProcSeq`, `LinkMap`; variables: `phase`, `queue`,
  `tail`, `pred`, `succ`, `owner`, `repairing`, `prevFixed`, `nextFixed`,
  `budget`, `grant`, `outcome`, `attempts`, `acquisitions`, `timeouts`,
  `entered`, `cancelled`.
- `byzantine-transaction-fallback` — aliases: `Phases`, `Decisions`, `Routes`,
  `RealDecisions`; variables: `phase`, `commitVotes`, `abortVotes`, `decision`,
  `route`, `loggedCommit`, `loggedAbort`, `certificate`, `recoverer`,
  `recoveryReplies`, `seenCommit`, `seenAbort`, `view`, `electionVotes`,
  `leaderCorrect`, `proposal`, `adoptions`, `writtenBack`, `completed`.
- `chase-lev-work-stealing-deque` — aliases: `Phases`, `Results`, `Indices`;
  variables: `phase`, `top`, `bottom`, `capacity`, `slots`, `contents`,
  `pending`, `result`, `savedTop`, `savedBottom`, `savedItem`, `pushes`,
  `pops`, `steals`, `begunSteals`, `grown`, `growthTop`.
- `dependency-sensitive-leaderless-commit` — aliases: `Status`, `Phase`,
  `MaybeCommand`; variables: `phase`, `command`, `known`, `preDeps`, `preSeq`,
  `seq`, `acceptedBy`, `decided`, `learned`, `ballot`, `coordinator`,
  `savedPhase`, `prepareVotes`.
- `drift-fenced-quorum-lease` — alias: `Actor`; variables: `realTime`,
  `clock`, `phase`, `attemptFence`, `responses`, `responseUntil`, `deadline`,
  `active`, `up`, `grantOwner`, `grantFence`, `grantUntil`, `resourceFence`,
  `uses`.
- `hazard-protected-ms-queue` — aliases: `Phases`, `Addr`, `MaybeValue`,
  `PopResult`; variables: `phase`, `head`, `tail`, `chain`, `allocated`,
  `payload`, `next`, `generation`, `hazardPrimary`, `hazardNext`, `savedHead`,
  `savedHeadGen`, `savedTail`, `savedTailGen`, `savedNext`, `savedNextGen`,
  `newNode`, `pendingValue`, `result`, `retired`, `scanCandidates`,
  `scanRemaining`, `scanSeen`, `pushes`, `pops`, `contents`.
- `helped-faa-wait-free-queue` — aliases: `Phase`, `OpKind`, `RequestStage`,
  `MaybeValue`, `ResultDomain`, `CellDomain`, `MaybeThread`, `Ticket`,
  `CellPosition`, `AllocationIndex`; variables: `phase`, `op`, `input`,
  `output`, `ticket`, `retries`, `enqIndex`, `deqIndex`, `cellValue`,
  `cellTaken`, `cellEnqReq`, `cellDeqReq`, `reqStage`, `reqTicket`,
  `reqResult`, `claimedBy`, `completed`.
- `incarnation-fenced-termination` — aliases: `Work`, `WorkKey`; variables:
  `active`, `up`, `inc`, `parent`, `debt`, `nextId`, `seen`, `completed`,
  `workNet`, `ackNet`, `declared`.
- `lossy-hinted-handoff-register` — aliases: `Clock`, `Version`, `Hint`,
  `Kind`, `Message`, `Phase`; variables: `up`, `store`, `hints`, `phase`,
  `epoch`, `context`, `pending`, `writeAcks`, `readAcks`, `readSeen`,
  `network`.
- `neutralized-epoch-reclamation` — aliases: `Phase`, `Epoch`, `Incarnation`,
  `MaybeEpoch`, `MaybeThread`; variables: `phase`, `globalEpoch`,
  `incarnation`, `announcedEpoch`, `announcedIncarnation`, `held`, `live`,
  `bags`, `retiredAt`, `retireOwner`, `pendingSignal`, `signalFrom`,
  `reclaimed`.
- `phased-bidirectional-election` — aliases: `Node`, `Direction`, `Status`,
  `Kind`, `MessageType`; variables: `status`, `phase`, `awaiting`, `messages`.
- `priority-message-resource-pool` — alias: `Message`; variables: `pending`,
  `granted`, `order`, `wanted`, `owned`, `mail`.
- `recoverable-atomic-commit` — aliases: `Coordinator`, `Actor`, `Epoch`,
  `CoordinatorPhase`, `Vote`, `RMState`, `Decision`, `TerminalDecision`,
  `Message`, `CrashCount`; variables: `up`, `epoch`, `leader`, `coordPhase`,
  `rmVote`, `rmState`, `reports`, `observedVote`, `observedState`,
  `coordDecision`, `messages`, `crashes`.
- `sequence-ring-multicast` — aliases: `Participants`, `Indices`, `Sequences`,
  `Phases`; variables: `slots`, `slotReaders`, `slotWriters`, `nextSeq`,
  `claimed`, `publishedParity`, `cursor`, `phase`, `consumed`, `publishedSeq`.
- `snapshot-conflict-key-value-transactions` — aliases: `DBValue`,
  `StoreType`, `Phase`, `Outcome`, `ReadMap`; variables: `store`, `active`,
  `phase`, `snapshot`, `readKeys`, `writeKeys`, `readValues`, `staged`,
  `missed`, `outcome`.
- `tso-fenced-owner-thief-deque` — aliases: `Thief`, `Index`, `Bound`,
  `Phases`, `Results`; variables: `phase`, `memTop`, `memBottom`, `memSlots`,
  `storeBuffer`, `contents`, `pending`, `result`, `savedTop`, `savedBottom`,
  `savedItem`, `pushes`, `pops`, `steals`, `begunSteals`, `fences`.
- `two-turnstile-barrier` — aliases: `Phase`, `MaybeThread`,
  `ParticipantCount`, `Round`; variables: `phase`, `lockOwner`, `count`,
  `entryPermits`, `exitPermits`, `arrivals`, `completed`.
- `unordered-cut-snapshot` — aliases: `Phase`, `Message`, `Marker`; variables:
  `app`, `sentSeq`, `network`, `phase`, `localSnap`, `postRecord`, `cutKnown`,
  `cut`, `channelSnap`, `markers`.

## PlusCal availability and next executable step

“Available” here means only that a file or cited source exists. It does not
mean translation or semantic parity has been verified at the proposed digest.

| Task | Provisional PlusCal availability or blocker | Next executable step |
|---|---|---|
| `abd-read-repair-register` | V: translated local PlusCal package; exact action/fairness API; direct and PlusCal pass all ten pinned-Docker gates at `48974c...` | Complete; retain as the register/read-repair parity canary. |
| `abortable-queue-lock` | V: genuine translated PlusCal package; exact queue/timeout-repair action projection; direct and PlusCal pass all ten local and pinned-Docker gates with 30,300 aggregate states at `b6ff4d...` | Complete; retain the repaired hidden-Safety independence defect as evaluator regression evidence. |
| `byzantine-transaction-fallback` | V: direct local/Docker refreeze passes at `adc028...`; pinned translator generates `CollectVote(self)` rather than required `CollectVote(t,s,d)` and likewise collapses every heterogeneous action signature | The transparent-adapter policy now permits exact tuple projection; implement and audit the real PlusCal algorithm before promotion. |
| `chase-lev-work-stealing-deque` | V: genuine translated PlusCal package; exact 14-action mapping with no generated program counter; direct and PlusCal pass all ten local and pinned-Docker gates with 60,161 aggregate states at `8e0aca...` | Complete; retain as the SC work-stealing deque parity canary. |
| `dependency-sensitive-leaderless-commit` | V: direct local/Docker refreeze passes at `282064...`; no genuine PlusCal source; exact fast/slow merge and recovery boundaries remain unresolved | Prototype those exact atomic boundaries; transparent generated-action adapters are allowed, but genuine behavioral parity must still pass. |
| `drift-fenced-quorum-lease` | V: genuine translated PlusCal package; fixed-ready-quorum WF repair; direct and PlusCal pass all ten local and pinned-Docker gates with exact projected state parity at `058ca6...` | Complete; retain rotating-quorum readiness as a liveness-curation regression. |
| `hazard-protected-ms-queue` | V: direct local/Docker refreeze passes at `faabd2...`; no genuine PlusCal package; parameterized CAS/hazard-publication boundaries remain unresolved | Prototype exact signatures and atomic boundaries without exposing projected intermediate states; retain as static-ready until parity passes. |
| `helped-faa-wait-free-queue` | V: direct local/Docker refreeze passes at `471d5a...`; pinned translator generates `BeginEnqueue(self)` and helper `Action(self)` rather than the required `(p,v)` and `(h,p)` signatures | The transparent-adapter policy removes the compiler-ABI blocker; implement and audit the real PlusCal queue before promotion. |
| `incarnation-fenced-termination` | V: genuine translated PlusCal package; exact incarnation-fencing action projection; direct and PlusCal pass all ten local and pinned-Docker gates with 70,419 aggregate states at `6ff33f...` | Complete; retain as the crash/recovery termination canary. |
| `lossy-hinted-handoff-register` | V: direct local/Docker refreeze passes at `f5c438...`; pinned upstream PlusCal models omit lossy delivery, hinted obligations/acks, vector-clock siblings, epochs, and repair | Author a new exact PlusCal algorithm; retain as static-ready until behavioral parity passes. |
| `neutralized-epoch-reclamation` | V: genuine translated PlusCal package; direct and PlusCal pass all ten local and pinned-Docker gates with 3,267,765 aggregate state observations at `2ef4d9...` | Complete; retain as the neutralization/recovery memory-reclamation parity canary. |
| `phased-bidirectional-election` | V: genuine translated PlusCal package; exact eight-action record-message projection; direct and PlusCal pass all ten local and pinned-Docker gates with 179,440 aggregate states at `61644c...` | Complete; retain the repaired candidate-Safety isolation defect as evaluator regression evidence. |
| `priority-message-resource-pool` | V: genuine local PlusCal package; exact seven-action API; direct and PlusCal pass all ten pinned-Docker gates at `e2378d...` | Complete; retain as the first refreeze and calibration canary. |
| `recoverable-atomic-commit` | V: genuine translated PlusCal package; direct and PlusCal pass all ten local and pinned-Docker gates with 61,483 aggregate states at `e54fa9...` | Complete; retain as the crash/recovery and ten-action parity canary. |
| `sequence-ring-multicast` | V: genuine translated PlusCal package; exact four-action ring projection; direct and PlusCal pass all ten pinned-Docker gates with 1,868 aggregate states at `94a662...` | Complete; retain as the bounded ring-buffer multicast parity canary. |
| `snapshot-conflict-key-value-transactions` | V: repaired genuine PlusCal model; exact five-action API; direct and PlusCal pass all ten pinned-Docker gates at `e68199...` | Complete; retain the discovered stale-commit-decision race as curation evidence. |
| `tso-fenced-owner-thief-deque` | V: genuine translated PlusCal package preserves separate TSO store, flush, fence, ordered-load, and CAS labels; both modes pass all ten local and pinned-Docker gates at `767cc7...` | Complete; projected behavior is equivalent while auxiliary PlusCal program counters account for the 142,780 versus 142,591 raw-state totals. |
| `two-turnstile-barrier` | V: genuine PlusCal parity, 12/12 mutant kills, and isolated false-property controls at `35f752...` | Complete; retain as a low-cost reusable-barrier canary. |
| `unordered-cut-snapshot` | V: genuine translated PlusCal package; exact marker/channel action projection; direct and PlusCal pass all ten local and pinned-Docker gates with 31,700 aggregate states at `7d977b...` | Complete; retain as the unordered-channel snapshot parity canary. |

## Serial refreeze priority

The refreeze should remain serial so a task digest, oracle digest, generated
evidence, and score artifacts cannot be mixed with concurrent edits. The
recommended order deliberately starts with inexpensive pipeline canaries, then
pulls semantically risky tasks forward so evaluator defects and difficulty
problems are found early.

1. `priority-message-resource-pool` — **complete** at `e2378d...`; the direct
   and genuine PlusCal packages pass all ten pinned-Docker gates, all 40
   traces, all 12 mutants, and all eight fairness cases.
2. `abd-read-repair-register` — **complete** at `48974c...`; 40/40 traces,
   12/12 mutants, evaluator API, and direct/PlusCal local and pinned-Docker
   scores pass with identical 1,166,958-state aggregates.
3. `snapshot-conflict-key-value-transactions` — **complete** at `e68199...`;
   43/43 traces and 12/12 mutants pass, and the PlusCal refreeze repaired a
   real stale-commit-decision race before reaching all-ten-gate parity.
4. `dependency-sensitive-leaderless-commit` — direct evidence **complete** at
   `282064...` with 42/42 traces and 13/13 mutants; genuine PlusCal exact-action
   parity remains a documented blocker, so the task is not promoted.
5. `hazard-protected-ms-queue` — direct evidence **complete** at `faabd2...`
   with 40/40 traces, 12/12 mutants, isolated property controls, and identical
   1,101,185-state local/Docker goldens; genuine PlusCal CAS/hazard action
   parity remains a documented blocker.
6. `lossy-hinted-handoff-register` — direct evidence **complete** at
   `f5c438...` with 43/43 traces, 12/12 mutants, isolated property controls,
   and identical 1,116,743-state local/Docker goldens; upstream PlusCal lacks
   the benchmark's essential semantics, so a new exact model remains required.
7. `two-turnstile-barrier` — low-cost unpinned-digest canary for the second
   integration batch.
8. `recoverable-atomic-commit` — crash/recovery semantics and ten aliases.
9. `neutralized-epoch-reclamation` — reclamation safety plus liveness/fairness.
10. `helped-faa-wait-free-queue` — 45 traces, 13 mutants, and high alias
    surface.
11. `phased-bidirectional-election` — compact state, message-schema check.
12. `sequence-ring-multicast` — bounded sequence/index validation.
13. `unordered-cut-snapshot` — marker/channel projection and fairness.
14. `incarnation-fenced-termination` — fencing and stale-message witnesses.
15. `abortable-queue-lock` — cancellation/repair lifecycle.
16. `chase-lev-work-stealing-deque` — resize and CAS interleavings.
17. `tso-fenced-owner-thief-deque` — weak-memory integration risk.
18. `drift-fenced-quorum-lease` — clock/drift state-space and temporal checks.
19. `byzantine-transaction-fallback` — largest evidence suite; run after the
    pipeline has survived the earlier fault, recovery, and fairness tasks.

The last position is not a low priority for benchmark value. It is a
resource-ordering choice: its 51 traces and 15 mutants make it the most
expensive final integration check.

## Required refreeze protocol

For each task, complete and publish one standalone milestone before starting
the next:

1. stop edits and recompute the task and direct-golden directory digests;
2. ensure the task rationale has a pinned source link and task-specific
   “why selected” section; add a pre-TLC audit if one is missing;
3. rerun static validation and contract lint;
4. run SANY over candidate, wrapper, oracle, and any PlusCal-generated module;
5. run the direct golden with one TLC worker before evaluator or parallel runs;
6. regenerate and verify every positive/negative trace, retained mutant, and
   fairness/lasso case at the final task digest;
7. run controlled `Safety == FALSE` and `Liveness == FALSE` submissions where
   applicable, checking that only the intended candidate diagnostic fails;
8. translate and score a genuine PlusCal package, or record a precise
   observable-action/type blocker;
9. rerun direct and PlusCal packages through the evaluator API and pinned
   networkless container;
10. update evidence digests and the fact sheet only after all verdicts are
    stable; then commit and push that single task milestone.

Early agent calibration should begin after tasks 1–3, not after all 19 are
finished. Run a small fixed-seed frontier sample at that point and again after
tasks 6 and 10. Use the gate profile to detect evaluator defects and tune the
remaining task mix; do not discard a semantically valid task merely because a
particular model solves it.
