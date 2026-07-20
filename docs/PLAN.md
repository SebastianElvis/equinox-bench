# TLA-AgentBench: research and implementation plan

**Document status:** living design specification

**Last updated:** 2026-07-21

**Repository:** private, incremental development on `main`

**Benchmark scope:** natural language to executable TLA+/PlusCal for concurrent
and distributed protocols

## 1. Overview

TLA-AgentBench evaluates whether an offline coding agent can reconstruct the
behavior of a concurrent or distributed protocol from a self-contained natural
language description. The required output is an executable TLA+ or PlusCal
specification with a fixed observable interface. Correctness is determined by
behavioral conformance to a private oracle, not by textual similarity, parser
acceptance, candidate-authored properties, or an LLM judge.

The planned release contains:

- 30 fully public development tasks;
- 150 private scored tasks derived exclusively from executable upstream
  TLA+/PlusCal artifacts;
- a 60% distributed / 40% shared-memory-concurrency scored-set split;
- at least 60 liveness/fairness tasks, 45 assumption-sensitive tasks, and 60
  multi-phase or composed-protocol tasks;
- three independent pass@1 runs per task as the official measurement;
- pass@3 and gate-level diagnostics as secondary measurements.

The release calibration target is deliberately demanding:

\[
\operatorname{Score}(\text{GPT-5.6 Sol}) < 0.40
\quad\land\quad
\operatorname{Score}(\text{Claude Fable 5}) < 0.40,
\]

while at least 10% of designated anchor tasks remain solvable. The inequality
is a release acceptance condition, not a fact established by the current
partial pilot. Operationally, each named frontier system must pass at least
10% of anchor tasks over the same three-seed schedule; otherwise the benchmark
may be measuring general infeasibility rather than discriminating difficulty.

## 2. Problem statement

### 2.1 Task model

Let a benchmark task be

\[
t = (P_t, I_t, K_t, \mathcal{C}_t, O_t, W_t, M_t),
\]

where:

- \(P_t\) is a structured natural-language protocol description;
- \(I_t\) is the required observable interface;
- \(K_t\) is the constant signature and its finite-domain assumptions;
- \(\mathcal{C}_t = \{c_s,c_m,c_e\}\) is the small, medium, and edge
  configuration family;
- \(O_t\) is the private executable oracle transition system;
- \(W_t = (W_t^+,W_t^-)\) is the positive and negative projected-trace corpus;
- \(M_t\) is a set of non-equivalent protocol mutants with machine-generated
  distinguishing witnesses.

The interface \(I_t = (V_t,A_t,R_t)\) declares observable variables \(V_t\),
parameterized actions \(A_t\), and required operators \(R_t\). At minimum,

\[
\{\texttt{Init},\texttt{Next},\texttt{Spec},\texttt{TypeOK},
  \texttt{Safety}\} \subseteq R_t,
\]

with `Liveness` required when the task has a temporal obligation.

An agent submission \(S\) may introduce arbitrary auxiliary state and helper
operators, but it must preserve \(I_t\). Direct TLA+ and PlusCal submissions
are both permitted. PlusCal is translated with the pinned translator, and the
generated TLA+ transition system is scored.

### 2.2 Behavioral conformance

For finite configuration \(c\), let \(L_c(X)\) denote the language of labelled
finite prefixes

\[
\rho = s_0,\ell_1,s_1,\ldots,\ell_n,s_n
\]

of transition system \(X\). Each \(\ell_i\) is a required observable action
invocation `(name, arguments)` or an internal label. Let

\[
\pi_t(\rho)
\]

project every state onto \(V_t\), retain required action names and arguments,
and erase internal state-preserving steps. Auxiliary state is existential:
two models may be equivalent even when their internal representations differ,
but a helper action cannot silently replace the required action label for an
observable transition.

The bounded safety conformance objective is projected trace-language equality:

\[
\pi_t(L_c(S)) = \pi_t(L_c(O_t))
\quad \text{for every required configuration } c.
\]

The evaluator approximates this equality in both directions. The repository's
historical gate names are retained for result-schema compatibility, but are
opposite to common refinement terminology:

1. **oracle inclusion** (legacy `under-specification` gate)
   \[
   \pi_t(L_c(O_t)) \subseteq \pi_t(L_c(S));
   \]
   this detects candidates that omit intended behavior and are therefore
   over-constrained;
2. **candidate inclusion** (legacy `over-specification` gate)
   \[
   \pi_t(L_c(S)) \subseteq \pi_t(L_c(O_t)).
   \]
   this detects candidates that admit unintended behavior and are therefore
   under-constrained.

