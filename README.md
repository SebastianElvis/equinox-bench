# TLA-AgentBench

TLA-AgentBench evaluates whether an offline coding agent can translate a
self-contained natural-language description of a concurrent or distributed
protocol into a behaviorally faithful TLA+ or PlusCal specification.

The evaluator deliberately does **not** use source similarity or an LLM judge.
Private checks establish reachability, exclude distinguishing bad behaviors,
verify hidden safety and liveness properties, and exercise parameter
robustness. Every scored oracle must now preserve an executable upstream
TLA+/PlusCal transition system; curator-authored protocol transitions are
prohibited. Private tasks may additionally run bounded
temporal refinement against a frozen oracle when TLC can express the required
state mapping. Oracle-only auxiliary state is never forced onto candidates;
those tasks use projected traces and hidden exhaustive checks instead. A task
passes only when all ten mandatory gates pass.

## Current implementation status

This repository contains the evaluator foundation, typed public/private
schemas, package security checks, a pinned TLA+ toolchain container,
hierarchical statistics, curator templates, and allocation registries. After
a file-level provenance audit, 50 hand-written or independently transcribed
families were retired. Six mechanically upstream-derived packages remain:
three development and three private tasks. The next milestone is a
breadth-first import of 150 upstream artifacts at the fixed 90/60 domain and
category quotas, followed immediately by frontier evaluation.

The authoritative strategy is in
[`docs/ARTIFACT-FIRST-DATASET.md`](docs/ARTIFACT-FIRST-DATASET.md), and the
retirement evidence is in
[`docs/HAND-AUTHORED-ORACLE-AUDIT.md`](docs/HAND-AUTHORED-ORACLE-AUDIT.md).

### Retired historical pilot record

