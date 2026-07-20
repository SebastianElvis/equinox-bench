# TLA-AgentBench construction plan

Last updated: 2026-07-20

## Objective

Build a publishable, offline NL-to-TLA+/PlusCal benchmark for concurrent and
distributed protocols. Correctness is behavioral rather than textual: a
submission must implement the protocol described in structured prose and pass
hidden trace, mutant, safety, liveness, robustness, and non-vacuity checks.

The release target is:

- 30 fully public development tasks;
- 150 private scored tasks from 120 distinct algorithm lineages and 30 genuine
  semantic variants;
- a 60% distributed / 40% shared-memory-concurrency scored-set split;
- at least 60 liveness/fairness tasks, 45 assumption-sensitive tasks, and 60
  multi-phase or composed-protocol tasks;
- mean pass@1 over three independent runs as the headline score;
- less than 40% verified pass@1 for both Claude Code with Fable 5 and Codex with
  GPT-5.6 Sol, while retaining at least 10% success on anchor tasks.

The benchmark does not use BLEU, edit distance, reference-text matching, or an
LLM judge for correctness.

## Current progress

### Harness and curation foundation

The repository is private and incrementally pushed to
`SebastianElvis/fv-agent-bench` on `main`. The Python package currently provides
typed task/submission/result schemas and the following CLIs:

- `validate-task`
- `validate-submission`
- `lint-contract`
- `score`
- `audit-traces`
- `record-mutant-audit`
- `audit-evaluator-api`
- registry/source validation and agent-run summarization commands

`lint-contract` is now a non-legacy corpus gate for the public observable API.
It rejects undefined type aliases, unquoted enum atoms, prose-shaped type
descriptions, unbalanced expressions, and cyclic aliases. Curators may publish
reusable aliases only through `observable.type_definitions`. The command is
separate from `validate-task` while the 39 known legacy contract defects are
being migrated, so it can guide repair without making unrelated historical
task packages unloadable.

The evaluator has package/build, execution, non-vacuity, positive-inclusion,
negative-exclusion, under-specification, over-specification, safety, liveness,
and robustness gates. It supports direct TLA+ and PlusCal, private oracle
wrappers, deterministic trace replay, action coverage, mutation evidence,
redacted output, and networkless Docker execution. Security regression tests
cover malicious layouts and collisions with public/private evaluator modules.
The Inspect adapter now matches the supervised CLI's private delivery boundary:
it assigns a stable opaque scored ID and omits descriptive task IDs, provenance,
difficulty, prompt titles, and repository paths from agent-visible inputs and
redacted results.
PlusCal mode now requires an actual embedded algorithm block, and a generated
post-translation interface module makes SANY resolve every required action at
its exact arity. Transparent, injective adapters from public parameters to
distinct `PC*` generated labels are allowed; they do not bypass any semantic
gate. This removes compiler-ABI blockers while preserving the requirement that
the observable transition itself come from the PlusCal label.
The Docker wrapper now derives its aggregate timeout from every sequential
inner stage and force-removes named containers on timeout; this replaced a
fixed 900-second cap that could preempt a healthy large private suite and leak
its daemon-owned container.