The first direction is tested with curated projected positive witnesses and,
only when candidate/oracle representation permits sound reverse refinement,
bounded exhaustive oracle traces. Candidates with auxiliary state do not
receive a false claim of exhaustive existential hiding. The second direction
is tested with negative and mutant-derived witnesses, exhaustive projected
traces where feasible, and fixed-seed medium simulation. Retained mutants
validate that the evaluator is discriminating; they are not themselves tests
of an arbitrary candidate. Neither inclusion direction alone is sufficient.

For temporal tasks, let \(\Phi_t\) be the hidden temporal contract and \(F_t\)
the stated fairness assumptions. The submission must satisfy

\[
S \models_{F_t} \Phi_t
\]

and must also preserve designated counterexamples when fairness, delivery, or
fault assumptions are removed. This prevents both omitted fairness and
unjustifiably strong fairness from passing silently.

### 2.3 Pass criterion and benchmark score

Let \(G(t,S)\) be the conjunction of all applicable mandatory gates:

\[
G(t,S) =
G_{\mathrm{package}}(t,S) \land
G_{\mathrm{execution}}(t,S) \land
G_{\mathrm{nonvacuity}}(t,S) \land
G_{\mathrm{positive}}(t,S) \land
G_{\mathrm{negative}}(t,S) \land
G_{\mathrm{oracle\ inclusion}}(t,S) \land
G_{\mathrm{candidate\ inclusion}}(t,S) \land
G_{\mathrm{safety}}(t,S) \land
G_{\mathrm{liveness}}(t,S) \land
G_{\mathrm{robustness}}(t,S).
\]

A task pass is binary:

\[
\operatorname{pass}(t,S)=
\begin{cases}
1 & \text{if } G(t,S) \text{ holds},\\
0 & \text{otherwise}.
\end{cases}
\]

For model \(m\), task set \(T\), and the published three-seed schedule
\(\Sigma=\{1,2,3\}\), the primary score is

\[
\operatorname{Score}(m,T)=
\frac{1}{|T|}\sum_{t\in T}
\frac{1}{3}\sum_{\sigma\in\Sigma}
\operatorname{pass}(t,S_{m,t,\sigma}).
\]

Provider-capacity and transport failures are ineligible and rerun in the same
seed slot. Budget termination, malformed output, and semantic failure are
eligible zeros. Confidence intervals use a hierarchical bootstrap over
algorithm lineage and run seed, not a naive per-task binomial interval.

### 2.4 Research questions

- **RQ1 — Formalization:** Can frontier coding agents reconstruct behaviorally
  faithful state-machine specifications from precise protocol prose?
- **RQ2 — Failure modes:** How often do failures arise from syntax, vacuity,
  missing behavior, extra behavior, safety, liveness, fairness, or robustness?
- **RQ3 — Domain:** Do distributed protocols and shared-memory concurrency
  exhibit different formalization failure profiles?
- **RQ4 — Representation:** On a predeclared stratified paired subset, does
  forcing direct TLA+ versus PlusCal change success when model, prompt, budget,
  and observable API are held fixed?
- **RQ5 — Verification tools:** In a matched tool-ablation study, does access
  to SANY, TLC, documentation, and iterative tool use improve semantic
  correctness rather than only build rate?
- **RQ6 — Difficulty:** Can a source-grounded benchmark keep both named
  frontier systems below 40% without relying on ambiguity or evaluator defects?

### 2.5 Scope and non-goals

The benchmark measures NL-to-state-machine formalization. It does not measure
source-code recovery, theorem proving, proof synthesis, probabilistic
performance, or textual imitation of a reference module. Prompts must be
precise enough that uncontrolled ambiguity is a dataset defect. V1 excludes
tasks whose essential correctness depends on unsupported unbounded real time
or probability.

## 3. Benchmark design

### 3.1 Dataset allocation

| Area | Private tasks |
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
| **Total** | **150** |

The scored set must contain 90 distributed and 60 concurrent tasks. Difficulty
bands are 15 anchor, 45 medium, 60 hard, and 30 expert tasks.

### 3.2 Provenance policy

All 150 scored oracles must be upstream-authored executable TLA+/PlusCal
artifacts. Benchmark curators may package, mechanically alpha-rename, generate
finite configurations, and add source-derived properties, but may not write,
complete, repair, or semantically modify protocol transitions.

Multiple tasks from one repository are permitted only when they correspond to
different operational algorithms or semantic versions already present
upstream. A historical bug/fix pair, protocol version, refinement level, or
upstream fault/configuration mode may define separate tasks when its transition
semantics materially differ. Curator-invented variants are prohibited.

Priority sources include PODC, DISC, OPODIS, SOSP, OSDI, NSDI, VLDB, PPoPP,
PLDI, CAV, and TACAS artifacts, industrial repositories, and licensed project
histories. The official TLA+ Examples corpus supplies public and anchor
breadth; obscure industrial artifacts supply much of the private set. The
measured source pool is maintained in
[`ARTIFACT-FIRST-DATASET.md`](ARTIFACT-FIRST-DATASET.md).