The prose below records the former hand-authored pilot and is retained only as
development history; the described task packages are not benchmark members.
The former private pilot covered crash-recovery quorum
reconfiguration, protected-pointer reclamation, asynchronous ring termination
detection, term-based replicated-log recovery, authenticated Byzantine
threshold relay, a multi-producer multicast sequence ring, a reusable
two-turnstile barrier, backup-manager two-phase commit, recoverable atomic
commit with backup coordination, and Peterson-style exclusion over TSO store
buffers, a Michael-Scott queue composed with generation-tagged hazard-pointer
reclamation, and an unordered-channel distributed-snapshot variant with frozen
sequence-prefix cuts, plus an abortable MCS-style queue lock with split
neighbor repair, and an ABD-style crash-recovery majority register whose reads
repair a quorum before returning, plus phased bidirectional ring election with
exponentially expanding probes and asynchronous reply routing, and a
drift-bounded quorum lease with crash-persistent fencing.
The newest pilot adds incarnation-fenced crash recovery to Dijkstra–Scholten
diffusing-computation termination, preserving parent and debt obligations
across restart while rejecting stale acknowledgements.
The concurrent side now also includes neutralized epoch reclamation with
paired recovery incarnations and a two-advance reclamation delay.
The newest concurrent pilot adds the Chase–Lev dynamic circular work-stealing
deque, including split bottom publication, saved-index last-item races,
wrapped growth copying, and concurrent thief reservations.
The newest distributed pilot adds replicated checkpoint coordination across
leader failover, durable-log catch-up, crash/recovery, partitions, lease
timeouts, and durable completion evidence.
Pilot 21 adds a Dynamo-style lossy hinted-handoff register with sloppy
quorums counted by actual holder, vector-clock sibling preservation,
crash-persistent stores and hints, acknowledgement-dependent handoff cleanup,
stale-epoch rejection, read repair, and stable-period liveness.
Pilot 22 adds a native-x86/TSO Chase–Lev variant with FIFO store buffers,
slot-before-bottom publication, the sole required owner-pop fence, ordered
thief loads, stale-snapshot races, and fair buffer draining.
Pilot 23 adds version-tagged logless membership reconfiguration composed with
replicated-log election and commitment, including all-pairs quorum overlap,
stale configuration rejection, divergent-log rollback, leader completeness,
and durable crash recovery.
Pilot 24 adds dependency-sensitive leaderless commitment from the executable
Apache-2.0 EPaxos artifact, including matching-attribute fast quorums,
dependency/sequence reconciliation, majority accept fallback, bounded
prepare recovery, unavailable replicas, and decision-dissemination fairness.
Pilot 25 adds the MIT-licensed TLA+ Examples resource allocator as a
message-split concurrent scheduling task: atomic priority permutations,
resource-sensitive out-of-order grants, partial allocation and return,
client/channel/allocator conservation, and the source refinement's exact weak
fairness obligations.
Pilot 26 adds the PPoPP 2016 wait-free fetch-and-add queue as a bounded
fast/slow-path helping task, including permanent skipped cells, bounded
patience, request publication and ownership, helper installation and
completion, empty-result evidence, FIFO settlement, and progress fairness.
Pilot 29 adds the PODC 2017 snapshot-isolation key-value artifact as a
concurrent transaction task: atomic snapshots, staged writes,
first-committer-wins write conflicts, stale-snapshot reads, disjoint-writer
commit, and the deliberately non-serializable write-skew behavior.
Pilot 28 adds the SOSP 2021 Basil artifact as a bounded Byzantine transaction
task, combining asymmetric fast/slow thresholds, durable decision logging,
client-driven recovery, transaction-local fallback views, reconciliation, and
certificate writeback.
Pilot 27 adds the PODC 2019 HotStuff certified-tree safety core: explicit
quorum families, correct/Byzantine vote asymmetry, monotone vote rounds,
grandparent lock movement, two-link commitment, and branch comparability.
Pilot 30 adds the SOSP 2013 Naiad clock protocol as ordered-delta distributed
progress tracking: local occupancy changes, positive-before-negative
broadcast, reliable FIFO update channels, delayed receiver estimates, exact
in-transit accounting, vacancy safety, and fair draining.
Public-set construction now includes audited single-decree Paxos, MultiPaxos
replicated-log, Fast Paxos, Flexible Paxos, Disk Paxos, and Raft tasks with
equivalent direct-TLA+ and PlusCal goldens. Flexible Paxos explicitly permits
internally disjoint phase-one and phase-two quorum families while requiring
only cross-phase intersection. Disk Paxos adds persistent shared-disk blocks,
volatile process recovery, per-disk write-before-read ordering, and historical
agreement after output-erasing crashes. It has 47 projected traces, 14 killed
mutants, four fairness cases, and pinned paper, artifact, and license
references.
Fast Paxos now exposes exact ballot, vote, promise, and recovery-request
record aliases and executes candidate-authored safety and liveness
diagnostics. Its refrozen direct TLA+ and genuine PlusCal submissions pass all
ten gates in the pinned networkless evaluator at digest
`sha256:09517c1693d33c96580037da63410426917ba5f73dca238982afac90bb6476b8`,
with 48 traces, 12/12 mutant kills, eight fairness cases, and 33,323 states per
official submission.
Single-decree Paxos now exposes exact ballot, nullable-value, promise,
proposal, and accepted-vote record aliases and evaluates candidate-authored
safety and liveness. Its direct TLA+ and genuine PlusCal submissions pass all
ten gates in the pinned networkless evaluator at digest
`sha256:3f8e3c83f3adb08821d1631256459abf14271948f0f63bfc38911f39b173fb1b`,
with 44 traces, 12/12 mutant kills, eight fairness cases, and 86,793 states per
official submission.
Flexible Paxos now exposes exact ballot, nullable-ballot/value, promise,
request, and vote-record aliases while preserving its defining cross-phase
intersection rule. Direct TLA+ and genuine PlusCal pass all ten gates in the
pinned networkless evaluator at digest
`sha256:e92f613e43ba7003460a23373d424851458dee529f62f7dd0075e49e0ea46f66`,
with 48 traces, 13/13 mutant kills, six fairness cases, and semantic candidate
property counterfactuals.
Raft adds persistent election and log state, delayed unordered RPCs,
up-to-date voting, conflict truncation, current-term commitment, and
state-machine application. Its direct and genuine PlusCal goldens pass all ten
gates in networkless Docker at digest
`sha256:c8bda25b4c34cd19155906fe028550bb16d0e39e0a80b93aed6b3d2afa3b8420`,
with 53 validated traces, 12 killed non-equivalent mutants, five fairness
counterfactuals, and independent candidate Safety/Liveness checks.
Multi-Paxos now publishes an exact multi-slot contract and checks candidate
Safety/Liveness independently. Direct and genuine PlusCal pass all ten pinned
Docker gates at digest
`sha256:28b38689beb205b96a91e8ad28c8cb1660bfb3e86038defeb2e59ef2f2ac5216`,
with 47 validated traces, 12/12 mutants, and nine fairness cases.
FIFO readers-writers is now a complete artifact-backed task rather than a
prompt-only fixture. It has 44 validated traces, 12/12 mutants, four fairness
cases, isolated property counterfactuals, and byte-stable genuine PlusCal;
both modes pass all pinned Docker gates at digest
`sha256:a18d33e7148aead6fb5dbd22b95a6a6ae0b5c0fa3134edcd5944b1604036bd59`.
Byzantine Paxos adds malicious leader and acceptor equivocation,
good-intersecting Byzantine quorums, weak-quorum carry-over evidence, and
locally known sent promises. Its public API now fixes the exact relay and
seven-field message record schemas and quoted tags. It is deliberately
safety-only; direct and genuine PlusCal goldens pass all ten gates in
networkless Docker across three distinct scopes, with 40 validated traces and
14 freshly machine-distinguished mutants.
The public Byzantine Broadcast task adds a correct-or-faulty designated
transmitter, authenticated distinct-sender evidence, selective Byzantine
equivocation, separate relay/delivery thresholds, and conditional
correct-action progress. Direct and genuine PlusCal goldens match exactly
across every scope and pass all ten gates, with 40 validated traces and 12
killed mutants.
The single-candidate Bracha–Toueg Byzantine broadcast projection adds the
ECHO/READY protocol's rounded strict-majority, `T+1`, and `2T+1` thresholds,
selective Byzantine delivery, and separate validity and relay obligations.
It explicitly excludes cross-value agreement and randomized or multi-value
consensus. Its direct and genuine PlusCal goldens pass all ten gates in
networkless Docker, with 43 validated traces, 14 killed mutants, and
nontrivial four-node progress scenarios.
The Bosco development task models its authenticated VOTE front end, including
distinct responder identities under Byzantine equivocation, two close strict
thresholds, fast-path priority, and estimate handoff to an abstract underlying
consensus protocol. It follows the paper for the even-split fallback case
omitted by the official artifact and does not claim end-to-end deterministic
asynchronous termination. Its exact public record schema, direct TLA+ oracle,
and genuine PlusCal implementation pass all ten gates with 42 traces, 14
killed mutants, and seven fairness counterfactuals.
The Transaction Commit development task reconstructs the operational,
safety-only `TwoPhase.tla` protocol while retaining `TCommit.tla` as its
abstract refinement contract. It distinguishes sent from manager-processed
Prepared messages, publishes the exact heterogeneous message-record schema,
and explicitly excludes crash recovery and invented progress. Direct TLA+ and
genuine PlusCal pass all ten networkless-Docker gates with identical one-,
two-, and three-resource-manager projections, 40 distinct traces, 14 killed
mutants, and focused rejection of false or unjustified candidate liveness
properties.
The Chang–Roberts development task adds asynchronous election on a reliable
unidirectional ring, explicitly following the pinned artifact's
minimum-identifier order dual while documenting the paper's maximum-ID
presentation. Its exact observable API and public identifier operator pass
contract linting; direct TLA+ and genuine PlusCal pass all ten gates with 40
traces, 14 freshly rescored mutants, four fairness cases, and focused
candidate-liveness counterfactuals.
The transferable-token mutual-exclusion fixture now publishes its exact
three-state control type and evaluates candidate-authored safety and liveness
operators. It is explicitly a complete-graph token-transfer abstraction—not a
faithful fixed-successor token ring—and cites ring algorithms only as lineage
context. Direct TLA+ and genuine PlusCal pass all ten gates at digest
`sha256:712faea5c408d900129413610b746f71e3d7f91cb84749c7cd3fdac5ecf1feed`,
with 40 validated traces, 14/14 distinguished mutants, and four fairness
cases.
The independent worker-cycle development anchor now fixes its exact
three-value control-state representation and checks both candidate-authored
properties. Direct TLA+ and genuinely translated PlusCal pass all ten gates in
the pinned networkless evaluator at digest
`sha256:bff1c3c9e22b24c2b3773b2bd984aeff54580e175aa8b6ce8ca02e8685d23830`,
with 40 validated traces, 14/14 mutant kills, and four fairness cases. It is
explicitly expert-designed calibration material rather than a paper-derived
protocol.
The private snapshot-based hazard-reclamation task now publishes its exact
control and nullable-node types and models the read–publish–validate and
snapshot-scan structure from the hazard-pointer lineage. Direct TLA+ and
genuine PlusCal pass all ten gates in the pinned networkless evaluator at
digest
`sha256:7429bebe3d9dd1d749589447d4d819d2636e49d9bd56294aba0d0705eca5b5f4`,
with 40 traces, 12/12 mutant kills, four fairness cases, and focused
candidate-property counterfactuals.
The paper-informed quorum-reconfiguration task composes old-membership
recovery, value carry, new-membership certification, crash persistence, and
atomic epoch activation. Its exact public phase contract, direct TLA+ oracle,
and genuine PlusCal implementation pass all ten gates in the pinned
networkless evaluator at digest
`sha256:d09eaf366fdb5765ad18695eac072b2a8af9540d1650f058c74a9efbe2b44455`,
with 40 traces, 12/12 mutant kills, five fairness cases, and 187,307 states per
official submission.
The artifact-derived term-and-log recovery task preserves Raft’s persistent
term, vote, and log state while making volatile recovery reset, election
freshness, prefix repair, current-term commit, and conditional progress
independently testable. Its exact public record/control contract, direct TLA+
oracle, and genuine PlusCal model pass all ten gates in the pinned networkless
evaluator at digest
`sha256:857be05b71a1d92b925ba15c250aab3b7579cf3cae978a8be5b4531216d4a427`,
with 40 traces, 12/12 mutant kills, four fairness cases, and 335,690 states per
official submission.
The expert weak-memory task composes Peterson-style exclusion with explicit
FIFO x86-TSO store buffers, a drained full fence, saved loads, buffered
release, and strong flush fairness. Its exact phase and write-record contract,
direct TLA+ oracle, and genuine PlusCal model pass all ten gates in the pinned
networkless evaluator at digest
`sha256:dca6c571a7aa307f51b79d084e2172081eeae22a7c199ebb014452b67df4fdc4`,
with 40 traces, 12/12 mutant kills, four fairness cases, and 17,141 states per
official submission.
The audited backup-manager two-phase-commit task preserves the official
artifact’s asymmetric recovery evidence while neutralizing public names. Its
exact worker/manager state contract, direct TLA+ oracle, and genuine PlusCal
model pass all ten gates in the pinned networkless evaluator at digest
`sha256:5029c5c968e1a1371112cc71e6c29a1341be1afb2099196d6647c11f11be6a6d`,
with 40 traces, 12/12 mutant kills, four fairness cases, and 1,242 states per
official submission.
Scored-set construction now includes an audited expert Wait-Free Eras memory
reclamation task from PPoPP 2020. It has 40 machine-audited traces, 13 killed
mutants, five fairness cases, matching local/networkless-Docker all-gate
scores, and a focused 12.5-million-state check of distinct indexed protection
slots.
The next audited scored task derives a safety-only versioned range map from
EEMARQ (OPODIS 2022). It combines successor-copy trimming, immutable prior
history, helped timestamps, range-snapshot traversal, VBR address-reuse
validation, and source-defined rollback checkpoints. Its exact nine-alias,
35-variable contract, 44 traces, and 14 semantic mutants are fully validated;
all 19 required actions are reachable. Direct TLA+ and genuine PlusCal pass
all ten gates in the pinned networkless evaluator at digest
`sha256:19f4d04dff10a1a0654ad301ba11fabe8737ac8857ab19e3eeda0ab3daff83dc`.
The task deliberately makes no universal completion claim because the source
documents a repeated-rollback starvation case.
Scored-set construction also includes a Hyaline-S task from PLDI 2021. It
composes shared entry handles, batch reference debt, publication-time
snapshots, per-held-batch era protection, evidence-based stalled-slot
avoidance, and directory growth. Its honestly refrozen `ca20e9...` package
passes 40/40 traces, kills 14/14 mutants, and passes all ten direct and genuine
PlusCal gates locally and in pinned networkless Docker. Fresh seed-1 Fable and
Sol attempts both fail the official token limit; Sol also passes only 4/10
semantic gate families under an independently reproduced score.
Scored task 5 derives a bounded asynchronous Byzantine binary-agreement model
from the DISC 2022 Red Belly verification. It composes distinct-sender
rebroadcast and delivery thresholds, Byzantine equivocation, round-local
auxiliary sets, parity-guided estimates, immutable first decisions, and the
source's parity-good fairness boundary. Its exact public contract, direct TLA+
oracle, and genuine PlusCal implementation pass all ten networkless-Docker
gates at frozen digest
`sha256:6cff414a3d6bea5c9f0a5dbb98e4a72d7f4de6815c60a73659a98eb5ca71aae5`,
with 48 validated traces and 14/14 machine-distinguished mutants.