The source registry, curator guide, scoring documentation, security
documentation, baseline instructions, and related-work archive are in place.
The current evaluator was rebuilt from committed source `164023f` and pinned
locally as
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`;
[`docs/EVALUATOR-IMAGE.md`](EVALUATOR-IMAGE.md) records its contents,
reproduction command, and the remaining remote-publication requirement.
Every dataset task is required by validation and tests to contain a
`RATIONALE.md` explaining:

1. what protocol or semantic problem the task models;
2. why the task was selected;
3. what makes it discriminating;
4. its source/provenance basis;
5. any redistribution or anonymization considerations;
6. a `References` section containing at least one direct source link.

Candidate-authored fairness enforcement is being hardened independently of the
curator-supplied `FairSpec` fixtures. The ABD register, drift-fenced lease,
hazard-protected queue, neutralized epoch reclamation, and unordered snapshot
now each run both a task-specific progress property and the exact required
weak-fairness contract under the submission's own `Spec`. Golden submissions
pass these checks; explicit submissions with the required fairness removed
produce temporal violations.

Over-strong fairness remains a known evaluator gap except for the
drift-fenced lease. That task has a bounded rotating-availability lasso which
the required weak fairness admits and blanket strong fairness excludes; both
sides complete in under one second. An analogous ABD check was rejected after
the blanket-strong-fairness proof exceeded ten minutes, far beyond its
declared limit. The hazard queue, neutralized reclamation, and unordered
snapshot currently have no retained bounded lasso that distinguishes WF from
SF without changing the required progress contract. Before release, either
add source-justified bounded distinguishing lassos for those four tasks or
publish this limitation explicitly.

The fairness hardening changed private task digests, so all 60 retained mutants
were rescored rather than relabeling old evidence. Each of the five tasks has a
fresh 12/12, 100%-kill audit with separate evaluated and normalized task
digests, followed by a passing golden run at the normalized final digest.

### Private pilot

The private pilot target is 30 tasks: 18 distributed and 12 concurrent.
Thirty executable task packages are committed and pushed:

| Task | Domain | Provenance | Difficulty |
|---|---|---|---|
| `quorum-reconfiguration` | distributed | new oracle | hard |
| `hazard-snapshot-reclamation` | concurrent | new oracle | hard |
| `ring-credit-termination` | distributed | artifact | expert |
| `term-log-recovery` | distributed | new oracle | expert |
| `forgeable-echo-dissemination` | distributed | semantic variant | hard |
| `release-acquire-sequence-ring` | concurrent | semantic variant | expert |
| `two-turnstile-barrier` | concurrent | artifact | expert |
| `recoverable-atomic-commit` | distributed | semantic variant | expert |
| `two-phase-commit-with-backup-manager` | distributed | artifact | hard |
| `tso-buffered-peterson` | concurrent | new oracle | expert |
| `hazard-protected-ms-queue` | concurrent | new oracle | expert |
| `unordered-cut-snapshot` | distributed | semantic variant | expert |
| `abortable-queue-lock` | concurrent | new oracle | expert |
| `abd-read-repair-register` | distributed | new oracle | expert |
| `phased-bidirectional-election` | distributed | new oracle | expert |
| `drift-fenced-quorum-lease` | distributed | new oracle | expert |
| `incarnation-fenced-termination` | distributed | semantic variant | expert |
| `neutralized-epoch-reclamation` | concurrent | new oracle | expert |
| `chase-lev-work-stealing-deque` | concurrent | new oracle | expert |
| `failover-checkpoint-coordination` | distributed | artifact | expert |
| `lossy-hinted-handoff-register` | distributed | new oracle | expert |
| `tso-fenced-owner-thief-deque` | concurrent | semantic variant | expert |
| `overlap-versioned-log-reconfiguration` | distributed | new oracle | expert |
| `dependency-sensitive-leaderless-commit` | distributed | artifact | expert |
| `priority-message-resource-pool` | concurrent | artifact | expert |
| `helped-faa-wait-free-queue` | concurrent | new oracle | expert |
| `snapshot-conflict-key-value-transactions` | concurrent | artifact | hard |
| `byzantine-transaction-fallback` | distributed | new oracle | expert |
| `certified-branch-locking` | distributed | artifact | expert |
| `ordered-delta-progress-tracking` | distributed | artifact | medium |

Each package has at least 20 positive traces, at least 20 negative traces, 12
retained non-equivalent mutants, and at least four fairness/lasso cases in its
curation corpus. Release readiness is stricter than package presence: 25 of
the 30 pilot tasks have executable passing direct/PlusCal evidence, while five
remain static-ready. Ring-credit termination's genuine PlusCal package is now
translated and verified; the remaining five are
`dependency-sensitive-leaderless-commit`, `hazard-protected-ms-queue`,
`lossy-hinted-handoff-register`, `helped-faa-wait-free-queue`, and
`byzantine-transaction-fallback`.

The target-aware registry validator now checks this pilot independently of the
150-task final allocation. The 18/12 domain split is correct. A provenance
audit found that `term-log-recovery` had been incorrectly counted as
artifact-backed in this registry even though its manifest, rationale, fact
sheet, and source audit all classify its independently authored bounded model
as `new_oracle`. The evidence-honest correction is now complete: the registry
contains exactly 9 artifact-backed, 15 new-oracle, and 6 genuine
semantic-variant tasks, and validates the declared 18/12 domain split and
9/15/6 provenance target.

The two replacements were admitted atomically:

- `forgeable-echo-dissemination` replaces `threshold-relay-dissemination`
  while preserving the participant and threshold structure and changing the
  identity-authentication assumption; and
- `release-acquire-sequence-ring` replaces `sequence-ring-multicast` with
  split ordinary buffering, release publication, and acquire-only reads.

Both displaced artifact tasks remain valid curated tasks outside the
composition-frozen 30-task pilot. The pilot remains `in_construction` because
independent source/model review, adjudication, blind reconstruction, and
leakage review are still unfinished—not because its composition is invalid.

Outside the composition-frozen pilot, `epoch-recovering-lossy-token-ring` is
now the fiftieth committed task package. It is a distributed semantic variant
with split lossy delivery, bounded absence detection, epoch-fenced
regeneration, and a loss-free final epoch. At final digest `e2adb924...`,
direct TLA+ and genuine PlusCal both pass all ten local gates, all 40 projected
traces validate, the evaluator API audit passes, and 14/14 retained mutants
are killed. Its rationale describes what it models, why it was selected, and
links both the reliable TLA+ lineage and Dijkstra's recovery source. Pinned
networkless-Docker direct and PlusCal refreezes now reproduce both local
verdicts, task/submission digests, and the 1,601/1,515 state totals.

`forgeable-echo-dissemination` is the fifty-first committed package and now
occupies the pilot's distributed semantic-variant slot. A faulty actual source
may selectively forge multiple claimed identities, while a correct source can
claim only itself. At final digest `8b0d9d...`, direct TLA+ and genuine PlusCal
each pass all ten gates locally and in the pinned networkless image with exact
774,437-state parity. All 40 traces validate, 13/13 mutants are killed, and
the evaluator API audit passes all 11 hidden configurations.

`publish-on-ping-reclamation` is the fifty-second committed package. It is a
new bounded HazardPtrPOP oracle grounded in the PPoPP 2025 paper and archival
artifact: reservations remain private until a ping handler publishes and then
acknowledges them, while concurrent reclaimers retain separate counter
snapshots and wait sets. At final digest `b41f95...`, direct TLA+ and genuine
PlusCal each pass all ten gates locally and in the pinned networkless image
with exact 7,720-state parity. All 40 traces validate, 12/12 serially
evaluated mutants are killed without timeouts, five fairness cases are
present, and the evaluator API audit passes 19 configurations. The rationale
and source audit state the finite SC abstraction and exclude POSIX, full C11,
allocator reuse, and performance claims.

`release-acquire-sequence-ring` is the fifty-third committed package and
occupies the pilot's concurrent semantic-variant slot. The task separates
claim, producer-local ordinary buffering, FIFO release flush, acquire read,
and completion, while explicitly excluding full axiomatic C11 semantics. At
final digest `1b9d3b...`, direct TLA+ and genuine PlusCal each pass all ten
gates locally and in the pinned networkless image with exact 4,346-state
parity. All 40 traces validate, 12/12 mutants are killed without timeouts,
five fairness cases distinguish missing progress assumptions, and the
evaluator API audit passes all 16 configurations.

`balanced-relaxed-fifo` is the fifty-fourth committed package. It is a bounded
PPoPP 2025 paper/artifact-derived deterministic-scan variant of a balanced
relaxed FIFO: enqueue and the fast dequeue path use two-choice counters, while
an empty sample enters a split collect/validate scan whose version change
forces restart. At final digest `22cfce...`, direct TLA+ and genuinely
translated PlusCal pass all ten gates locally and in the pinned 16-GiB
networkless image with exact 6,705,054-state parity. All 40 traces validate,
14/14 full-score mutants are rejected without timeouts, the evaluator API
audit passes 12 configurations, and a `Safety == TRUE` wrong-rank control is
still rejected by hidden safety. Its delivery audit exposes only the anonymous
prompt, reduced interface, and public configurations under an opaque scored
ID.

Pilot 11, `hazard-protected-ms-queue`, is machine-complete. It composes the
Michael-Scott lock-free queue with generation-tagged hazard-pointer
reclamation. Current evidence:

- structured prompt, task manifest, public configurations, oracle, private
  checks, source fact sheet, and `RATIONALE.md`: complete;
- three primary papers/artifact sources downloaded and registered: complete;
- 20 positive and 20 negative projected traces: all machine-validated;
- four fairness variants: oracle outcomes validated;
- all ten oracle gate families: pass;
- exhaustive small scope: 52,176 distinct states at depth 46;
- 12 retained semantic mutants: 12/12 machine-distinguished;
- full regression suite, private API audit, local official score, and
  network-disabled Docker score: pass;
- definitive seed-1 frontier calibration with Fable 5 and GPT-5.6 Sol:
  complete. Fable produced no valid package before the 269,358-token
  termination; Codex passed all ten semantic gates but consumed 3,356,757
  tokens. Both are official token-limit failures.

Twelve artifact-backed public development tasks are machine-complete; three
legacy harness fixtures remain outside the curated 30-task allocation. The
intended 30-task public development set has not yet been constructed. The
repository currently contains 30 machine-complete private pilot tasks. Pilot 12,
`unordered-cut-snapshot`, replaces the classic FIFO-marker assumption with
reliable unordered delivery and frozen sequence-prefix advertisements; its
oracle passes all ten gates in Docker with 40/40 audited traces and 12/12
retained mutants.

Public dev task 1, `paxos-single-decree`, is a bounded adaptation of the
official MIT-licensed TLA+ Examples Paxos artifact and Lamport's *Paxos Made
Simple*. It preserves prepare, persistent promise snapshots, highest-prior
safe-value selection, proposal and acceptance, quorum learning, agreement,
and the source-compatible fairness boundary. The final task digest is
`sha256:3f8e3c83f3adb08821d1631256459abf14271948f0f63bfc38911f39b173fb1b`.
Direct TLA+, genuine PlusCal, and both networkless-Docker goldens pass all ten
gates. Candidate-authored `Safety` and `Liveness` have isolated semantic
counterfactuals. The task has 44/44 audited traces, 12/12 killed mutants with no
timeouts and a 6.374-second maximum individual mutant check, and eight
fairness cases. Independent artifact-to-oracle review, blind reconstruction,
and release signoff remain outstanding.

Public dev task 2, `multipaxos-replicated-log`, extends the single-decree
anchor to one phase-one recovery covering multiple independent slots,
same-ballot phase-two reuse, out-of-order learning, and contiguous log
application. The pinned official Examples entry points to Giuliano Losa's
MIT-licensed artifact; the benchmark explicitly documents the minimal
paper-supported phase 2b, learning, and application layer added because the
artifact omits it. The final task digest is
`sha256:28b38689beb205b96a91e8ad28c8cb1660bfb3e86038defeb2e59ef2f2ac5216`.
Direct TLA+, translated PlusCal, and networkless-Docker goldens pass all ten
gates. The task has 47/47 audited traces, 12/12 killed mutants with no
timeouts, nine fairness cases, exact public aliases, and isolated semantic
checks for candidate-authored `Safety` and `Liveness`. Independent
artifact-to-oracle review, blind reconstruction, and release signoff remain
outstanding.

Public dev task 3, `fast-paxos`, models one initial fast ballot followed by
classic collision recovery. It preserves distinct quorum families, direct
conflicting fast votes, Lamport's O4 potentially-chosen test over reporting
and fast-quorum intersections, forced versus free recovery choices, ballot
fencing, and ballot-local learning. The final task digest is
`sha256:09517c1693d33c96580037da63410426917ba5f73dca238982afac90bb6476b8`.
Direct TLA+ and translated PlusCal pass all ten gates in networkless Docker
with identical projected execution scopes. The task has 48/48 audited traces,
12/12 killed mutants, eight fairness cases, and a private evaluator that
passes the 24-configuration candidate-API isolation audit. Candidate-authored
`Safety` and `Liveness` are now semantically evaluated with isolated false
counterfactuals. Independent
artifact-to-oracle review, blind reconstruction, and release signoff remain
outstanding.

Public dev task 4, `flexible-paxos`, isolates the exact cross-phase quorum
intersection requirement from the stronger same-family intersection commonly
assumed in classic Paxos. Its public scopes include internally disjoint
phase-one and phase-two quorum families in both directions. The oracle also
checks complete single-quorum phase-one reports, maximum-prior recovery,
strict promise fencing, ballot-local learning, and source-justified weak
fairness. The final task digest is
`sha256:e92f613e43ba7003460a23373d424851458dee529f62f7dd0075e49e0ea46f66`.
Direct TLA+, translated PlusCal, and both networkless-Docker goldens pass all
ten gate families. The task has 48/48 audited traces, 13/13 killed semantic
mutants, six fairness cases, semantic candidate-property counterfactuals, and
a private evaluator that passes the 20-configuration candidate-API isolation
audit. Independent
artifact-to-oracle review, blind reconstruction, and release signoff remain.

Public dev task 5, `disk-paxos`, models one-decree consensus through
single-writer persistent blocks on shared disks. It distinguishes volatile
processor failure from persistent disk state, recovers the maximum accepted
ballot from the owner's blocks, preserves adopted values across fresh
restarts, enforces write-before-read on one same disk quorum, and records
historical decisions even when a crash erases the current output. The audited
model corrects the community transcription's documented
union-versus-intersection typo. Its final task digest is
`sha256:33ba64ca8642d715beb3797b48b55d017e7b87b6e8ba6b8d293101f7d6a8ad22`.
The task has 47/47 machine-audited traces, 14/14 killed semantic mutants, four
fairness cases, and a 21-configuration candidate-API isolation audit. Direct
TLA+ and genuine translated PlusCal pass all ten gates in the current pinned
networkless image with eight TLC workers; their edge, small, and medium
execution scopes have identical projected state counts. Candidate `Safety` is
checked independently, and `Safety == FALSE` fails only the safety gate.
Independent blind reconstruction and release signoff remain.

Public dev task 6, `raft`, covers bounded leader election, replicated logs,
current-term commitment, application, crash/recovery, and delayed unordered
RPCs. It preserves durable term/vote/log state, up-to-date voting,
previous-index/term checks, conflict truncation, ballot-local acknowledgement
counting, and Raft's restriction against directly committing an old-term entry.
Its final task digest is
`sha256:c8bda25b4c34cd19155906fe028550bb16d0e39e0a80b93aed6b3d2afa3b8420`.
Direct TLA+ and genuine PlusCal pass all ten gates locally and in networkless
Docker. The task has 53/53 validated traces, 12/12 killed non-equivalent
semantic mutants, five fairness counterfactuals, and a 22-configuration
candidate-API isolation audit. Candidate-authored `Safety` and `Liveness`
are checked independently; a behaviorally redundant thirteenth mutant is
explicitly rejected rather than counted. Independent artifact-to-oracle
review, blind reconstruction, and release signoff remain.

The FIFO readers-writers development task is now a complete artifact-backed
concurrency benchmark rather than a prompt-only fixture. It models queued read
and write requests, FIFO admission, reader batching only at the queue head,
exclusive writers, and fair request/admission/finish progress. Its exact
two-alias, three-variable observable contract is frozen at
`sha256:a18d33e7148aead6fb5dbd22b95a6a6ae0b5c0fa3134edcd5944b1604036bd59`.
Direct TLA+ and byte-stable genuine PlusCal pass all ten pinned Docker gates;
44/44 traces pass, 12/12 mutants are killed without timeouts, four fairness
cases are retained, and false candidate properties fail only their respective
gates.

Public dev task 7, `byzantine-paxos`, formalizes the safety core of Lamport's
BPCon refinement. It distinguishes Byzantine-quorum intersection at a good
acceptor, weak-quorum relay evidence, locally known actually sent promises,
malicious leader and faulty-acceptor equivocation, carry-over safety, and
quorum-backed voting. The task intentionally makes no liveness claim because
the audited source does not define the necessary leader or scheduler
assumptions. Its frozen task digest is
`sha256:a3aa2cfadfb86795ad2d2eb157243a494eaeaa6bdf6dc53334e3c6da61128e3f`.
The repaired public contract now exposes exact Ballot, Acceptor, RelayRecord,
and total seven-field Message types, including all five quoted message tags.
Direct TLA+ and genuine PlusCal pass all ten gates in the current pinned
networkless image with
identical 205-state edge, 123,829-state small, and 174,062-state medium
projections. The small scope reaches all nine actions; 40/40 traces and 14/14
mutants have fresh declared-witness machine evidence. Two weak historical
mutants that survived the entire corpus and full scoring were replaced rather
than falsely retained. Candidate `Safety` is checked independently;
`Safety == FALSE` fails only the safety gate while hidden safety still passes.
Blind reconstruction, independent adjudication, and release signoff remain.

Public dev task 8, `byzantine-broadcast`, isolates authenticated asynchronous
reliable broadcast with a correct or Byzantine designated transmitter. It
distinguishes set-valued identity evidence from duplicate messages, selective
Byzantine equivocation from identity forgery, the `N-2T` relay threshold from
the `N-T` delivery threshold, and correct-action fairness from Byzantine
cooperation. Its final task digest is
`sha256:bc6b9a0127d92f42f22add3e0d8ca07a4a9763b3644cde2a381deeb465316ed1`.
Direct TLA+ and genuine PlusCal pass all ten gates in networkless Docker and
produce exactly matching projected scopes: 5 edge, 11,656 small, and 42,969
medium distinct states. The task has 40/40 validated traces, 12/12 killed
mutants, four fairness cases, and an 11-configuration candidate-API isolation
audit. Independent adjudication, blind reconstruction, and release signoff
remain.

Public dev task 9, `asynchronous-byzantine-agreement`, is explicitly named a
single-candidate Bracha–Toueg Byzantine broadcast projection. It preserves
the official artifact's Figure 3 ECHO/READY state machine without
overclaiming cross-value agreement or randomized consensus. It tests
non-forgeable distinct senders, selective Byzantine behavior, the rounded
strict-majority ECHO threshold, `T+1` READY amplification, `2T+1` decision,
correct-versus-faulty transmitter behavior, and benchmark-strengthened
per-instance correct-action fairness. Its frozen task digest is
`sha256:a5769cd2f625d23c91c2cce4ae9bee98af80e075e5bf9a6c01fb3a2444c245c8`.
Direct TLA+ and genuine PlusCal pass all ten gates in the pinned networkless
Docker image. The exact contract defines `Correct == Node \ Faulty` and types
all correct-only sets as `SUBSET Correct`. The task has 43/43 validated
traces, 14/14 killed mutants, seven fairness cases, and a 22-configuration
candidate-API isolation audit. Candidate `Safety == FALSE` and
`Liveness == FALSE` each fail only their corresponding gate. Independent
adjudication, blind reconstruction, and release signoff remain.

Public dev task 10, `bosco`, reconstructs Bosco's authenticated VOTE front end
rather than an unspecified underlying consensus protocol. It distinguishes
vote records from responding identities under Byzantine equivocation, gives
the strict high-threshold path priority, and retains the local proposal when
zero or two values exceed the low threshold. That last zero-qualifier case is
present in the paper but omitted by the official example; the source audit
records the deliberate choice. The task's observable record fields and stage
literals are now exact in the public interface. Its frozen digest is
`sha256:e0d731bc42c97e0f6e42c53742e98f35233bf37cff048d51b3c57309c41b2b78`.
Direct TLA+ and genuine PlusCal pass all ten gates in the pinned networkless
image after contention-free reruns. The task has 21 positive and 21 negative
traces, 14/14 killed mutants, seven fairness cases, and distinct 8-state edge,
89,038-state Byzantine small, and 10,274-state even-split medium scopes.
Independent adjudication, blind reconstruction, and release signoff remain.

Public dev task 11, `transaction-commit`, reconstructs the operational,
safety-only `TwoPhase.tla` state machine and treats the colocated
`TCommit.tla` as its abstract refinement contract rather than the requested
protocol itself. It distinguishes persistent Prepared messages from the
manager's processed-Prepared set, requires all participants before commit,
and preserves separate spontaneous manager and resource-manager aborts. Its
public contract now fixes the quoted state atoms and the exact heterogeneous
Prepared, Commit, and Abort record schemas used by the hidden evaluator. It
does not claim coordinator-failure handling, crash recovery, stable storage,
delivery fairness, or termination. Its corrected frozen task digest is
`sha256:29a519e0775f4845b9e88882bc6ddd8ac01fd455c2ddf1f3f73e3c64e3b3c1cf`.
Direct TLA+ and genuine PlusCal pass all ten gates in the pinned networkless
Docker image with exactly matching 12-state edge, 56-state small, and
288-state medium projections. The task has 20 positive and 20 pairwise
distinct negative traces, 14/14 killed mutants, and focused counterfactuals
that reject both `Liveness == FALSE` and an unjustified eventual-decision
claim. Independent adjudication, blind reconstruction, and release signoff
remain.

Public dev task 12, `chang-roberts-election`, reconstructs asynchronous
leader election on a reliable unidirectional ring with any subset of nodes
initiating. The benchmark explicitly follows the pinned official TLA+
artifact's minimum-identifier order dual, while documenting that the 1979
paper presents maximum-identifier election. Its exact string-valued observable
API, public `Id` operator, per-node weak fairness, and initiator-conditional
liveness contract pass `lint-contract` and the evaluator-API audit. The frozen
task digest is
`sha256:d1cba761f2fb12f4f557f115d1a8bcdf86f75ca5713cdfeff2cc9ec826f8b001`.
Direct TLA+ and genuine PlusCal pass all ten gates in the current pinned
networkless image with identical aggregate state counts. The task has 20
positive and 20 negative traces, 14/14 freshly rescored mutants, four fairness
cases, and two candidate-liveness counterfactuals that fail only liveness.
Independent adjudication, blind reconstruction, and release signoff remain.

Scored task 1, internally `scored-001`, is an expert PPoPP 2020 Wait-Free
Eras reclamation task. It preserves indexed per-held-object era reservations,
tagged slow requests, helper parent and handoff guards, help-before-era
advance, and ordered two-pass reclamation. An initial single-era abstraction
was rejected before freeze because a fresh operation could invalidate the
protection era of an older held parent. The corrected oracle exhausts a
focused 12,510,119-state nested-slot check. Its final task digest is
`sha256:d4582da01c081e2c7955622c393a1a8c66d4db89c4c71a9fa14da84dc831a0ea`.
The 40-witness corpus passes 20/20 positive and 20/20 negative checks; the
scorer runs 43 trace-related checks after adding task-specific coverage.
Thirteen of thirteen retained mutants are killed, five fairness cases are
recorded, and local plus networkless-Docker goldens pass all ten gate
families. Independent blind reconstruction and release signoff remain
outstanding.

Its immediate seed-1 frontier checkpoint is complete. Fable 5 used 311,678
tokens and produced no valid package. GPT-5.6 Sol used 4,293,002 verified
tokens and produced a valid package, but failed execution, negative exclusion,
over-specification, safety, and robustness while passing the other five gate
families. Both are eligible official token-limit failures, and Sol's stable
five-gate semantic failure is early evidence that this task is not merely
resource-hard. Networkless rescoring reproduced all verdicts and digests. The
aggregate distinct-state diagnostic still differs between the original run
and the pinned container rescore because that frozen image predates the
current aggregation fix and includes worker-order-dependent partial
counterexample counts. The source scorer now reports only completed
exhaustive, non-timeout checks, with a regression test for that definition.
Release evidence must be regenerated after rebuilding and repinning the image;
no exact aggregate state-count claim is made for this calibration. Full
evidence is recorded in
[`docs/calibration/scored-001-seed1.md`](calibration/scored-001-seed1.md).

Scored task 3, internally `scored-003`, is a safety-only adaptation of EEMARQ
from OPODIS 2022. It models successor-copy trimming, immutable prior-history
links, helped timestamps, versioned range traversal, separate next/prior VBR
validation rules, address reuse, and operation-specific rollback checkpoints.
The task intentionally excludes universal completion: Section 3.3 of the
source permits a range query to starve through repeated rollback after a prior
target is reused, and TLC reproduced that pattern. The current frozen digest is
`sha256:19f4d04dff10a1a0654ad301ba11fabe8737ac8857ab19e3eeda0ab3daff83dc`.
Its networkless golden passes all ten gate families, all 19 required actions
are reachable, 44/44 projected traces pass, 14/14 semantic mutants are killed,
and the private evaluator passes the 24-configuration candidate-API isolation
audit. A fresh seed-1 Fable 5 run on this digest used 254,777 tokens,
2,394.622 seconds, and seven tool calls before token termination without
creating a submission package. It is an eligible official resource failure
whose semantic quality is unknown. The matching GPT-5.6 Sol run used
3,949,498 verified tokens and passed only 3/10 gate families. An isolated
networkless replay reproduced all verdicts, both digests, and 9,967 aggregate
distinct states. The task is therefore resource-hard for both agents and
independently semantically hard for this Sol run. Blind reconstruction,
leakage review, and release signoff remain.

A seed-2 Fable 5 run independently reached the same official outcome: it used
266,245 runtime-metered tokens and seven tool calls over 2,285.043 seconds,
then token enforcement stopped it without `submission.json`. Because the run
manifest does not independently verify usage and no candidate package exists,
this is a second resource-hardness result rather than semantic evidence. See
[`docs/calibration/scored-003-seed2.md`](calibration/scored-003-seed2.md).

Scored task 4, internally `scored-004`, is a Hyaline-S memory-reclamation task
derived from the PLDI 2021 paper and its file-scoped BSD implementation. It
models atomic shared-slot entry handles, batch publication and reference debt,
leave-time acknowledgement, minimum birth eras, monotonically touched access
eras, distinct protection records for simultaneously held batches,
evidence-based stalled-slot avoidance, and directory growth retaining old
slots. Its honestly refrozen digest is
`sha256:ca20e999b9480ae61016a02c4985e80523dedf8315acdf169ab76efc5723ae0d`.
All 40 witnesses pass, all 14 mutants were freshly killed at the common
pre-normalization digest, and direct TLA+ and genuine PlusCal pass all ten
gates locally and in the pinned networkless image. False candidate safety and
liveness submissions fail only their respective gates. The complete
reconciliation record is in
[`curation/mutants/scored-004/REFREEZE_PLAN.md`](../curation/mutants/scored-004/REFREEZE_PLAN.md).

Fresh seed-1 calibration on that exact digest is complete. Fable 5 used
320,314 runtime-metered tokens and eight tool calls before token enforcement
stopped it without a package. GPT-5.6 Sol used 2,574,692 verified tokens,
produced a valid package, and passed only 4/10 gate families. An isolated
networkless replay reproduced both package digests, all verdicts, and 245
aggregate states; see
[`docs/calibration/scored-004-seed1.md`](calibration/scored-004-seed1.md).
Independent source/model review, adjudication, leakage review, blind
reconstruction, and release signoff remain.

Scored task 5, internally `scored-005`, is an expert bounded adaptation of the
binary Byzantine-agreement composition verified for Red Belly at DISC 2022.
It models distinct-sender `t+1` rebroadcast and `2t+1` delivery, Byzantine
equivocation without correct-identity forgery, round-local auxiliary-set
exchange, parity-guided estimate changes, immutable first decisions, and the
source-specific parity-good fairness boundary. Its frozen digest is
`sha256:6cff414a3d6bea5c9f0a5dbb98e4a72d7f4de6815c60a73659a98eb5ca71aae5`.
Direct TLA+ and genuine PlusCal pass all ten gates with eight TLC workers in
the current networkless image. Both modes validate the same 26 positive and 22
negative traces; all 14 retained mutants have machine-generated distinguishing
evidence. The small scope deliberately retains the complete two-bit qualifier
witness and exhausts in under two minutes. Independent review, blind
reconstruction, lexical-leakage audit, adjudication, and release signoff
remain.

Two independent GPT-5.6 Sol seeds now produced different valid submissions
with the same semantic profile: only package/build passed, while the other
nine gate families failed. Seed 2 used 7,578,458 verified tokens, 30 tool
calls, and 2,476.678 seconds. It is an eligible official token-limit and
semantic failure. A short curator-score overlap makes the seed-2 semantic
record provisional until an isolated replay; its resource verdict is final.

The first SCQ-derived `scored-002` draft was rejected before freeze. Its
physical-slot model permitted an earlier pending dequeue to own a subsequently
published value, but its projected `contents` removed that value only at the
later physical consume step. This made source-valid later empty returns
inconsistent with the abstract FIFO history. The task and oracle were removed
from the dataset; the pinned paper/artifact dossier and full rejection reason
remain under `curation/rejected/scored-002`. Any replacement must introduce a
source-justified pending-operation ownership/history abstraction and receive a
new task ID.

Pilot 13, `abortable-queue-lock`, models Scott and Scherer's timeout MCS
lineage with separately observable predecessor/successor repair and FIFO
handoff. It passes all ten gates with 40/40 audited traces, 12/12 mutants, and
four liveness variants.

Pilot 14, `abd-read-repair-register`, models the ABD single-writer atomic
register over crash-recovery replicas. It freezes quorum query responses,
requires reads to propagate the selected pair before returning, acknowledges
stale write-back while retaining newer replica state, and checks the
post-invocation completed-write floor. It passes all ten gates in the
network-disabled container with 40/40 audited traces, 12/12 mutants, four
liveness variants, and 96,392 small-scope states.

Pilot 15, `phased-bidirectional-election`, reconstructs the
Hirschberg–Sinclair ring-election lineage with exponentially increasing
bidirectional probes, suppression, passive relaying, reply reversal, and
phase-local response bookkeeping. Its action semantics choose the processed
message nondeterministically and tie passivation to that same record. It
passes all ten Docker gates with 40/40 audited traces, 12/12 mutants, four
liveness variants, and 2,074 small-scope states.

Pilot 16, `drift-fenced-quorum-lease`, combines majority grants,
crash-persistent server state, bounded physical-clock drift, renewal retries,
and persistent fencing at a protected resource. Its liveness obligation
correctly discharges when a continuously ready quorum is lost, while delayed
pre-pause operations remain subject to fencing. It passes all ten Docker gates
with 40/40 audited traces, 12/12 mutants, four liveness variants, and 21,412
small-scope states.

Pilot 17, `incarnation-fenced-termination`, transforms Dijkstra–Scholten
diffusing-computation termination into a bounded crash-recovery protocol.
Persistent parent and child obligations are reconciled across endpoint
incarnations, while stale work and acknowledgements remain in reliable
unordered transport. It passes all ten gates locally and in the
network-disabled container with 40/40 audited traces, 12/12 mutants, and four
liveness variants.

Pilot 18, `neutralized-epoch-reclamation`, is a bounded DEBRA+ abstraction
with private retirement bags, asynchronous neutralization, paired
epoch/incarnation announcements, crash-stop recovery, and a two-advance
reclamation delay. It is classified as a new oracle because the linked
implementation could not be anonymously retrieved with verifiable
redistribution terms. It passes all ten gates locally and in the
network-disabled container with 40/40 audited traces, 12/12 mutants, and four
liveness variants.

Pilot 19, `chase-lev-work-stealing-deque`, reconstructs the Chase–Lev dynamic
circular work-stealing deque with split bottom write/publication, monotone
logical indices over circular slots, atomic bounded growth with wrapped live
copying, saved-snapshot thief CAS, and the owner/thief last-item race. Its
saved-top multi-item classification admits the critical execution where a
thief removes the oldest item while the owner still returns its reserved
newest item. It has 40/40 audited traces, 12 concrete semantic mutants, four
fairness variants, and an archived primary SPAA paper; final container evidence
is recorded with the task package.

Pilot 20, `failover-checkpoint-coordination`, is grounded in the executable
MIT-licensed CheckpointCoordination artifact from the official TLA+ Examples
corpus. It composes durable replicated-log prefixes, caught-up leader election,
checkpoint leases, failure and partition recovery, timeout revocation, and
durable completion evidence. Its hidden negative basis retains the published
bad-optimization counterexample in which a newly elected leader incorrectly
replaces an outstanding lease merely because that lease names itself. The
oracle passes all ten gates locally and in the network-disabled container with
40/40 audited traces, 12/12 mutants, and six fairness cases. Its exact
`MaybeNode == Node \cup {None}` contract, direct candidate-property checks,
and genuine translated PlusCal submission are frozen at digest
`sha256:5b05e98cb9fe78a3843591d9070ccad53c892f2e21443143332bea77fac392d6`.

Pilot 21, `lossy-hinted-handoff-register`, is an artifact-informed new oracle
grounded in the Dynamo paper and the pinned VoldemortKV lineage from the
official TLA+ Examples corpus. It composes sloppy quorums, vector-clock sibling
preservation, persistent hinted handoff, crash recovery, lossy unordered
delivery with retry, stale-epoch rejection, read repair, and conditional
stable-period liveness. Its oracle passes all ten local gate families with
43/43 audited traces (21 positive and 22 negative), 12/12
machine-distinguished semantic mutants, seven fairness/lasso cases, and
156,452 exhaustive edge-scope states. The source audit records direct links,
licenses, pinned revisions, and the archived Dynamo PDF checksum.

Pilot 22, `tso-fenced-owner-thief-deque`, is the native-x86/TSO semantic
variant of the Chase–Lev lineage. Its operational memory model keeps ordinary
owner stores in a FIFO buffer, permits the slot store to flush before bottom
publication is issued, and retains only the source-required owner-pop fence
between the buffered bottom decrement and the following top load. Thief
top/bottom/slot loads rely on TSO load ordering rather than artificial fences.
The oracle passes all ten gate families locally and in the network-disabled
container at digest
`sha256:13d7862463394db9f185323d245fff720827c88767836df09319dcec3fed8fa8`,
with 40/40 audited traces, 12/12 mutants, seven liveness checks, and 145,528
aggregate distinct states. The archived PPoPP 2013 paper and fact sheet record
the corrected single-`mfence` source interpretation. Prompt version 1.1 also
makes the immediately empty owner-pop transition exact: it overwrites the
owner's sticky observations with current top, current bottom, and `None`.
The corresponding positive witness first creates non-default sticky
observations, then proves that the empty transition replaces all three.

Corrected seed-1 early calibration for prompt version 1.1 supersedes the
pre-clarification pilot-22 run. Claude Fable 5 exhausted its per-invocation
budget after 298,388 tokens, 493.281 seconds, and 10 tool calls without
producing `submission.json`, so it is an eligible official failure with no
semantic score. GPT-5.6 Sol produced a valid direct-TLA+ package after
2,196,042 tokens, 812.369 seconds, and 19 tool calls. It is an eligible
official post-hoc token failure, but it passes all ten semantic gate families:
22/22 positive traces, 21/21 negative traces, both over-specification checks,
all seven liveness checks, and both robustness checks. An independent
networkless-Docker rescore reproduced the exact task digest, submission digest
`sha256:d70144342c786dff01c177905ebbc0dbb53b10575a08aff24549d4ced04ee451`,
all verdicts, and 145,339 aggregate distinct states. Manual prompt/oracle
comparison found no residual ambiguity: both require the empty owner pop to
overwrite all three saved observations. This result is therefore valid
calibration evidence that pilot 22 is semantically too easy for Sol at
unbounded token use, while still failing the fixed official resource budget.

Pilot 23, `overlap-versioned-log-reconfiguration`, composes a replicated
operation log with per-node, lexicographically tagged membership state. It
tests strict-majority election and commitment, all-pairs old/new quorum
intersection, stale configuration installation, current-term oplog commitment
before reconfiguration, divergent-log rollback, leader completeness, and
durable crash recovery. The task is deliberately classified as a new oracle:
the CC BY 4.0 Zenodo MongoRaftReconfig artifact directly supports the log,
election, and configuration semantics, but not the benchmark's explicit
crash/recovery or fairness extension. Its final digest is
`sha256:993320b14f228bf2cc48a8d22d407c796dea9a696b62bd3e2531c9497e20d57c`;
all ten gates pass locally and in the network-disabled container, all 44
traces are machine-audited, and all 13 retained mutants are killed.

Pilot 24, `dependency-sensitive-leaderless-commit`, is grounded directly in
the Apache-2.0 executable EPaxos TLA+ artifact. Its finite expert slice
composes matching dependency/sequence fast replies, slow-quorum reconciliation,
phase-two acceptance, prepare-based higher-ballot recovery, fixed unavailable
replicas, and separate decision-learning fairness. The final source audit pins
the upstream module and license hashes and records the later recovery
correctness caveat rather than treating the full 2013 recovery logic as an
unquestioned oracle. The task passes all ten gates in the network-disabled
container, has 42/42 audited traces, kills 13/13 semantic mutants, and includes
an isolated three-instance witness where dependencies differ while reply
sequences remain equal.

Pilot 25, `priority-message-resource-pool`, is reconstructed from Stephan
Merz's executable MIT-licensed resource-allocator case study in the official
TLA+ Examples corpus. It preserves the complete message-split implementation
slice (`Request`, `RReq`, `Schedule`, `Allocate`, `RAlloc`, `Return`, and
`RRet`), partial grants and releases, the resource-sensitive priority rule,
and both published refinement layers. The task deliberately omits request
cancellation because the source does not define it. Its three scopes exhaust
at 965, 17,701, and 49 distinct states; the medium count exactly matches the
official `AllocatorImplementation` model. The frozen package has 40/40
audited traces, 12/12 directly discriminated mutants, seven fairness/lasso
cases, a passing private evaluator API audit, and identical all-ten-gate local
and networkless-Docker golden verdicts. Both final scorers report task digest
`sha256:52a82cc8aa9c1abc9f4ce5a7e49f13d9019634683533120554f0ef02a34963cd`,
submission digest
`sha256:f4cf1e03ab2f64c2d61e47543def701853634c74609d7067e746cb305e1b2c38`,
and 57,925 aggregate distinct states.

Pilot 26, `helped-faa-wait-free-queue`, is a newly authored bounded
sequentially consistent oracle grounded in the authors' MIT-licensed PPoPP
2016 fetch-and-add queue artifact. It preserves separate enqueue/dequeue FAA
frontiers, permanent skipped cells, bounded fast-path patience, published
slow-path requests, helper ownership and installation, FIFO settlement,
empty-return evidence, and explicit progress fairness. Linked-segment
allocation, reclamation, and the concrete cyclic helper scan are recorded
scope exclusions rather than silently approximated implementation details.
The frozen task has 45/45 audited traces, 13/13 killed mutants, and identical
all-ten-gate host and networkless-Docker golden verdicts at task digest
`sha256:cde3af2ce1728acce34d2a323979bc8b41feb6e3a86fc722308a13413d847c49`.

Pilot 29, `snapshot-conflict-key-value-transactions`, reconstructs the
official TLA+ Examples key-value snapshot artifact behind the PODC 2017
client-centric isolation work. It preserves atomic snapshot capture,
snapshot-only reads, private staged images, missed-write tracking,
first-committer-wins write conflicts, current-store preservation outside a
write set, and the intentional write-skew distinction from serializability.
Because the selected operational slice has no network, replication, or
faults, it is honestly classified concurrent and hard rather than distributed
or expert. The frozen package has 43/43 audited traces, 12/12 killed mutants,
and matching all-ten-gate sequential host and networkless-Docker golden
verdicts at task digest
`sha256:13ef8d40bdff8c4e5df76f912f3be99b0b12e13c3d15da5a4513c410dc9063ca`.

Pilot 28, `byzantine-transaction-fallback`, is a newly authored finite
abstraction of the MIT-licensed Basil SOSP 2021 evaluated artifact. It composes
the exact `5f+1` replication rule with asymmetric fast/slow commit and abort
thresholds, bounded Byzantine equivocation, durable logging, stalled-owner
recovery, divergent evidence, transaction-local fallback views, leader
reconciliation, adoption certificates, and cross-shard writeback. The frozen
package has 51/51 audited traces and kills 15/15 mutants. Local and
networkless-Docker golden scores pass all ten gates with identical task and
submission digests; their aggregate state diagnostics differ only in how soon
TLC discovers the expected negative-liveness lassos. The frozen task digest is
`sha256:01db18096baa576491529189819050ee617497f66cbe6c1643e04d8f1badb95b`.
Its immediate seed-1 frontier checkpoint is complete. Claude Code 2.1.214 with
Fable 5 used 260,437 tokens, 658.263 seconds, and eight tool calls before token
termination without a valid manifest. Codex CLI 0.142.5 with GPT-5.6 Sol used
2,749,139 verified tokens, 1,186.730 seconds, and 25 tool calls. Sol's valid
submission passed all ten semantic gate families and explored 2,727,651
aggregate distinct states, with submission digest
`sha256:a56bc16eb4ccc799293b4b214ca4514455e226747514903cbbed140e6832d86a`.
Both runs are eligible official failures under the 250,000-token limit. This
is useful early resource-hardness evidence, but Sol's semantic pass means the
task must not be used by itself to claim semantic difficulty.

Pilot 27, `certified-branch-locking`, is a faithful finite executable
abstraction of the MIT-licensed Simplified HotStuff certified-tree artifact
associated with PODC 2019. It preserves explicit upward-closed quorum
families, correct/Byzantine vote asymmetry, proposal-parent certification,
monotone correct vote rounds, grandparent lock movement, two-link commitment,
and ancestor comparability. It is honestly safety-only because the selected
artifact omits the pacemaker and view-change mechanisms needed for progress.
The source TLA+ reaches an external TLAPS proof-library dependency absent from
the stable Tools jar; that source-admission limitation is recorded, while the
finite benchmark oracle itself exhausts normally. The frozen package passes
all ten gates locally and in networkless Docker with 40/40 audited traces,
13/13 killed mutants, and task digest
`sha256:9a5c2fc495cc0a0e76c3d0442816ee427a90e02b4b3b89a561ab01fa2759815a`.

Pilot 30, `ordered-delta-progress-tracking`, is an artifact-backed finite
transcription of the Naiad clock protocol from SOSP 2013 and its accompanying
formal TLA+ report. It preserves node-local occupancy deltas,
positive-before-negative announcement, reliable per-sender/per-receiver FIFO
channels, delayed receiver estimates, exact information-in-transit
accounting, vacancy safety, and weakly fair draining. The frozen prompt version
1.1 honestly classifies the task as medium after both frontier agents solved
the pre-freeze semantics, and records that the source has reliable delivery
but no fault model. The final oracle passes all ten gate families locally and
in networkless Docker with 43/43 audited traces, 12/12 killed mutants, six
fairness cases, task digest
`sha256:5cebe0872ef23ff547009f2da680a7ebeebb2d57b7829fa11b29dc685c9fc318`,
submission digest
`sha256:947d1e4f71177879bdac9a66dca133ded15705ead594e809be3827008cae117f`,
and 1,249 aggregate distinct states. Pre-freeze seed-1 runs are retained only
as diagnostic evidence because the metadata correction changed the task
digest; official frontier calibration must use the final version.

Pilot 26 has also completed its first frontier checkpoint. Fable 5 used
288,123 tokens, 480.781 seconds, and eight tool calls and did not produce a
manifest. GPT-5.6 Sol used 3,437,863 tokens, 753.883 seconds, and 27 tool
calls; its valid package passed all ten gates. Independent networkless-Docker
scoring reproduced task digest
`sha256:cde3af2ce1728acce34d2a323979bc8b41feb6e3a86fc722308a13413d847c49`,
submission digest
`sha256:ce8163da482446bdae882829ae79ed24771b0e1b9451dad4abdc3d3634461f7c`,
every verdict, and 579,549 states. Both agents officially fail the token
budget, but the task is another resource-independent semantic-easiness warning
for Sol and cannot support the less-than-40% semantic target by itself.

Pilot 29 has completed an early seed-1 frontier checkpoint. Fable 5 used
259,651 tokens, 150.884 seconds, and 11 tool calls; GPT-5.6 Sol used 795,496
tokens, 415.213 seconds, and 10 tool calls. Both produced valid direct-TLA+
packages that pass all ten semantic gates, and both officially fail only the
250,000-token budget. Independent networkless-Docker rescoring reproduced task
digest
`sha256:13ef8d40bdff8c4e5df76f912f3be99b0b12e13c3d15da5a4513c410dc9063ca`,
Fable submission digest
`sha256:38cd834a370b369d38c4a294935d582afb925db6f18ae5500d36542a3922dad2`
with 138,000 aggregate distinct states, and Sol submission digest
`sha256:12d6d7d25282e218d583a859818b53650783b8592c423daa41b08da698d8f81e`
with 140,098 aggregate distinct states. This is a clear early-calibration
signal: the task is useful as an anchor but semantically easy for both
frontier agents. It will remain frozen and valid, while later selection must
increase protocol composition, fault distinctions, and liveness depth to
protect the release-wide less-than-40% target.

Pilot 27 has completed its seed-1 frontier checkpoint on the unchanged frozen
task. Fable 5 used 258,117 tokens, 187.342 seconds, and 10 tool calls;
GPT-5.6 Sol used 1,266,336 tokens, 460.054 seconds, and 17 tool calls. Both
produced valid packages passing all ten semantic gate families and officially
failed only the 250,000-token budget. Independent networkless-Docker rescoring
reproduced task digest
`sha256:9a5c2fc495cc0a0e76c3d0442816ee427a90e02b4b3b89a561ab01fa2759815a`,
Fable submission digest
`sha256:90be3ca3ef8f058d62d84a23455545a61c97c94a5a15d7a3855ef6a65a171558`,
Sol submission digest
`sha256:557c3abf65f453ae5803e13da50545c79e501e986f1d9310ea190a5498a2e6c8`,
and every gate verdict. Because Fable exceeded the budget by only 3.25% and
both unconstrained semantic attempts passed, this task is provisionally
budget-hard rather than a proven expert semantic discriminator. It remains
valid, but the scaled scored set must not rely on this lineage to establish
the less-than-40% semantic target.

Pilot 30 has completed seed-1 calibration on the final prompt-version-1.1
digest. Fable 5 used 267,343 tokens, 224.874 seconds, and 11 tool calls and
did not produce a valid package before token termination. GPT-5.6 Sol used
1,230,385 tokens, 472.080 seconds, and 15 tool calls; its valid package passed
all ten semantic gates. Independent networkless-Docker rescoring reproduced
task digest
`sha256:5cebe0872ef23ff547009f2da680a7ebeebb2d57b7829fa11b29dc685c9fc318`,
Sol submission digest
`sha256:41983d961d05820424d97d8814b50d346dd64ea1105551659a8f9c6f1e3dde7d`,
every verdict, and 1,249 aggregate distinct states. Both official seed-1
outcomes are failures; the Sol semantic pass is consistent with the
predeclared medium classification and reinforces the need for harder
compositional tasks in the scaled scored set.

### Frontier calibration

The completed pilot tasks have been exercised through external Claude Code and
Codex CLI runs, with trajectories and scorer outputs stored under `results/`.
These trajectories predate effective Docker resource attestation. The local
daemon was subsequently found to expose only 8,321,515,520 bytes despite the
16-GiB container request, so all existing trajectories are now
diagnostic-only and must be rerun before entering the official denominator.
The runner and summarizer fail closed for missing or insufficient attestation.
Docker Desktop is now configured for 16.5 GiB and the runner attests
17,250,099,200 effective bytes with 10 CPUs, so new official runs can start.
The most recent completed calibration is `scored-005`. Fable 5 exhausted
289,258 and 296,939 metered tokens in seeds 1 and 2 without a valid package.
Its first seed-3 attempt was interrupted after 99,660 verified tokens by a
provider `out_of_credits` rejection, so the runner correctly marked that
attempt ineligible. Post-attestation reruns now occupy all three seeds. They
used 256,031, 303,187, and 259,358 runtime-metered tokens and were all
terminated by official per-invocation enforcement without a manifest. Each
recorded 10-CPU/17,250,099,200-byte daemon capacity against the requested
8-CPU/16-GiB profile, making all three eligible official token-limit and
invalid-package failures. Fable 5's first verified three-run task score is
therefore 0% mean pass@1. An earlier post-attestation seed-2 provider
connection failure was correctly excluded and immediately rerun.
GPT-5.6 Sol exhausted 6,220,200 and 7,578,458 verified tokens in seeds 1 and 2;
both valid but independently generated packages passed only package/build and
failed the other nine semantic gate families. An isolated networkless replay
of seed 2 reproduced both digests, every gate count, and 43,375 aggregate
states exactly; it remains diagnostic because it preceded sufficient resource
attestation.
This is early evidence that the paper-derived Byzantine-agreement composition
is both resource-hard and semantically discriminating. These per-task outcomes
do not yet prove the release-wide less-than-40% target.

The target remains unproven until all scored tasks exist and both frontier
agents have completed the published three-run seed schedule under the official
resource limits.

The first rolling checkpoint on pilots 14–16 is complete at seed 1. All six
runs are official failures because both agents exceeded 250,000 tokens; Fable
also failed to package all three submissions. After correcting evaluator and
prompt/oracle defects found by the checkpoint, Codex passes ABD and the quorum
lease but genuinely over-specifies ring election by accepting stale/passive
returning probes. Its resource-independent semantic rate is therefore 2/3
(66.7%), which is too high for the intended difficulty. Pilots 19 onward must
increase semantic composition and distinguishing stale/fault/interleaving
cases rather than relying on the token gate.

An early seed-1 checkpoint on pilots 19–20 confirms the same calibration
problem. Fable exceeded the token accounting limit without a valid package on
both Chase–Lev work stealing and failover checkpoint coordination. Codex
produced valid packages that passed every hidden semantic gate on both tasks,
using 1,658,137 and 1,010,734 tokens respectively. Chase was independently
rescored in the networkless evaluator with identical digests and a 10/10
result; failover also reproduced 10/10 with identical digests. Failover's
pre-fix aggregate distinct-state diagnostic varied with timing because the TLC
parser retained the first progress count rather than the final summary. It now
selects the final count and has a regression test. Two corrected-image runs
agree on every per-check diagnostic: Chase explores 64,268 aggregate distinct
states and failover explores 626,817. All pre-fix aggregate state totals are
excluded from hardness conclusions.

Both tasks remain useful coverage but are semantic-easiness warnings and
should be reclassified downward rather than discarded. Future hard/expert
tasks must add discriminators that reduce resource-independent semantic
success, not manufacture apparent difficulty through token accounting.

The first seed-1 run on pilot 21, `lossy-hinted-handoff-register`, is
superseded in full because it exercised prompt version 1.0 and task digest
`sha256:523a3ee4a3b1bec80f55d4af346f450190d00466f8534e3a907b5539aa902e06`,
not the corrected task. It remains historical resource diagnostics only:
Fable used 282,284 tokens, nine tool calls, and 663.492 seconds before
per-invocation termination without a manifest; Sol used 4,540,150 verified
tokens, 36 tool calls, and 1,492.006 seconds, produced a valid package, and
was classified post hoc over budget. Neither is an official result for the
corrected task, and neither contributes semantic-hardness evidence.

That checkpoint found three task defects. One positive trace used the
oracle-only `Msg` constructor, the oracle retry actions could propose a
successor beyond `MaxNetwork` before TLC applied the state constraint, and the
fairness prose did not say whether the non-read action families were separate
strong-fairness obligations. Prompt version 1.1 said aggregate message
service is weakly fair and enumerates the eight separately strongly fair
retry/delivery families. The trace uses only the public observable record
schema, and every retry action enforces the network bound directly. The final
version-1.1 task digest was
`sha256:a5298557f70da32dcce5d6abefb098c107259b91966655dec9efcb2373779dfc`.

The version-1.1 calibration then exposed a fourth interface defect: hidden
checks selected the message fields `src` and `dst`, while the prompt described
only “source” and “destination.” Sol reasonably used `source` and
`destination`, so its apparent 4/10 semantic result is invalid hardness
evidence. Its official failure remains valid solely because it used 2,302,517
verified tokens against the 250,000-token limit. Fable used 276,207 tokens and
did not produce a manifest, so it also failed officially. Prompt version 1.2
now declares the exact public `Version`, `Hint`, and `Message` record schemas
and every evaluator-observed field name. The synchronized public and private
golden modules are byte-identical.

The frozen version-1.2 task digest is
`sha256:794b75fc0ad279738673b6b5a31153493a016831488d9542f5164418f1a0b65e`.
All 43 traces (21 positive and 22 negative) pass, all 12 retained mutants are
killed, and the golden oracle passes all ten gate families both locally and in
the network-disabled container. Both golden runs have submission digest
`sha256:e828e8dfb534ce18289822aa988132e164ddda7b040d94fb571df1e1584236f3`
and exactly 1,121,970 aggregate distinct states. Fresh seed-1 Fable and Sol
runs on prompt version 1.2 are complete. Claude Code 2.1.214 with Fable 5
exhausted per-invocation accounting after 279,787 tokens, 568.751 seconds, and
nine tool calls without producing `submission.json`; it is an eligible
official token/package failure with no semantic result. Codex CLI 0.142.5 with
GPT-5.6 Sol produced a valid direct-TLA+ package after
3,364,901 tokens, 1,293.528 seconds, and 25 tool calls. It is an eligible
official post-hoc token failure, but its package passes all ten semantic gate
families: all 23 positive checks, all 23 negative checks, both refinement
directions, safety, all ten liveness checks, and both robustness checks. An
independent networkless-Docker rescore reproduced task digest
`sha256:794b75fc0ad279738673b6b5a31153493a016831488d9542f5164418f1a0b65e`,
submission digest
`sha256:777412e6efbbe7a0014a77370f16c0b4bfec00a023703c63e64347fe0aae997c`,
every verdict, and 1,162,978 aggregate distinct states. Pilot 21 is therefore
a clean official resource failure for both agents but another
resource-independent semantic-easiness warning for Sol: it is resource-hard
under the official budget but semantically easy for Sol with unbounded tokens.

The Codex CLI currently reports authoritative token usage only in its terminal
`turn.completed` event. The runner cannot preempt at 250,000 tokens within a
turn; Codex compliance is post-hoc. Claude usage is visible only between model
invocations and can overshoot by one invocation. Run records now expose
`token_enforcement` (`post_hoc`, `per_invocation`, or `unrecorded` for legacy
records). The 250k limit remains the official score rule but must not be
described as hard token isolation.

The first seed-1 pilot-11 calibration exposed an interface-authoring defect:
`phase` was observable, but its exact string enumeration was absent from the
prompt while hidden checks compared those values. The prompt and manifest now
state the exact phase domain. That original run remains diagnostic only and
must be replaced on the corrected task version. After normalizing only those
labels, the Codex submission still failed oracle refinement because it
incorrectly required every unprotected scan candidate to be reclaimed before
`FinishScan`; the prose explicitly permits protected retired nodes to remain.
The corrected rerun exposed a second authoring ambiguity: the required saved
pointer variables were observable but their cleanup convention, and the fact
that `scanCandidates` shrinks after reclaim, were not stated. Those transition
effects are now explicit; pre-clarification runs remain diagnostic rather than
official calibration evidence. On the final exact task, Fable failed to
package and Codex reconstructed the bounded behavior but exceeded the token
budget by more than thirteen times. This proves a seed-1 resource failure for
both systems on pilot 11, but not semantic hardness or the release-wide
three-seed threshold.

## Per-task definition of done

A task is not a completed milestone until all of the following are true:

1. `RATIONALE.md` explains what the task is and why it was chosen and contains
   at least one direct paper or artifact link under `References`.
2. The source registry records venue, year, DOI, artifact URL, license, lineage,
   assumptions, properties, and public-TLA exposure.
3. The prompt uses the fixed Model, State, Communication, Transitions, Faults,
   Fairness, Properties, Observable Interface, and Deliverables structure
   without TLA+ fragments or identifying leakage.
4. The public manifest declares exact constants, observable variables, action
   signatures, required operators, allowed modules, and three finite scopes.
5. The oracle parses and exhausts small scope within two minutes and medium
   scope within ten minutes and 16 GB.
6. Every required action is reachable and task-specific antecedent/phase
   coverage is demonstrated.
7. At least 20 intended traces and 20 distinguishing negative traces are
   machine-validated.
8. At least 12 non-equivalent mutants have generated witnesses and every
   retained mutant fails an authoritative semantic gate.
9. Liveness tasks include at least four fair/unfair lasso cases.
10. Equivalent direct-TLA+ and PlusCal implementations pass identically where
    applicable.
11. API audit confirms private identifiers, traces, mutants, and counterexample
    states are not leaked.
12. The oracle passes all mandatory gates locally and in the pinned,
    network-disabled Docker image.
13. Full unit/integration tests, registry validation, source validation,
    reproducibility checks, and secret scans pass.
14. The task is added to the appropriate registry and documentation.
15. The standalone milestone is committed without signing and pushed to
    `main`.

Human curation remains a separate release requirement: Expert B review, Expert
C adjudication, blind reconstruction on the audited sample, and lexical leakage
review must be recorded before a task advances from `draft`.

## Execution roadmap

### Phase 1: calibrate and curate the completed 30-task private pilot

Task construction is complete at the required 18-distributed /
12-concurrent ratio. The remaining work in this phase is full frozen-set
calibration and human curation:

1. Continue the rolling
   seed-1 checkpoint with both target frontier CLIs on a domain-balanced
   sample from that batch. Diagnose package, resource, and semantic failures
   separately. Feed genuine semantic successes and misses into the next task
   briefs; do not wait for pilot 30 to discover that a task family is too easy
   or pathologically difficult.
2. Execute the complete three-seed schedule for all 30 frozen tasks and retain
   every eligible attempt. Rolling runs remain diagnostic and do not replace
   the official frozen score.
3. Complete Expert B review, Expert C adjudication where needed, blind
   reconstruction, and lexical-leakage review.
4. Classify failures as package, resource-budget, evaluator-interface, or
   semantic failures. Treat only the last category as direct evidence of
   semantic hardness.
5. Commit and push after each independently validated task, calibration, or
   curation
   milestone.

Pilot acceptance requires:

- all 30 oracles pass all gates;
- every retained mutant is discriminated;
- at least 90% blind reconstruction success on the audited sample;
- both target frontier agents remain below 40% on the frozen pilot;
- anchor success remains at least 10%;
- no unexplained domain-specific evaluator failures.

### Phase 2: build 30 public development tasks

1. Select separate, mostly well-known lineages, preferentially from the official
   TLA+ Examples corpus and redistributable artifacts.
2. Retain recognizable names and publish prompts, oracles, checks, traces,
   mutants, configurations, and curator notes.
3. Include representative direct-TLA+, PlusCal, distributed, concurrent,
   safety-only, and liveness tasks.
4. Use these tasks to stabilize contributor tooling, task templates, trace
   authoring, mutation generation, and local agent workflows.
5. Prevent lineage overlap with the private scored set.

### Phase 3: scale from the pilot to 150 private tasks

Construct the scored set according to the frozen category allocation:

| Area | Tasks |
|---|---:|
| Consensus and state-machine replication | 20 |
| Byzantine agreement and broadcast | 12 |
| Election, membership, clocks, snapshots, termination | 20 |
| Transactions, storage, replication, consistency | 22 |
| Reconfiguration, topology, and coordination | 16 |
| Mutual exclusion and locks | 14 |
| Concurrent data structures | 14 |
| Scheduling, work stealing, and barriers | 8 |
| Memory reclamation | 8 |
| Persistent and recoverable concurrency | 6 |
| Weak memory | 6 |
| Concurrent transactions and miscellaneous | 4 |

Provenance must total:

- 45 audited artifact-backed tasks;
- 75 paper-derived tasks with new hidden oracles;
- 30 expert-designed semantic variants.

Candidate discovery will cover PODC, DISC, OPODIS, SOSP, OSDI, NSDI, VLDB,
PPoPP, PLDI, CAV, and TACAS proceedings and their ACM/Zenodo/author artifacts.
Each candidate is scored 0–3 for operational completeness, semantic richness,
bounded modelability, oracle evidence, and contamination resistance, with a
minimum of 12/15.

Construction should proceed in 10-task batches. After every batch:

1. validate category/provenance/lineage totals;
2. run source and license audits;
3. run oracle and mutant suites;
4. run a frontier calibration sample;
5. inspect domain-specific gate failure distributions;
6. commit and push the frozen batch.

### Phase 4: final calibration and difficulty hardening

Run, at minimum:

- Claude Code with Fable 5;
- Codex with GPT-5.6 Sol;
- one strong open-weight coding model;
- a one-shot no-tools baseline;
- a verifier-enabled generic agent.

Official frontier evaluation uses three independent pass@1 runs per task with
the published seed schedule, 45 minutes, 250k tokens, 100 tool calls, 8 CPUs,
16 GB RAM, local documentation and TLA+ tools, and no network. Report pass@3
separately.

If either frontier system reaches 40% or higher, harden through predeclared,
semantically meaningful adjustments:

- compose interacting subprotocols;
- add fault, timing, authentication, or delivery distinctions;
- require recovery and reuse behavior;
- expose atomicity boundaries;
- strengthen liveness/fairness discrimination;
- add bounded scopes that activate rare transitions;
- retain additional source-derived mutants and distinguishing traces.

Do not remove a valid task merely because one model solved it, and do not count
syntax, TLC startup, or evaluator accidents as evidence of semantic hardness.
Any evaluator defect discovered by an agent run must be corrected, regression
tested, and followed by rescoring.

### Phase 5: release audit

Before claiming completion:

1. freeze manifests, prompts, oracles, checks, container digest, and seed
   schedule;
2. rerun every oracle and retained mutant from a clean checkout;
3. verify deterministic scores and projected traces;
4. run all sandbox, path traversal, fork bomb, memory, timeout, module
   collision, and private-file access tests;
5. complete license/provenance records and human review signoffs;
6. run lexical contamination scans against papers and public TLA+ corpora;
7. compute lineage-hierarchical bootstrap confidence intervals;
8. verify both named frontier systems score below 40%, with at least 10% anchor
   success;
9. publish the public dev set, harness, curator guide, source registry with
   private identifiers removed, container digest, baseline trajectories, model
   snapshots, and statistical analysis;
10. keep the scored tasks private behind a rate-limited service and record exact
    harness/model versions for every submission.

## Immediate next actions

1. Continue early calibration on the current refrozen private tasks. Fresh
   seed-1 pairs are complete for `scored-003` and `scored-004`; Fable seed 2
   is complete for `scored-003`; and both frontier seed-2 runs are complete for
   `scored-005`. Fable failed the token limit without a package in every one of
   the eligible runs. Resource-attested Fable reruns now fill all three
   `scored-005` seeds, each as an official token-limit/invalid-package failure,
   producing a verified 0% three-run mean. Sol failed
   the token limit and passed only 3/10 and 4/10
   semantic gate families on `scored-003` and `scored-004`; both
   `scored-005` Sol seeds passed only package/build. The seed-2 Sol package now
   has an exact isolated semantic replay. With sufficient Docker resources now
   attested, rerun the predeclared seeds for official evidence.
2. Promote the five remaining static-ready contracts in the order recorded by
   `docs/STATIC-CONTRACT-MIGRATION.md`. The rolling audit currently has 49
   executable passes, 5 static-ready contracts, 0 prompt-only contracts, and
   0 blockers across 54 committed tasks; see
   [`docs/OBSERVABLE-API-AUDIT.md`](OBSERVABLE-API-AUDIT.md).
   The first promoted task, `priority-message-resource-pool`, is frozen at
   `e2378d...` with 40/40 traces, 12/12 mutant kills, eight fairness cases,
   exact direct/PlusCal state parity, and all ten gates passing in the pinned
   networkless image.
3. Prototype the exact PlusCal boundaries documented for the direct-complete
   tasks, then continue recoverable atomic commit. Lossy hinted-handoff now
   has final direct evidence at `f5c438...`—43/43 traces, 12/12 mutants, seven
   fairness cases, isolated property controls, and identical 1,116,743-state
   local/Docker goldens—but needs a new PlusCal algorithm because the pinned
   upstream artifacts omit its lossy network, hints/acks, vector-clock
   siblings, epochs, and repair. Hazard-protected MS queue has direct evidence at
   `faabd2...`—40/40 traces, 12/12 mutants, isolated property controls, and
   identical 1,101,185-state local/Docker goldens—but remains static-ready
   until a genuine PlusCal model preserves its parameterized CAS and hazard
   publication boundaries.
   Dependency-sensitive leaderless commit now has final direct evidence at
   `282064...`—42/42 traces, 13/13 mutants, isolated property controls, and
   identical local/Docker goldens—but remains static-ready because a genuine
   PlusCal model preserving its exact fast/slow merge and recovery action
   boundaries is still missing. Snapshot-conflict is frozen at `e68199...`
   after 43/43 traces, 12/12 mutant kills, and a repaired stale PlusCal
   commit-decision race. ABD is frozen at
   `48974c...` with 40/40 traces, 12/12 mutant kills, evaluator-API validation,
   and exact 1,166,958-state direct/PlusCal parity locally and in pinned
   networkless Docker. Two-turnstile barrier is frozen at `35f752...`, and
   ring-credit termination's previously missing genuine PlusCal package
   passes all ten gates at task digest `6560b5...`.
4. Migrate frozen task evidence to the rebuilt evaluator image and publish the
   same immutable image through a remote registry before public release.
5. Continue public and scored construction in parallel, running the complete
   three-seed frontier schedule as soon as a stable 30-task private pilot
   exists. Use semantic successes and evaluator defects to adjust subsequent
   task composition, never to discard a valid task merely because one model
   solved it.

## Incremental repository policy

Every standalone task, evaluator improvement, evidence audit, or calibration
result is committed and pushed immediately after validation. Commits are
created with signing disabled, for example:

```sh
git -c commit.gpgsign=false commit -m "<milestone>"
git push origin main
```

Generated scratch artifacts and evaluator work directories are not committed;
curated task evidence, reproducible generators, redacted baseline results,
papers permitted for archival, and documentation are committed.