### 3.3 Candidate selection

Every candidate is scored from 0 to 3 on:

1. operational completeness;
2. semantic richness;
3. bounded modelability;
4. oracle evidence;
5. contamination resistance.

Admission requires at least 12/15. A candidate is rejected if it lacks an
operational algorithm, has unclear redistribution rights, cannot be finitely
abstracted without changing essential behavior, requires unsupported
probability/realtime semantics, or cannot exhaust the small configuration
within two minutes.

Every source record must contain a DOI or stable URL, venue, year, artifact
URL when available, license, lineage, model assumptions, claimed properties,
and public-TLA exposure. Every task must contain a short `RATIONALE.md`
describing:

- what the protocol or concurrency problem is;
- why it was selected;
- which behaviors make it discriminating;
- what was preserved and abstracted;
- redistribution and contamination considerations;
- at least one direct source link under `References`.

### 3.4 Ingestion and review protocol

1. Pin the upstream commit, root module, dependency closure, configuration,
   documentation, and redistribution terms.
2. Reproduce upstream parser/model-checker evidence without modifying the
   transition relation.
3. Record hashes for every upstream file and allowed mechanical transform.
4. Freeze the packaged oracle before a different curator writes the prompt
   from upstream prose.
5. The prompt uses the fixed sections `Model`, `State`, `Communication`,
   `Transitions`, `Faults`, `Fairness`, `Properties`,
   `Observable Interface`, and `Deliverables`.
6. Protocol names, citations, titles, and distinctive identifiers are removed
   from private prompts.
7. A lexical audit compares delivered prompt text with paper text and public
   formal-specification corpora.
8. Expert B checks source fidelity and Expert C adjudicates disagreements.
9. At least 20% of tasks receive blind expert reconstruction; at least 90% of
   the audited sample must pass all gates.

Mathematical notation is permitted in prompts. TLA+ fragments and
source-identifying pseudocode are not.

### 3.5 Public task package

Each task manifest declares:

- immutable task, split, lineage, prompt-version, and provenance identifiers;
- constants and exact finite-domain assumptions;
- three configurations: small exhaustive, medium exhaustive, and edge case;
- required observable variables with types;
- required parameterized actions and signatures;
- required operators;
- allowed auxiliary modules;
- per-stage time and state-space bounds.

An agent submits:

- `Solution.tla`, module name `Solution`;
- `Solution.cfg` and optional liveness configurations;
- optional local helper modules;
- `submission.json` declaring entry module, mode, configurations, and files.

### 3.6 Private oracle package

Every private task contains:

- an expert oracle and three validated configurations;
- a projected state/action schema;
- at least 20 intended positive traces covering every phase and action;
- at least 20 negative distinguishing traces;
- at least 12 non-equivalent retained mutants;
- hidden safety predicates and liveness configurations;
- at least four fair/unfair lasso cases for temporal tasks;
- expected action coverage, time, and state-space bounds.

Every retained mutant must have a machine-generated distinguishing witness.
Mutation families include dropped guards, wrong quorum thresholds, stale
epochs, duplicate/reordered messages, missing acknowledgements, invalid
action splitting, omitted recovery state, reclamation errors, reordered memory
operations, and weakened fairness.

## 4. Semantic evaluation

### 4.1 Mandatory gates

1. **Package/build:** safe layout, declared files, PlusCal translation when
   selected, SANY parse, and module loading.
2. **Execution:** all three configurations start and finish within limits.
3. **Non-vacuity:** satisfiable `Init`, reachable non-stuttering `Next`, every
   required action reachable, and task-specific phase/antecedent coverage.
4. **Positive inclusion:** every hidden intended trace is admitted,
   existentially allowing auxiliary state.
5. **Negative exclusion:** every hidden near-miss and mutant trace is rejected.
6. **Oracle inclusion** (legacy `under-specification` label): the candidate
   accepts the oracle's bounded trace basis.
7. **Candidate inclusion** (legacy `over-specification` label):
   candidate-projected traces replay against the oracle; no invalid trace
   survives exhaustive-small or fixed-seed-medium exploration.
8. **Safety:** hidden invariants hold under all correct configurations.
9. **Liveness/fairness:** hidden temporal properties hold under stated
   fairness and fail in designated unfair/faulty variants.
10. **Robustness:** participant permutations, constants, and allowed finite
    scope changes preserve the expected verdict.

Candidate-authored `Safety` and `Liveness` are parsed and reported as
property-quality diagnostics; hidden properties alone are authoritative for
the mandatory safety and liveness verdicts. A semantically wrong model cannot
pass by defining either operator as `TRUE`. Before release, implementation
checks that are currently co-located with mandatory gate families must report
candidate-property quality separately from hidden semantic correctness.

### 4.2 Diagnostics