## Quick start

```sh
uv sync --extra dev
./scripts/fetch-tools
uv run tlabench validate-task tasks/dev/chang-roberts-election --private
uv run tlabench lint-contract tasks/dev/chang-roberts-election
uv run tlabench validate-submission \
  tasks/dev/chang-roberts-election \
  examples/submissions/chang-roberts-election/direct
uv run tlabench score \
  tasks/dev/chang-roberts-election \
  examples/submissions/chang-roberts-election/direct
uv run pytest
```

`scripts/fetch-tools` downloads TLA+ Tools 1.7.4 and verifies its SHA-256 digest.
Set `TLAPLUS_JAR` to use another local copy of that pinned artifact.
The currently frozen evaluator image, source commit, toolchain hashes, and
reproduction command are recorded in
[`docs/EVALUATOR-IMAGE.md`](docs/EVALUATOR-IMAGE.md).

## Repository layout

- `src/tla_agent_bench`: schemas, validation, tool runner, scorer, and statistics
- `tasks/dev`: publishable task packages and executable fixtures
- `registry`: source, dev-task, and private-task allocation records
- `curation/templates`: fact-sheet and oracle-review templates
- `examples/submissions`: test submissions
- `schemas`: generated JSON Schemas for every data contract
- `docker`: network-disabled evaluator image definition
- `docs`: scoring, security, curation, and dataset documentation

## Trust boundary

The independent Python evaluator can run locally, but untrusted submissions
must be executed in the provided container sandbox with networking disabled.
Private checks must never be mounted into an agent-generation container and
public results must redact TLC traces and evaluator module names.

Harness and newly authored oracle code are Apache-2.0. Newly authored prompts
and dataset documentation are CC BY 4.0. Imported artifacts retain their
original licenses.