The evaluator reports syntax, execution, action coverage, positive recall,
negative rejection, mutant kill rate, safety, liveness, robustness, tokens,
tool calls, wall time, and TLC states explored. No BLEU, edit distance,
reference-spec exact match, or LLM-judge score contributes to correctness.

Required breakdowns are distributed/concurrent, safety/liveness,
upstream project and artifact maturity, difficulty, PlusCal/direct TLA+, and
weak-memory/non-weak-memory.

## 5. Agent execution protocol

Official runs use:

- 45 minutes wall time;
- 250,000 tokens;
- 100 tool calls;
- 8 CPUs and 16 GiB RAM;
- local TLA+ documentation, SANY, TLC, and PlusCal translator;
- no network access.

The runner creates an anonymous workspace outside the repository. The model
process is denied repository access. TLA+ tools execute through a brokered,
network-disabled container. A preflight resource attestation fails closed if
the Docker daemon exposes fewer than 8 CPUs or 16 GiB.

Claude usage is enforced between invocations. Codex usage is authoritative at
its terminal event and is therefore enforced post hoc. Runs that exceed either
accounting limit remain eligible failures.

Official baseline systems:

- Claude Code with Claude Fable 5;
- Codex CLI with GPT-5.6 Sol;
- one strong open-weight coding model;
- a one-shot no-tools baseline;
- a verifier-enabled generic agent.

RQ4 uses a predeclared domain- and difficulty-stratified subset with paired
forced-mode runs. RQ5 uses matched runs of the same model and prompt with tool
access enabled or disabled. Uncontrolled self-selection of TLA+ versus PlusCal
and unmatched baseline comparisons are reported descriptively, not interpreted
causally.

## 6. Implementation architecture

### 6.1 Core Python package

The Python 3.12 package provides typed models for `TaskSpec`,
`ObservableInterface`, `SubmissionManifest`, `GateResult`, and `TaskResult`.
Required CLIs are:

- `validate-task`;
- `validate-submission`;
- `lint-contract`;
- `audit-evaluator-api`;
- `audit-traces`;
- `record-mutant-audit`;
- `score`;
- `run-agent`;
- `summarize-agent-runs`;
- registry and source validators.

### 6.2 Evaluator

The evaluator must:

- generate private wrappers from the observable API;
- translate PlusCal with a pinned TLA+ Tools version;
- enumerate and replay projected traces;
- parse action coverage;
- run hidden safety and temporal checks;
- score retained mutants;
- execute deterministic simulation;
- redact private identifiers, traces, mutants, and counterexample states.

Apalache may cross-check a supported subset but is never the sole scorer.

### 6.3 Reproducible environment

The evaluator image uses Java 21 or a documented compatible runtime and stable
TLA+ Tools. Every official result records the image digest, CLI/model version,
sandbox profile, run seed, resource attestation, token accounting mode, and
submission digest.

### 6.4 Isolation and security

Tests must cover timeouts, memory exhaustion, fork bombs, path traversal,
undeclared modules, malformed manifests, module-name collisions, network
access, and attempts to read private files. The leaderboard/API returns only
redacted gate summaries.

## 7. Progress ledger

This ledger distinguishes implemented, machine-validated, and release-complete
work. A checked box means the stated evidence exists; it does not imply that
the entire benchmark is finished.

### 7.1 Repository and governance

- [x] Private GitHub repository created and pushed on `main`.
- [x] Unsigned incremental commit policy established.
- [x] Apache-2.0 benchmark code and CC BY 4.0 prompt/document policy defined.
- [x] Source registry, curator guide, scoring guide, baseline protocol, and
  related-work archive created.
- [x] Every validated task requires a what/why rationale and direct reference.
- [ ] Human Expert B/C sign-off process completed across the scored set.
- [ ] Blind reconstruction completed on at least 20% of scored tasks.

### 7.2 Harness

- [x] Typed task, submission, gate, and result models.
- [x] Public/private task validation.
- [x] Observable-contract linting.
- [x] Ten mandatory gate families.
- [x] Direct TLA+ and genuine PlusCal support.
- [x] Trace replay and mutation-audit tooling.
- [x] Private evaluator API isolation audit.
- [x] Opaque Inspect delivery IDs and prompt/provenance redaction.
- [x] Supervised Claude Code and Codex CLI runners.
- [x] Network-disabled Docker scoring.
- [x] Fail-closed 8-CPU/16-GiB resource attestation.
- [x] Historical unattested baselines excluded by the summarizer.
- [x] Evaluator image pinned locally as
  `sha256:40032db6f50d4eaa0b79c8ca6a66567e156347a965da623dde33341d88bcd8d0`
  after the 2026-07-20 diagnostic-evaluator rebuild.
- [x] Artifact smoke evaluator verifies imported hashes, attests TLA+ Tools
  1.7.4, and runs SANY plus declared TLC configurations without conflating
  execution success with semantic correctness.
- [x] Candidate build/execution diagnostic reports `official_pass: null` and
  `semantic_score: null` until a task has authoritative conformance tests.
- [ ] Evaluator image published to a remote immutable registry.
- [ ] Clean-checkout end-to-end release rehearsal completed.

### 7.3 Dataset

- [x] Artifact-first policy adopted: benchmark authors do not write protocol
  transition systems.
- [x] Thirty-two explicitly hand-authored task families identified and
  retired.
- [x] File-level audit found and retired 18 additional hand-written
  transcriptions mislabeled as artifact-backed.
- [x] Six mechanical upstream derivations retained: three development and
  three private.
- [x] Byte-preserving breadth importer and artifact-only provenance validator
  implemented and regression-tested.
- [x] Fast import ledger contains 150 slots at 90 distributed / 60 concurrent
  with the exact category quotas in Section 3.1.
- [x] 153 breadth packages selected from pinned upstream artifacts:
  90 distributed and 63 concurrent. Every package has a short what/why
  rationale and immutable source identity.
- [x] The physical quota slate is full. Six provisional Alpha/Wildfire
  weak-memory scopes fill the prior gap, and three over-quota scheduling
  packages remain reserves: `153 - 3 = 150`, yielding the required scored
  allocation of 90 distributed and 60 concurrent tasks.
- [x] The exact 150-task scored selection and 24-task early-calibration
  shortlist are reproducibly frozen in
  [`registry/scored-slate.yaml`](../registry/scored-slate.yaml); its generator
  fails on any package, reserve, quota, domain, or license-label drift.
- [ ] Clear redistribution rights or replace the six Wildfire Challenge
  scopes. They are `license_pending_private_calibration_only`, are
  release-ineligible, and their handling label is not a grant of rights.
- [x] Pinned multi-repository dependencies added for 16 official Examples
  roots and 9 industrial roots; 21 quota-aligned packages were admitted.
- [ ] Do not redistribute seven MongoDB wrappers without the license
  confirmation recorded by the source audit.
- [ ] All 150 slots have a pinned source URL, commit, executable root,
  redistribution record, and short what/why rationale.
- [ ] All 150 breadth-pass packages parse and execute at least one bounded
  configuration.
- [ ] Full hidden semantic gates are completed after the first 150-task
  frontier calibration, prioritizing solved and high-risk strata.
- [x] Strict weak-memory audit rejected SC-only, generated, AI-attributed,
  and paper-only substitutes. The six count gaps are provisionally filled
  from exact TLA+ bytes in the 2000 Wildfire Challenge archive, while its
  missing redistribution license remains an explicit release blocker.
- [x] Deep archival weak-memory and persistent/recovery audits recorded the
  best source-release and license-clearance leads without inventing or
  misclassifying tasks.
- [x] All 153 selected packages have structured source-grounded NL prompts
  with exact observable interfaces and pinned provenance.
- [x] Prompt-readiness validation enforces the ten-section NL contract and
  rejects fenced code/TLA fragments; every committed package passes.
- [x] Semantic-readiness and contract-scaffolding inventories cover the exact
  150-task slate from committed Git blobs. Forty-five tasks currently have
  bounded contracts; 90 have an imported configuration but no contract, and
  15 still need a source-grounded finite environment.
- [x] The first automatic declared-surface gold batch validated nine permanent
  promotion candidates bidirectionally and classified one operator-override
  case as evaluator infrastructure rather than semantic failure.
- [x] The operator-override case was repaired and promoted, and the second
  automatic batch promoted four more bidirectional passes. Its four finite
  timeouts and two infrastructure failures remain diagnostic rather than
  being mislabeled as semantic failures.
- [x] The third automatic batch promoted seven additional bidirectional
  passes spanning four distributed and three concurrent tasks; one timeout
  and two operator-override infrastructure cases remain diagnostic.
- [x] The fourth automatic batch promoted two additional KAME concurrency
  roots. Three timeouts and five explicit operator-override cases remain
  diagnostic and are not counted as semantic failures.
- [x] The fifth automatic batch promoted four source-backed recovery and
  reclamation tasks. Two finite timeouts and four operator-binding
  infrastructure cases remain diagnostic rather than semantic failures.
- [x] An explicit fail-closed retry mode now audits root-level nullary
  self-assignments from imported checker files and preserves line-level
  evidence through contract promotion.
- [x] The final seven-task declared-surface batch promoted one additional
  Azure recovery task, recorded one timeout and five infrastructure cases,
  and exhausted the currently eligible automatic surface pool without
  recording any semantic mismatch.
- [x] Pinned-SANY export preflight extended automatic probing to roots that
  inherit `Init`, `Next`, and state through manifest-hashed `EXTENDS`
  closures. Five transitive roots passed and were promoted in the first
  ten-task batch; inherited config binding then promoted Lamport Bakery.
  Later timeouts and source/config runtime failures remain diagnostic.
- [ ] Thirty public development tasks completed.
- [ ] 150 private scored tasks completed.
- [ ] Final lineage deduplication and upstream-version accounting validated.
- [x] Final 60/40 domain allocation validated by the deterministic scored-slate
  registry and regression tests.

The retirement inventory is maintained in
[`HAND-AUTHORED-ORACLE-AUDIT.md`](HAND-AUTHORED-ORACLE-AUDIT.md). The artifact
import ledger is authoritative for breadth-pass status; the source registry is
authoritative for provenance.

### 7.4 Frontier calibration

- [x] Offline frontier-run protocol implemented.
- [x] Historical resource-attested Fable 5 seeds completed on the now-retired
  hand-authored `scored-005`; this validates the runner but is not benchmark
  calibration evidence.
- [x] A post-attestation provider transport failure was excluded and rerun in
  the same seed slot.
- [x] Historical Sol `scored-005` runs reproduced evaluator behavior; they are
  excluded from artifact-only benchmark claims.
- [x] First artifact-only frontier semantic smoke evaluation completed before
  the breadth pass reaches 150.
- [x] First paired hard-task breadth pilot completed on VSR Revisited: both
  named systems failed resource and exact-interface requirements; semantic
  equivalence remained unassessed and no complete-set claim was made.
- [x] Four current hard-task Fable 5 pilots completed. All four failed the
  planned token/package gates, for selected-sample package success 0/4;
  none reached behavioral comparison, so this is not a semantic or 150-task
  score.
- [x] Corrected-prompt abstract-thread-barrier Fable 5 seed 2 completed as a
  separate anchor/resource calibration. Its candidate passed SANY, TLC, and
  both bounded semantic-refinement directions, establishing that this anchor
  is solvable at the tested scope. The run still fails the planned mandatory
  250,000-token gate at 265,920 runtime-metered tokens; breadth
  `official_pass` and `semantic_score` remain null. The ambiguous pre-fix seed
  1 is excluded from task-difficulty evidence.
- [x] Byzantine-Paxos-consensus Fable 5 seed 1 completed as a second
  anchor-like resource calibration. Its SANY/TLC-clean candidate passed both
  hidden bounded refinement directions at 8 generated and 4 distinct states
  per direction. The 114.704-second, nine-tool run used 254,012
  runtime-metered tokens and therefore fails the planned budget gate by 4,012
  tokens; it was killed between invocations, leaving `usage_verified`,
  `agent_completed`, and `budget_compliant` false. Docker capacity was
  sufficient. Diagnostic `official_pass` and `semantic_score` remain null.
  This small abstract consensus task is not a fifth hard pilot or a complete
  score.
- [x] EWD-840-ring-termination Fable 5 seed 1 recorded as a
  pre-clarification resource diagnostic. The attempt used 274,591
  runtime-metered tokens in 451.877 seconds and five tool calls, failing the
  planned token gate by 24,591 tokens. Its main hidden bounded `Init`/`Next`
  comparison passed in both directions at 2,303 generated and 302 distinct
  states, but the candidate's invented `TDSpec` failed TLC after treating a
  derived operator as state. Commit `5f3eaa5` later clarified the exact
  colors/actions and `Inv`/`TDSpec` semantics, so the property failure is not
  task-difficulty evidence and requires a current-prompt rerun. Docker
  capacity was sufficient; diagnostic `official_pass` and `semantic_score`
  remain null. This is not a completed hard pilot or a complete score.
- [x] Azure-bufferpool-singleflight-recovery Fable 5 seed 1 was launched
  immediately after semantic promotion. It used 251,341 runtime-metered
  tokens in 647.019 seconds and five tool calls, hit the 250,000-token gate,
  and produced no `Solution.tla`; package and semantic evaluation therefore
  did not complete. Docker capacity was sufficient. This is a selected-task
  resource/package failure, not a complete-set score.
- [x] Chang–Roberts-ring-election Fable 5 seed 1 completed immediately after
  transitive semantic promotion. Its candidate passed SANY, TLC, and both
  bounded refinement directions at 364 generated and 137 distinct states,
  but the run used 267,361 runtime-metered tokens and was terminated beyond
  the mandatory 250,000-token limit. It is an ineligible resource failure and
  an anchor semantic success, not a complete-set score.
- [x] Lamport-Bakery Fable 5 seed 1 used 292,869 runtime-metered tokens in
  600.444 seconds and four tool calls, then terminated without producing
  `Solution.tla`. It fails the mandatory resource and package gates; semantic
  equivalence is unassessed and this remains selected-task evidence only.
- [x] Distributed-spanning-tree Fable 5 seed 1 passed both bounded refinement
  directions at 396 generated and 26 distinct states, but used 251,972 tokens
  and failed the mandatory budget by 1,972. It is an anchor semantic success
  and resource failure, not a hard-task or complete-set score.
- [x] Parallel-Misra-reachability Fable 5 seed 1 used 281,715 tokens over
  612.098 seconds and four tool calls, then terminated without `Solution.tla`.
  It fails the mandatory resource and package gates; semantic equivalence is
  unassessed and this is selected-task evidence only.
- [ ] Rerun the ineligible Azure Sol seed after provider capacity returns; it
  produced no model output and cannot enter a denominator.
- [ ] Rerun Lamport-Bakery Sol seed 1 after provider capacity returns on
  2026-07-25. Codex CLI was upgraded from 0.142.5 to 0.144.6, after which the
  provider rejected the turn at zero tokens solely for account capacity; the
  attempt is excluded.
- [ ] Full 150-task first-pass evaluation completed for both named systems.
- [ ] Full three-seed schedule completed for both named frontier systems.
- [ ] Strong open-weight, one-shot, and verifier-enabled baselines completed.
- [ ] Release-wide less-than-40% condition established for both named systems.
- [ ] Anchor success confirmed at or above 10%.

Current frontier evidence is documented in
[`BASELINES.md`](BASELINES.md) and `docs/calibration/`. Only post-attestation
runs enter the official denominator.

## 8. Per-task definition of done

A task may be marked complete only when every applicable item is checked:

- [ ] Oracle root and dependencies match a pinned upstream artifact byte for
  byte, except for declared mechanically reproducible transformations.
- [ ] `RATIONALE.md` states what the task is, why it was chosen, semantic
  discriminators, provenance, abstraction boundary, and a direct reference.
- [ ] Registry records venue, year, DOI/URL, artifact, license, lineage,
  assumptions, properties, and public-TLA exposure.
- [ ] Prompt follows the fixed structured sections and passes lexical leakage
  review.
- [ ] Manifest declares exact constants, variables, action signatures,
  operators, modules, and three finite scopes.
- [ ] Direct oracle parses and passes all mandatory gates.
- [ ] Genuine PlusCal oracle translates and passes identically where required.
- [ ] Small scope exhausts within two minutes.
- [ ] Medium scope exhausts within ten minutes and 16 GiB.
- [ ] Every required action and phase antecedent is reachable.
- [ ] At least 20 positive and 20 negative traces are machine-validated.
- [ ] At least 12 non-equivalent mutants are machine-distinguished.
- [ ] At least four fairness/lasso cases exist for liveness tasks.
- [ ] Candidate `Spec`, omitted fairness, and over-strong fairness are tested
  where the source semantics permit bounded discrimination.
- [ ] Semantically wrong models using `Safety == TRUE` or
  `Liveness == TRUE`, plus stutter-only, accept-everything, and
  unreachable-action controls, fail the authoritative hidden gates.
- [ ] Private evaluator API audit passes against a minimal candidate.
- [ ] Direct and PlusCal goldens pass in the pinned networkless image.
- [ ] Results and projected traces are deterministic across repeated scoring.
- [ ] Expert review and adjudication are recorded.
- [ ] Final digests and evidence are normalized with caches removed.
- [ ] Central registries and progress documents are updated.
- [ ] The standalone milestone is committed unsigned and pushed to `main`.

## 9. Milestone roadmap

### M0 — Harness foundation

- [x] Schemas, validator, scorer, trace replay, mutations, Docker isolation,
  supervised agents, and redacted result format.
- [x] Resource attestation and fail-closed official-run eligibility.

**Exit criterion:** golden, malformed, vacuous, unsafe, unfair, and malicious
submissions receive deterministic expected verdicts.

### M1 — Artifact-only reset and fast ingestion

- [x] Hand-authored task inventory completed.
- [x] Fifty hand-authored or independently transcribed families retired.
- [x] Six remaining packages pass the initial file-level provenance audit.
- [x] Artifact importer and provenance checker implemented.
- [x] 153 byte-preserving breadth packages selected and prompt-validated.
- [x] Canonical quota audit completed: all category counts are physically
  full, six weak-memory packages are provisional/private-only, and three
  scheduling packages are reserves.

**Exit criterion:** the repository cannot admit a scored task without a pinned
upstream executable artifact and reproducible derivation record.

### M2 — Public development set

- [ ] Thirty separate, mostly well-known lineages selected.
- [ ] Prompts, oracles, tests, traces, mutants, and curator notes published.
- [ ] Contributor workflow validated on a clean machine.

**Exit criterion:** the public set exercises every evaluator feature without
sharing private scored lineages.

### M3 — 150-task breadth pass

- [x] Fill the physical 150-task scored slate from upstream artifacts while
  preserving exact category and 90/60 domain quotas: select 153 packages and
  hold three excess scheduling packages as reserves.
- [x] Preserve a machine-checked 150-slot allocation with exact category and
  90/60 domain quotas even while source gaps remain explicit.
- [ ] Require the fast admission bar: source/license record, pinned commit,
  executable oracle, structured prompt, rationale, and one bounded run.
- [x] Add artifact and candidate build/TLC diagnostics before 150 tasks.
- [x] Complete the first artifact-only Sol/Fable semantic pilot on the retained
  fully scored upstream-derived tasks.
- [x] Add deterministic, network-disabled automatic gold probing and promote
  37 passing declared-surface, transitive-export, and audited-config tasks;
  45 task-local bounded contracts are now committed in total.
- [ ] Run the full frontier evaluation immediately after all 150 are runnable.

**Exit criterion:** 150 artifact-derived tasks execute and the first complete
frontier score identifies which strata are too easy.

### M4 — Final calibration and hardening

- [ ] Freeze prompts, oracles, tests, image, and seed schedule.
- [ ] Run every baseline.
- [ ] Analyze gate and domain failure distributions.
- [ ] Apply only predeclared, source-grounded difficulty adjustments.
- [ ] Rerun any task affected by evaluator correction.

**Exit criterion:** both named frontier systems are below 40%, anchors are at
least 10% for each named system, and no unexplained evaluator/domain failure
remains.

### M5 — Release

- [ ] Rerun every oracle and mutant from a clean checkout.
- [ ] Complete sandbox and leakage audits.
- [ ] Compute lineage-hierarchical confidence intervals.
- [ ] Publish public set, harness, curator guide, image digest, redacted source
  registry, trajectories, model snapshots, and analysis.
- [ ] Deploy a rate-limited private submission service.

**Exit criterion:** release artifacts reproduce the published measurements and
do not disclose hidden task identities or tests.

## 10. Difficulty-control policy

Early evaluation is mandatory. The initial construction pass optimizes for
coverage and executable provenance, not exhaustive curation. Once 150 tasks
run, both named frontier systems are evaluated. If either score is at least
40%, the easiest solved strata are replaced or strengthened using harder
upstream algorithms, upstream protocol versions, source-justified
fairness/liveness obligations, configurations that activate rare transitions,
and additional source-derived tests. Curators may not make a task harder by
inventing new transition semantics.

## 11. Threats to validity

### Construct validity

Bounded trace equality is an approximation to unbounded refinement. The
benchmark mitigates this with bidirectional trace checks, source-derived
mutants, multiple scopes, hidden temporal properties, and expert review.

### Internal validity

Evaluator defects can be mistaken for model failures. Every discovered defect
must be regression-tested, corrected, and followed by rescoring. Candidate
properties never substitute for hidden checks.

### External validity

Finite structured prose may not represent informal industrial requirements.
Results should be interpreted as formalization ability under precise protocol
descriptions, not unrestricted requirements engineering.

### Contamination

Well-known protocols and public TLA+ artifacts may be memorized. Private tasks
remove names and identifiers, enforce lineage separation, emphasize obscure
industrial sources and upstream histories, and undergo lexical overlap scans.

### Resource validity

Token and tool accounting differ across CLIs. The harness records enforcement
mode and daemon-effective resources. Only attested runs with the requested
model and sandbox are eligible.

### Curation bias

One curator may encode a mistaken interpretation. Independent source review,
adjudication, blind reconstruction, and machine-generated mutant witnesses are
required before release.

## 12. Immediate ordered work queue

Work resumes in this order after this plan revision:

1. obtain redistribution permission for the six Wildfire Challenge scopes or
   replace them with explicitly licensed weak-memory artifacts;
2. expand the 45 validated bounded contracts using the 61 remaining
   high-confidence declaration-surface candidates and successive automatic
   gold-probe batches;
3. add source-grounded finite environments for provisional weak-memory
   calibration only when they can be derived without curator-authored
   protocol semantics;
4. smoke every scored package with SANY and at least one bounded TLC
   configuration;
5. continue paired semantic pilots during ingestion, then run both named
   frontier systems across the 150-task set;
6. replace or strengthen solved/easy strata until both scores are below 40%;
7. complete deep hidden-gate, mutant, liveness, and expert audits.

No overall less-than-40% claim is made until the complete scored set and
three-seed schedule exist.

## 13. Incremental repository policy

Every standalone task, evaluator improvement, evidence audit, source dossier,
or calibration result is committed and pushed immediately after validation.
Commits are unsigned:

```sh
git -c commit.gpgsign=false commit --no-gpg-sign -m "<milestone>"
git push origin main
```

Only the files belonging to the milestone are staged. Unrelated user files and
scratch evidence are preserved. Generated work directories and raw ignored
results are not committed; curated evidence, reproducible generators,
redacted baseline records, permitted papers, and documentation are committed.
