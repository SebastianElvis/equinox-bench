# TLA-AgentBench: research and implementation plan

**Document status:** living design specification

**Last updated:** 2026-07-22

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
- an initial 60% distributed / 40% shared-memory-concurrency allocation
  target, with a source-readiness rule that permits a different final mix;
- at least 60 liveness/fairness tasks, 45 assumption-sensitive tasks, and 60
  multi-phase or composed-protocol tasks;
- three independent pass@1 runs per task as the official measurement;
- pass@3 and gate-level diagnostics as secondary measurements.

The breadth registry now contains 201 upstream-derived packages. The scored
slate selects exactly 150: 86 distributed and 64 concurrent tasks. Four
packages are reserves and 47 replaced packages remain only as audit history.
The selection differs from the initial 90/60 target by four tasks in each
direction. This readiness-first change removed every unlicensed or
source-ineligible placeholder, including
the six weak-memory placeholders for which repeated searches found no ready
source.

All 150 selected tasks now have a pinned executable root, an upstream finite
configuration, and a source-grounded correctness check. The property audit
classifies 149 as meaningful and one as type-only. The new cactus task uses exact embedded
`TLC!Assert` safety checks rather than a configuration-level `INVARIANT`;
admission requires positive line coverage from its pinned exhaustive run. The
contract audit records 97 task contracts and 53 remaining bindings after the
latest source-ready replacement and mechanical promotions. This
completes the first source collection pass, but not source acceptance or
semantic calibration. Eighty-six tasks have exact bidirectional identity,
11 have unvalidated mechanical contracts, and 53 have no contract. All 150
calibration decisions remain `not_started`, so zero tasks are eligible for
official scoring. Curators must not manufacture
finite scopes, transition relations, or invariants to speed up that work. The
immediate objective is to bind the remaining tasks and continue diagnostic
frontier runs while calibration proceeds.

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

### 2.6 Adaptive calibration objective

Let the target allocation vector be $q=(q_1,\ldots,q_{12})$, with the components
defined by Section 3.1, and let $T^{(k)}$ be the scored slate at calibration
round $k$. Construction and hardening require

\[
|T^{(k)}|=150,\qquad
T^{(k)}=T^{(k)}_{\mathrm{distributed}}
\mathbin{\dot\cup}T^{(k)}_{\mathrm{concurrent}}.
\]

The pair $(90,60)$ and vector $q$ are selection targets, not semantic
admission constraints. For every task $t$, let $R(t)$ mean that its pinned
upstream package contains an independently authored executable oracle, a
bounded upstream configuration, and a usable correctness property. Source
readiness has strict priority over allocation distance:

\[
\forall t\in T^{(k)}:R(t),\qquad
T^{(k)}\in\arg\min_{|T|=150,\;\forall t\in T:R(t)}
\|\operatorname{allocation}(T)-q\|_1.
\]

In plain terms, choose the closest feasible mix to the target, but never keep
an unready task or invent semantics only to match a percentage. The registry
records the final domain and category counts so every reported score can be
stratified by the observed mix.

The first complete pass@1 round is run as soon as all tasks have executable
bounded semantic bindings; it is not delayed until every task has its final
mutant, temporal, and expert-review dossier. Let $p_{m,j}^{(k)}$ denote the
measured pass@1 of model $m$ in category $j$. A category becomes a hardening
candidate only from measured eligible pass@1: globally when
\(\operatorname{Score}(m,T^{(k)})\ge 0.40\) for either named frontier model,
or locally when $p_{m,j}^{(k)}$ identifies an easy stratum. Gate profiles are
then used to diagnose why that measured stratum is easy, not to select a
category in the absence of pass@1 evidence. Replacement is source-grounded.
Search the same category and domain first; if no ready source exists, admit
the best ready source from either benchmark domain and record the allocation
change. Tests or scopes may be strengthened only using semantics already
present in the pinned source. Curators may not invent protocol transitions to
lower a score.

This produces a closed empirical loop:

\[
\text{bind the fixed slate}
\rightarrow \text{measure pass@1}
\rightarrow \text{locate solved strata}
\rightarrow \text{source-grounded hardening}
\rightarrow \text{remeasure}.
\]

All preliminary rounds remain explicitly provisional. The publication score
still requires the frozen complete evaluator and three independent runs.

## 3. Benchmark design

Source candidates follow the strict rules in
[`docs/SOURCE-ADMISSION.md`](SOURCE-ADMISSION.md). Only runtime-verified and
admitted tasks count toward the 150-task target. Discovery records and static
file counts do not count as task readiness.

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

The table and the 90 distributed / 60 concurrent split are initial allocation
targets. The final scored set must contain exactly 150 source-ready tasks, all
labelled as distributed or concurrent. It may deviate from these targets when
a target slot has no qualifying ready upstream source. Every deviation must be
machine-recorded and reported. Difficulty bands remain 15 anchor, 45 medium,
60 hard, and 30 expert tasks.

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

### 3.7 Fast-fill and early-evaluation protocol

Dataset work proceeds in three deliberately separated readiness levels:

1. **Physical slate:** an upstream oracle, pinned identity, prompt, rationale,
   source reference, domain, and quota slot. This level is complete for all
   150 scored tasks.
2. **Calibration-ready binding:** an executable, upstream-authored finite
   environment and an observable `Init`/`Next` contract sufficient for bounded
   bidirectional comparison plus a meaningful upstream correctness property.
   All 150 tasks have the source environment and property. Eighty-six have an
   exact validated mechanical binding and bidirectional identity result. The
   other 64 remain binding work; 53 first need a semantic contract. All 150
   still require a release acceptance decision.
3. **Release-complete dossier:** all configurations, traces, mutants,
   temporal checks, robustness checks, and independent review required by
   Sections 3.4 and 3.6.

Evaluation also proceeds in stages:

- [x] Use the simple evaluator immediately for feedback. It checks package
  format, SANY parsing, TLC execution, required API names, observed action
  coverage, required-action reachability, and basic non-vacuity. API and
  required-action gates apply only when the task has a machine-readable
  observable interface. Report all these results as diagnostics only.
- [ ] **TODO — semantic calibration:** make every scored task eligible for
  bounded bidirectional comparison with its pinned upstream oracle. Generate
  the observable `Init`/`Next` binding mechanically where possible, verify an
  exact-source identity candidate in both directions, and keep timeouts or
  wrapper failures classified as evaluator diagnostics.
- [ ] **TODO — scoring transition:** run agents continuously with the simple
  evaluator while calibration proceeds, but use only semantically calibrated
  tasks for correctness scores. Start the official 150-task pass@1 run only
  after all 150 tasks have validated semantic bindings.

The simple evaluator gives fast information about task clarity, syntax,
tool use, and package completion. It is not a correctness oracle: vacuous,
over-permissive, or over-restrictive specifications can pass it. Therefore its
results must never be mixed with the official semantic pass rate.

#### Simple-evaluator benchmark milestone

The fixed 150-task slate and simple evaluator form an earlier, rudimentary
benchmark milestone. `SimplePass(t, S)` is one exactly when package creation,
SANY, the candidate TLC configuration, and basic non-vacuity pass. Required API
and action checks must also pass when the task has machine-readable
declarations. Each result records which optional gates were applicable.

Normal agent completion without a passing submission is a failure. Reaching
the wall-time, token, or tool-call quota without a passing submission is also a
failure. Provider API outages and evaluator infrastructure failures are
excluded and rerun in the same task and seed slot. After reruns, the denominator
must contain all 150 selected tasks:

\[
\operatorname{SimpleScore}(m)=
\frac{1}{150}\sum_{t\in T}\operatorname{SimplePass}(t,S_{m,t,1}).
\]

This milestone is complete when Codex with GPT-5.6 Sol and Claude Code with
Fable 5 each have eligible seed-1 results for all 150 tasks and both simple
scores are below 40%. The result is named a simple-evaluator package/build
score. It is not behavioral correctness or the final benchmark score.

#### Rapid five-task pilot milestone

Before the full sweep, run the fixed sample in
`registry/simple-pilot-v1.yaml`. The sample is frozen by ranking all 150 task
IDs with SHA-256 under a published seed, then taking the first five. The same
five tasks and run seed apply to both named agents. This pilot may close the
first rudimentary milestone when each agent fails at least four tasks. Its
result is only a five-task simple-evaluator smoke result. It does not establish
a statistically reliable full-slate pass rate or semantic correctness.

After the Codex outcome was known, the benchmark owner accepted two passes out
of five for this first rudimentary milestone. The registry preserves both the
original frozen four-failure rule and this post-result acceptance override.
This changes the milestone boundary to at most 40%; it does not change the
reported 2/5 result or justify a claim strictly below 40%.

Fable 5 returned only zero-token provider-capacity errors. The benchmark owner
therefore authorized Claude Code with the strongest available non-Fable model
for this first milestone. The local alias `sonnet` resolved to
`claude-sonnet-5` before any substitute-model verdict was observed. Fable
remains a future rerun and is not represented by the substitute score.

Sonnet 5 `max`-effort streams repeatedly disconnected after substantial work,
including single-call reruns. Infrastructure reruns therefore keep Sonnet 5
but use `high` effort to shorten each server stream. Run records expose the
effort setting. Disconnected `max`-effort attempts remain excluded.

Single-call `high`- and `medium`-effort reruns also disconnected. The adapter
therefore accepts an explicit `TLABENCH_CLAUDE_EFFORT` setting and records the
effective effort in every new breadth run. Infrastructure reruns now use
`low` while keeping Claude Sonnet 5 unchanged. Provider-error runs are
excluded. One low-effort Azure run completed normally and failed TLC; it is a
valid simple-evaluator failure. Anthropic reported degraded Claude API and
Claude Code service while the other low-effort runs disconnected.

The current Sonnet 5 progress record is
`registry/simple-pilot-v1-claude-sonnet-progress.yaml`. Pull-Raft failed its
token limit and Azure failed TLC execution, giving two valid failures. Three
fixed tasks remain unresolved because their attempts ended in provider API
errors. Two failures are not enough for the at-most-40% early decision; one
more distinct valid failure is required. Retry after the official Claude API
and Claude Code status returns from degraded performance.

#### Fresh random Sonnet 5 pilot

At the benchmark owner's request, run a fresh five-task Sonnet 5 pilot instead
of completing the first sample. Freeze the selection in
`registry/simple-pilot-v2-sonnet.yaml` before any result. Use deterministic
sampling without replacement from the exact 150-task slate. Keep the simple
evaluator, run seed, generous resource limits, at-most-40% boundary, and
provider-error exclusion policy unchanged.

The owner stopped this pilot after three valid results and closed the first
milestone regardless of the Sonnet result. Sonnet passed Bully leader election
and one-shot primary-backup replication, and failed KAME chunk recycling. The
observed partial result is 2/3 passes. PingCAP Resolved TS and Sailfish DAG
consensus were canceled. This owner scope decision completes the implementation
milestone but does not establish a Sonnet pass rate at or below 40%.

#### Post-milestone legacy cleanup

After freezing the milestone result, remove old planning snapshots, superseded
calibration notes and tests, the retired three-task exported-spec probe, and
the duplicate Reaper research workspace. Keep `docs/related-work/` as the
single paper archive. Preserve active task packages, registries, evaluator
code, and unrelated local work.

Agent execution, evaluator execution, and score aggregation use separate
interfaces. The batch runner selects an evaluator by stable name, such as
`simple` or `semantic`; evaluator plugins consume a candidate package and emit
typed gate results; scorer plugins consume those results and the termination
record. Adding another evaluator must not require changing agent supervision.

Construction-time source diagnostics use two resource tiers. The standard
tier runs one task at a time with 8 TLC workers, a 16 GiB Java heap, and up to
10 minutes for each declared finite configuration. A configuration that times
out at the standard tier is retried once with 16 TLC workers, a 32 GiB Java
heap, and up to 30 minutes. A standard-tier timeout is therefore diagnostic
only and cannot by itself cause task replacement. The larger retry separates
a truly impractical finite model from a local resource shortage. Both reports
record their effective limits.

The official task configuration should still be small enough for repeated
semantic comparison. A source configuration that cannot finish at the larger
curation tier is not changed by hand. Curators must select another exact,
upstream-provided bounded configuration or replace the task with a ready
upstream source. Official per-task limits are frozen only after exact semantic
binding and runtime calibration.

Calibration is tracked per task in the generated
[`semantic-readiness.yaml`](../registry/semantic-readiness.yaml) registry. State
definitions and update rules are documented in
[`TASK-LIFECYCLE.md`](TASK-LIFECYCLE.md).
Its axes are independent: source readiness, simple diagnostics, frontier
diagnostics, mechanical binding, exact-source identity validation, calibration
decision, replacement state, and official-score eligibility. A contract file
is only `present_unvalidated`; it is not proof of calibration. Every executable
claim must reference a committed report and exact input hashes. The registry
fails closed when evidence is missing or stale.

For safety behavior, `mechanical_binding: exact` requires source-grounded
observable state, effective `Init` and `Next`, constants, finite scope, config
substitutions, state constraints, and action constraints. The exact-source
identity candidate must exhaust both behavioral directions. Liveness and
fairness remain separate mandatory gates; a safety identity pass does not prove
temporal correctness.

The immediate construction objective is Level 2 for all 150 tasks. Admission
requires an openly licensed upstream TLA+/PlusCal specification, an upstream
finite checker configuration that terminates within the benchmark budget,
upstream invariants or temporal properties, sufficient documentation for an
NL prompt, a pinned dependency closure, and a reproducible clean run.
Automatic, fail-closed extraction from upstream modules and checker
configurations is preferred because it is fast and reproducible. A binding is
promoted only after both refinement directions pass against the pinned source
artifact; timeouts and evaluator/configuration defects remain diagnostics,
never model failures. No benchmark-authored protocol transition relation,
invariant, or arbitrary finite bound is permitted at any level.

The 2026-07-21 missing-configuration audit recovered partial upstream finite
evidence for five of the fifteen prior oracle-only tasks. They remain below
Level 2 because two source checkers use unbounded integer constructions, two
depend on unsupported Apalache-specific initialization or built-ins, and the
documented ZooKeeper scope is outside the runtime budget. The other ten have
frozen negative source audits. These findings trigger replacement rather than
curator-authored repair. A lineage may return only when a pinned upstream
artifact satisfies the full admission bar.

For the 77 tasks with committed semantic contracts, 47 observable interfaces
have been generated by exact prompt/signature matching and three independently
authored interfaces are preserved. Five contract-mapped tasks are no longer
calibration-ready because they fail the upstream-property rule. The remaining
interface gaps fail closed pending source-backed prompt clarification. Across
the audited contract set, 50 interfaces are present. The scored slate contains
47 of them and 103 tasks remain without an interface; interface generation is
not counted as semantic promotion.

Fifty-eight calibration-ready tasks also have deterministic finite-evaluation
dossiers generated from frozen bidirectional pass evidence. Eight additional
pre-existing dossiers remain elsewhere in the slate, so 66 of 150 tasks have
a dossier and 84 remain. Nine promoted tasks lack passing gold evidence and
one MultiPaxos record is rejected because its frozen scope bytes do not match
the promoted scope; neither case is silently accepted.

Projected-trace extraction has fully exhausted 25 of the 39 currently
eligible finite dossiers. Each retained basis contains 20 traces except the
Byzantine Paxos task, whose complete graph contains only three distinct
behaviors; no traces are padded or fabricated. Both SingleLaneBridge and
Phantom RCU became eligible after the prior 37-task snapshot; the 3,605-state
bridge now has a complete basis, while the 311,988-state Phantom RCU dossier
remains above the cap. Fourteen eligible dossiers remain above the current
audited 5,000-state extraction cap; the next candidate has 11,425 distinct
states.

Frontier runs occur continuously while binding proceeds, and the first
complete 150-task pass@1 round begins immediately at Level 2 completion.
Level 3 work is then prioritized by measured model success, evaluator risk,
and publication requirements. This ordering obtains useful difficulty data
early without treating a shallow calibration binding as a release-complete
oracle.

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

- 90 minutes wall time;
- 20,000,000 measured tokens as a safety ceiling;
- 300 tool calls;
- 8 CPUs and 16 GiB RAM;
- local TLA+ documentation, SANY, TLC, and PlusCal translator;
- no network access.

The runner creates an anonymous workspace outside the repository. The model
process is denied repository access. TLA+ tools execute through a brokered,
network-disabled container. A preflight resource attestation fails closed if
the Docker daemon exposes fewer than 8 CPUs or 16 GiB.

Claude usage is enforced between invocations. Codex usage is authoritative at
its terminal event and is therefore enforced post hoc. Runs that exceed either
accounting limit remain eligible failures after the official schedule is
frozen. During construction, a frontier system reaching the token ceiling
before the wall-time or tool-call limits is evidence that the resource profile
needs review, not evidence that the task is semantically hard. Token use is
always reported as an efficiency measure.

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
- [x] Repeatable GitHub-wide discovery searches completed across primary-TLA
  repositories, embedded TLA+ modules, and TLC property/config signatures.
  The 2026-07-21 pool contains 1,427 unique repositories. Discovery is kept
  separate from admission.
- [x] Source-admission checklist and the reason for every required check are
  documented in `docs/SOURCE-ADMISSION.md`.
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
- [x] Extend the exact-config adapter for a pinned standard-library operator
  exported through an upstream `EXTENDS` chain. The adapter now records the
  exporting module and exact operator arity, and the semantic contract accepts
  the target only when that export is part of the audited wrapper scope.
  Armonik TaskProcessing1 exposes the first real case:
  `IsDenumerableSet <- IsFiniteSet` through `FiniteSets`. Unit and regression
  tests pass. A rebuilt evaluator image and exact identity rerun remain the
  next step before this task can advance.
- [x] Evaluator image rebuilt from current HEAD and pinned locally as
  `sha256:2667fa12d449ebca0c926184920f705e5f8f6f4c51f7387e1c30dc179e34fc27`
  on 2026-07-22 from committed snapshot `7ca1c85`. Both
  `tla-agent-bench:local` and
  `tla-agent-bench:semantic-current` resolve to this image.
- [x] Artifact smoke evaluator verifies imported hashes, attests TLA+ Tools
  1.7.4, and runs SANY plus declared TLC configurations without conflating
  execution success with semantic correctness.
- [x] Candidate build/execution diagnostic reports `official_pass: null` and
  `semantic_score: null` until a task has authoritative conformance tests.
- [x] Source diagnostics accept and record a generous construction profile of
  8 TLC workers, a 16 GiB Java heap, and a 10-minute per-configuration timeout.
  High-memory source runs are serialized to avoid cross-task memory pressure.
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
- [x] Fast import ledger contains exactly 150 selected source-ready tasks. The
  final mix is 91 distributed / 59 concurrent and its deviation from the
  initial targets is machine-recorded.
- [x] 180 breadth packages are retained from pinned upstream artifacts. Every
  package has a short what/why rationale and immutable source identity.
- [x] The physical source slate is full. Four packages remain reserves and 26
  replaced packages remain as audit history:
  `180 - 4 - 26 = 150`.
- [x] The exact 150-task scored selection and 24-task early-calibration
  shortlist are reproducibly frozen in
  [`registry/scored-slate.yaml`](../registry/scored-slate.yaml); its generator
  fails on any package, reserve, quota, domain, or license-label drift.
- [x] Replace all six unlicensed Wildfire Challenge placeholders. No selected
  task now has a provisional license label.
- [x] Pinned multi-repository dependencies added for 16 official Examples
  roots and 9 industrial roots; 21 quota-aligned packages were admitted.
- [ ] Do not redistribute seven MongoDB wrappers without the license
  confirmation recorded by the source audit.
- [x] All 150 slots have a pinned source URL, commit, executable root,
  redistribution record, and short what/why rationale.
- [x] Run the generous simple evaluator on all 150 source-ready tasks. Every
  selected task now has a package-local report with 8 TLC workers, a 16 GiB
  Java heap, and a 10-minute per-configuration limit. The diagnostic-only
  totals are 92 clean runs and 58 non-clean runs: 16 tasks timed out, 37 had
  at least one non-timeout TLC failure, and 6 failed SANY. Some tasks have
  more than one diagnostic reason. These numbers are not correctness scores.
- [x] Audit diagnostic failures for the first 40 tasks. Three are documented
  upstream liveness counterexamples, two Cartesi tasks need a general
  source-declared deadlock adapter, one BookKeeper task needs provenance
  review, and five tasks currently need replacement or a general runtime
  adapter. See
  [`generous-source-diagnostics-batch1.md`](audits/generous-source-diagnostics-batch1.md).
- [ ] Full hidden semantic gates are completed after the first 150-task
  frontier calibration, prioritizing measured solved and high-risk strata.
- [x] Strict weak-memory audits rejected SC-only, generated, AI-attributed,
  paper-only, unlicensed, or unbounded substitutes. The final scored set has
  no weak-memory task instead of misclassifying another protocol or keeping an
  unlicensed placeholder.
- [x] Deep archival weak-memory and persistent/recovery audits recorded the
  best source-release and license-clearance leads without inventing or
  misclassifying tasks.
- [x] A repeatable GitHub discovery pass found 1,427 public repositories, and
  three parallel strict audits listed 49 high-priority repositories. They
  confirmed 17 ready lineages, but 12 were already selected. Five are net-new,
  and at most four match the corrected quota gaps.
- [x] The meaningful-upstream-property audit covers all 150 selected packages.
  The current generated audit finds 150 tasks with a configured meaningful
  property and no source-ineligible replacement slot.
- [x] The known replacement lower bound is 26. This includes the 15 earlier
  semantic gaps plus 11 tasks exposed by the property audit.
- [x] All 26 source-ineligible original slots have ready replacements. The
  final ten use six new imports and four promoted reserves. Their unchanged
  configs pass the fixed harness; four extra ArmoniK candidates that require
  TLA+ 1.8 remain reserves and do not enter the scored slate.
- [x] Import and validate Julia scheduler wakeup, cf1s consensus, nbacg atomic
  commit, and SDP coordination, then update the scored slate.
- [x] All 180 retained packages have structured source-grounded NL prompts
  with exact observable interfaces and pinned provenance.
- [x] Prompt-readiness validation enforces the ten-section NL contract and
  rejects fenced code/TLA fragments; every committed package passes.
- [x] Semantic-readiness and contract-scaffolding inventories cover the exact
  150-task slate from committed Git blobs. The current scaffolding snapshot has
  74 semantic contracts and 76 tasks still needing a contract. The property
  audit finds 150 source-eligible tasks and zero replacement slots. Lifecycle
  state is refreshed only after its scored-slate and property inputs are
  committed.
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
- [x] Configured-`SPECIFICATION` alias decomposition, audited configuration
  substitution, and exact nullary model-value overrides extended automatic
  promotion to ten further upstream tasks. This includes CCF consistency,
  asyncio and reader/writer-lock models, transaction and queue protocols,
  recovery, and bounded B-tree operations. Every promoted task passed both
  bounded refinement directions; timeouts and source/config defects were
  retained as non-semantic diagnostics.
- [x] The next configured-specification batch promoted the prophecy-based lock
  history refinement after both bounded directions passed; finite operator
  gaps in other roots remain explicit source/config diagnostics.
- [x] The TCP connection-establishment adapter now preserves an upstream
  configured `Init` substitution plus state and action constraints without
  exposing upstream helper names as the candidate API. Its exact-source
  identity control passed both directions with 4,388 generated states, 1,182
  distinct states, and depth 14. The original package/SANY/TLC smoke check also
  passed and remains diagnostic only.
- [x] Upgrade `aiorwlock-current-production` from a legacy identity pass to the
  exact-config policy. Its unchanged upstream `Spec`, `Task = {t1, t2}` scope,
  `LockInit`, and `Next` exhaust in both directions with 52 generated states,
  17 distinct states, and depth 5.
- [x] Upgrade `auxiliary-variable-lock` to exact-config identity. Its unchanged
  upstream `Spec` exhausts in both directions with 33 generated states, 12
  distinct states, and depth 5.
- [x] Allow an already SANY-audited standard `Init`/`Next` export to retain its
  exact configured paths during exact-config validation. This general validator
  fix promotes `cigarette-smokers-synchronization`: both directions exhaust at
  21 generated states, 6 distinct states, and depth 2.
- [x] Upgrade `spanning-algorithm-checker` to exact-config identity while
  preserving its upstream `nbrs <- Neighbors` exported-constant substitution.
  Both directions exhaust at 209 generated states, 16 distinct states, and
  depth 7.
- [x] Bind the two newly imported transaction sources without changing their
  behavior. `client-centric-two-phase-locking` passes both exact-source
  directions with 974,137 generated states, 194,243 distinct states, and depth
  37. `mvcc-transaction-termination` passes with 649,006 generated states,
  56,585 distinct states, and depth 14. A general config parser bug was fixed:
  singular TLC `PROPERTY` is now removed from refinement configs in the same
  way as plural `PROPERTIES`. The source properties remain unchanged in the
  imported upstream configs.
- [x] Promote ten more exact configured bindings. Lamport Bakery now follows
  its configured `ISpec` instead of a generic exported behavior. Chang--Roberts,
  two EWD termination instances, both Yo-Yo election variants, readers--writers,
  single-lane bridge, Dijkstra mutual exclusion, and the reusable barrier all
  pass bounded identity in both directions. The lifecycle registry now records
  17 exact bindings, 49 legacy passes needing exact-config review, and 84 tasks
  without identity evidence.
- [x] Audit every one of the 58 non-clean generous source diagnostics. The
  machine-readable disposition registry records 5 expected counterexamples,
  16 adapter cases, 16 pending 30-minute retries, 16 source/config defects, and
  5 pinned-tool incompatibilities. Twenty-one current scored sources therefore
  require replacement. Exact identity does not override this audit: the
  spanning-algorithm source still requires replacement because its configured
  `TypeOK` fails.
- [x] Review ten more small clean legacy bindings under exact-config rules.
  Paxos Model Checker, lock-history prophecy refinement, KayaDB WAL recovery,
  Cosmos anomalies, Peterson lock refinement, voucher transactions, dining
  philosophers, and the fixed asyncio canceled-waiter model pass in both
  directions. Byzantine Paxos and KAME claim publication remain adapter TODOs
  because their configured temporal compositions are not canonical. The
  registry now records 25 exact passes and 41 legacy passes needing review.
- [x] Promote six more clean legacy bindings: synchronous termination,
  KAME atomic orphan-chain publication, Wasp asynchronous verifiable secret
  sharing, EWD840 ring termination, spanning-tree topology, and Julia scheduler
  wakeup. Chang--Roberts Apalache and bounded blocking queue remain adapter
  TODOs because their configs do not use the currently supported canonical
  `SPECIFICATION` form. The registry now records 31 exact passes and 35 legacy
  passes needing review.
- [x] Promote seven more clean legacy bindings: split wait-set blocking queue,
  two KAME orphan-chain models, Wasp Bracha broadcast, all-topology spanning
  tree, Azure engine reclamation, and Azure buffer-pool recovery. Parallel
  Misra reachability remains an evaluator-infrastructure TODO because its exact
  config does not use `SPECIFICATION`. The registry now records 38 exact passes
  and 28 legacy passes needing review.
- [x] Review eight more legacy bindings and make setup failures durable. Azure
  fabric recovery, Hazmat secret-store recovery, resource allocation, NBACG
  atomic commit, all-graph Yo-Yo election, and Fortress rollback queue pass in
  both directions. One-shot primary-backup and Dfinity file leases now record
  neutral evaluator-infrastructure results because their configs have no usable
  `SPECIFICATION` directive. The registry records 44 exact passes, 2 exact
  infrastructure stops, and 20 legacy passes needing review.
- [x] Probe seven more exact configured bindings. The unchanged multiple-
  consumer queue, SNS swap, Byzantine-core, and teaching-concurrency sources
  pass both behavioral directions. CCF multi-node consistency and CF1S reach
  the 60-second diagnostic limit and remain neutral timeout work. Bounded
  B-tree needs a source-grounded nullary override before its exact config can
  be connected, so it is recorded as evaluator infrastructure rather than a
  semantic failure. The exact-config setup boundary now also catches these
  later binding-stage adapter errors without hiding them.
- [x] Raise the agent budget after the first Fable 5 exact-binding diagnostic.
  Two of its first three candidates passed bounded semantic identity but used
  258,448 and 272,954 accounted tokens, above the old 250,000-token limit.
  Official and future construction runs therefore use 60 minutes, 500,000
  tokens, and 200 tool calls. The CPU and memory limits remain 8 CPUs and
  16 GiB because the attested Docker runtime exposes 10 CPUs and about 16 GiB.
- [x] Raise the generation budget again after reviewing frontier token use.
  Earlier Sol diagnostics reported about 1 to 3.4 million cumulative tokens,
  so 500,000 tokens can create artificial budget failures. At that stage,
  runs moved to 90 minutes, 2,000,000 tokens, and 300 tool calls. Generation keeps
  8 CPUs and 16 GiB RAM. Semantic scoring remains separate and uses the exact
  task-specific TLC limits. Runs already started under 500,000 tokens remain
  diagnostic evidence and do not enter the official score.
- [x] Freeze the complete old-budget six-task Fable 5 batch as neutral frontier
  diagnostics. Three produced candidates and passed both bounded behavioral
  directions; two transaction tasks stopped at the old token limit without a
  candidate; TCP ended after a provider connection closure. This batch has no
  official score. A reusable freezer now commits the raw run record and hashes
  excluded trajectories and semantic sidecars. The three incomplete tasks are
  being rerun under the then-current 60-minute and 500,000-token profile.
- [x] Complete and freeze the 500,000-token rerun for the three incomplete
  Fable 5 tasks. Client-centric 2PL, MVCC termination, and TCP each stopped at
  the token limit after 519,397--545,870 accounted tokens and five tool calls,
  without producing `Solution.tla`. No semantic comparison or score exists.
  This confirms the need for the current 2,000,000-token diagnostic rerun; it
  is resource evidence, not task-hardness evidence.
- [x] Make the frontier-diagnostic freezer distinguish a real behavioral
  assessment from the mere presence of a semantic sidecar. A token-limited
  run whose candidate fails package or SANY setup is now an agent resource
  error with `semantic_equivalence_assessed: false`, not a completed semantic
  run. The diagnostic still keeps the sidecar hash and never sets an official
  score.
- [x] Add two source-faithful evaluator adapters. One applies `-deadlock` only
  when an exact imported upstream document requests it; nine tasks now carry
  this evidence. The other maps a config to an exact same-stem upstream wrapper
  and imports the wrapper's dependency closure. It recovers seven PingCAP and
  two Dfinity package structures without inventing values. The rerun proves the
  Dfinity v1 configs omit `INIT_ROUTING_TABLE` and the v2 configs omit
  `SUBNET_ID_LIST`, so those two tasks move from adapter work to replacement.
- [x] Extend the source-smoke CLI to accept the high-resource retry profile:
  up to 1,800 seconds and 16 TLC workers, with the existing `--max-heap-gb`
  option used for 32 GiB. The current local Docker daemon exposes only 10 CPUs
  and about 16 GiB, so the 16-worker/32-GiB retries remain pending execution on
  a sufficiently provisioned runner. This is an infrastructure wait, not a
  task failure.
- [ ] Extend the general configured-spec adapter for a source `LiveSpec` that
  composes canonical safety `Spec` with temporal obligations. The Byzantine
  Paxos exact-config retry stopped at this infrastructure gap; no semantic
  failure is recorded and the upstream specification remains unchanged.
- [x] Extend exact-config binding to unchanged TLC configurations that declare
  `INIT` and `NEXT` directly instead of `SPECIFICATION`. The adapter accepts
  exactly one identifier-only directive of each kind, resolves both through
  the pinned imported module closure, and retains exact state/action
  constraints. This is an evaluator adapter, not a source repair, and unlocks
  direct binding for several upstream packages that TLC already supports.
- [x] Scope same-stem config-entry wrappers to the active TLC configuration.
  Multi-config upstream packages may contain one wrapper per config; an
  unrelated broken sibling wrapper must not change the active root/config
  closure. The adapter now includes only the exact same-stem wrapper and its
  reachable protocol modules, with all hashes still checked. This removes the
  PingCAP Test4 source defect from Test1/Test3 evaluation without editing it.
- [x] Apply the direct-`INIT`/`NEXT` and active-wrapper adapters to eight
  legacy tasks. One-shot primary-backup, Chang--Roberts Apalache, parallel
  Misra reachability, and PingCAP distributed transactions pass exact identity
  in both directions. Dfinity file leases and the poison-pill queue reach the
  60-second diagnostic limit. Bounded blocking queue and KAME chunk claim use
  non-canonical temporal compositions and remain neutral adapter work.
- [x] Replace the coarse semantic-readiness classification with independent
  per-task lifecycle axes and hash-linked evidence. Do not infer calibration
  from artifact presence. The first v2 snapshot records 74 contracts, 65
  legacy identity passes that need exact-config review, one exact-config pass,
  16 replacement searches, and zero officially eligible tasks.
- [x] Make the lifecycle registry directly queryable with
  `scripts/task_state.py` and define every state in `docs/TASK-STATE.md`. The
  current registry has exactly 150 rows: 53 exact mechanical bindings and
  exact-config identity passes, 12 replacement searches, 150 calibrations
  not started, and zero tasks eligible for official scoring. Evidence maturity
  is 75 contract mappings and 75 bounded configs without contracts.
- [x] Complete a second broad GitHub search for the six weak-memory
  replacement slots. Seven new repositories were deeply audited and eight
  strong older leads were rechecked. No candidate combines true weak-memory
  semantics, a redistributable license, an upstream finite TLC config, and a
  meaningful configured property. Cache-coherence and sequentially consistent
  cache models were rejected rather than counted as weak memory. All six slots
  remain open.
- [x] Complete an additional mixed GitHub replacement audit over six
  repositories. No source is admitted: four repositories have no reusable
  license, Promscale exceeds the unchanged-config screening limit and has a
  stale PlusCal translation, and the MIT-licensed U2PC repository lacks enough
  independent protocol prose for an NL task. These are source-gate decisions;
  no protocol behavior was repaired or inferred from TLA+ code.
- [x] Complete an additional concurrent-source audit over six repositories.
  No source is admitted. Linux qspinlock and two Block-STM levels have usable
  finite models but lack enough independent operational prose for a
  self-contained NL prompt. The other candidates fail unchanged-config,
  license, source-presence, evaluated-model authorship, or duplicate-lineage
  gates. Keep qspinlock and the human-authored Block-STM levels as re-audit
  leads only if authoritative prose for their exact modeled variants is found.
- [x] Recover qspinlock's documentation gate from official Linux design
  comments and the exact 2018 forward-progress patches. The unchanged
  GPL-licensed root/config pair passes TLC with deadlock checking enabled:
  17,448,913 generated states, 6,026,907 distinct states, depth 258, and no
  error. Import the source-ready `linux-qspinlock` candidate with byte-identical
  upstream files, a structured source-grounded prompt, observable API,
  semantic binding, rationale, and diagnostic evidence. Block-STM remains
  rejected because its paper conflicts with behavior in the pinned model. The
  contract-scaffolding registry now includes qspinlock and records its exact
  imported declarations; bidirectional identity validation remains pending.
- [x] Complete an additional distributed-source audit over six repositories.
  The BSD-licensed Spire repository contributes two clean unchanged safety
  surfaces in one related consensus lineage: SpireSafe finishes in 62 seconds
  and SPSafe in 1 second. LogPaxos is a clean duplicate reserve. The remaining
  sources fail unchanged deadlock, license, dependency-closure, provenance, or
  evaluated-model authorship gates. Import the two Spire surfaces as
  quota-flexible replacements while counting them as one lineage family.
- [x] Import both source-ready Spire safety surfaces with exact pinned BSD-
  licensed roots, dependencies, configs, README, structured source-grounded NL
  prompts, observable APIs, task rationales, and diagnostics. Spanning
  Privilege passes the standard diagnostic. The larger single-value Spire run
  passes unchanged at the 600-second tier with 697,505 generated and 116,708
  distinct states. Both remain calibration TODOs and count as one lineage.
- [x] Extend the fail-closed config-binding adapter for upstream nullary
  operator assignments whose exact right-hand side is a finite scalar or
  tuple literal, and for legal operator parameters beginning with `_`. The
  adapter now binds Spire's exact `None = "none"` assignment without changing
  its source. The related Spanning Privilege surface passes bidirectional
  identity with 8,488 distinct states in each direction. The larger
  single-value Spire surface is SANY-clean in both directions but still has a
  growing queue at the audited 120-second retry, so it remains a high-resource
  identity TODO rather than a semantic failure.
- [x] Promote the validated Spanning Privilege identity binding into its
  committed semantic contract, exact finite semantic config, and calibration
  dossier. This promotion changes only evaluator metadata; the pinned upstream
  root, dependencies, configuration, and checked property remain unchanged.
  A separate exact-config audit rerun confirms both directions again at 8,488
  distinct states and records the strict exact-config lifecycle evidence.
- [x] Replace three failing scored sources with the ready qspinlock and Spire
  packages. `linux-qspinlock` replaces the Disruptor MPMC Apalache surface;
  the two Spire safety surfaces replace the CCF and etcd Raft surfaces. The
  scored slate remains exactly 150 tasks, with 91 distributed and 59
  concurrent tasks. Readiness takes priority over the old category targets:
  mutual exclusion now has 15 tasks and concurrent data structures has 13.
- [x] Complete a fresh GitHub-wide concurrent-source search. Ten code queries
  produced 385 raw repository results; after excluding prior and scored
  repositories, eight strong repositories received deep review. Six unchanged
  finite tasks pass every source gate: Serverbox MCSP queue and task scheduler,
  Scalene lock topology and signal-safe snapshot, UNOdb OLC upsert/erase, and
  Bengal STM scheduling. This pass found no ready reclamation, recoverable
  concurrency, or weak-memory task. Exact paths, hashes, properties, runtime
  results, and rejection reasons are frozen in the v2 audit registry.
- [x] Import the two Serverbox tasks from the fresh audit. Both packages keep
  the pinned MIT-licensed roots, configs, and implementation documentation and
  include structured source-grounded prompts, observable interfaces, task
  rationales, and generous-profile diagnostics. MCSPQueue exhausts 16,228
  distinct states; TaskScheduler exhausts 334,877. Their configured safety
  checks are authoritative, while symmetry makes the upstream liveness checks
  diagnostic until semantic calibration supplies an exact valid treatment.
- [x] Import the two Scalene tasks from the fresh audit. Both packages retain
  the exact Apache-2.0 roots, configs, formal documentation, and source-grounded
  task descriptions. The lock topology exhausts 72 distinct states with all
  seven actions observed. The fixed signal-snapshot config exhausts 99 states;
  its unchanged bug config reproduces the upstream five-state
  `NoIterationFault` witness and is recorded as an expected negative control.
  Their mechanical contracts remain unvalidated until exact bidirectional
  identity checks pass.
- [x] Import UNOdb OLC upsert/erase and the Bengal STM scheduler from the
  fresh audit. Both packages preserve exact licensed upstream files and finite
  configs, provide source-grounded prompts and task rationales, and pass the
  generous simple evaluator. UNOdb exhausts 3,592 distinct states with all 18
  declared actions observed. Bengal exhausts 1,900,552 distinct states; its
  exact safety config disables aborts, so retry-only action reachability stays
  an explicit semantic-calibration TODO rather than an inferred failure.
- [x] Insert all six fresh concurrent imports into the 150-task scored slate.
  They replace three concurrent and three distributed sources that failed the
  unchanged-source runtime or tool-compatibility gates. The set now contains
  88 distributed and 62 concurrent tasks. This deliberate quota adjustment
  follows the readiness-first policy and reduces the replacement queue from
  18 to 12 without changing the total task count. The contract-surface audit
  has been refreshed for the new slate: 74 tasks have contracts and 76 still
  need them; artifact presence alone does not change calibration state.
- [x] Refresh the fail-closed next-binding queue after the six replacements.
  Of the 76 tasks without contracts, 11 need prompt/API alignment, six need
  operator resolution, 12 need the general config-binding adapter, 16 have
  exact configured-alias retry paths, and 31 have exact direct-root retry
  paths. The immediate batches contain two alignment tasks and two Spire
  operator-export checks. Large-state tasks remain separate and are retried
  only with smaller upstream configurations.
- [x] Complete the second transaction/storage and memory-reclamation GitHub
  search. The human-authored Succinct Atomic Swap model and the minimalstdlib
  lock-free skip-list reclamation model pass every strict source gate with
  unchanged configs. They are ready to replace two of the 13 registry slots;
  the registry count remains 13 until their packages and scored-slate
  replacements are committed. SQLite WAL transactions and a real-time double
  buffer also passed as quota-compatible reserves.
- [x] Import the exact Succinct Atomic Swap and minimalstdlib lock-free
  skip-list reclamation packages with pinned source files, configs, licenses,
  structured NL prompts, task rationales, and diagnostic source-smoke reports.
  Both package validators pass. All five skip-list configs pass the simple
  diagnostic. Atomic swap passes unchanged TLC without coverage, while the
  coverage-enabled diagnostic exceeds 120 seconds; this is recorded as
  evaluator overhead and not a semantic failure.
- [x] Add an independent-authorship source gate before official admission.
  Exact oracle commits co-authored by an evaluated model family, and fresh
  mirrors that hide the original path history, are contamination risks rather
  than benchmark sources.
- [x] Complete the second Byzantine and coordination GitHub search. Five
  sources passed file and runtime checks, but the authorship gate excludes
  Gemot, Navio, and Melissi because their exact TLA+ histories name Claude as a
  co-author; Elara hides its original history. Only the 2021 Alexander
  vector-clock source is admitted. Together with the two transaction and
  reclamation sources above, three of the then-13 open registry slots had
  strict replacements ready for import. Ten remain: six weak-memory, three
  Byzantine, and one coordination task.
- [x] Import the exact 2021 Alexander dual-write vector-clock package with its
  pinned CommunityModules dependency, two licenses, structured NL prompt, and
  rationale. Package and SANY checks pass. The diagnostic TLC run reproduces
  the upstream intended eventual-consistency counterexample with 325 generated
  and 201 distinct states; this is retained as a source result, not repaired.
- [x] Link simple diagnostic reports into the lifecycle registry. The TCP row
  now records package, SANY, original TLC, non-vacuity, and observed coverage
  separately. Required API now passes; required-action reachability remains an
  explicit `not_run` gate.
- [x] Generate TCP's source-backed observable interface and make exported
  configuration constants part of the general interface rule. TCP now exposes
  `A`, `B`, and substituted constant `Peers`; the same rule repaired five older
  generated interfaces. The generator remains fail closed and does not infer
  protocol semantics.
- [x] Add a fail-closed required-API diagnostic to the simple evaluator. It
  checks constants, variables, and action/operator name plus arity against the
  committed observable interface. TCP passes with 3 constants, 3 variables,
  19 actions, and 15 operators. This is a surface check only; required-action
  reachability and semantic correctness remain unproved.
- [x] Add the missing required-action reachability gate to the simple
  evaluator. It now unions exact TLC coverage counts across successful
  upstream configurations and compares them with the declared action names.
  On the seven fresh replacements, MongoDB, Venice, and both Scalecube tasks
  pass. Zcash and the two Pduarte tasks report specific unobserved action names.
  Those three results are diagnostic interface/config evidence, not semantic
  failures or official scores, and must be resolved before calibration can be
  accepted.
- [x] Apply the reachability gate mechanically to every selected task using
  the action counts already stored by its exact TLC coverage run. Sixteen tasks
  pass, 29 expose at least one unobserved required action, and 105 remain
  `not_run` because an interface, successful TLC run, or declared required
  action set is unavailable. This migration reruns no protocol and changes no
  official score; it makes the remaining surface work measurable.
- [x] Verify the required-API checker against all 47 automatically generated
  observable interfaces and their pinned upstream module sets. Every interface
  matches its source names and arities; this remains a static surface check.
- [x] Run the first eight-task source-ready simple-evaluator batch after the API
  checker landed. Seven upstream configurations pass package, SANY, TLC,
  non-vacuity, and required API. `asyncio-lock-cancel-holder-bug` correctly
  retains its configured temporal counterexample as a diagnostic TLC failure.
  No result contributes to semantic correctness.
- [x] Run TCP with Claude Code and Fable 5 seed 1 under the staged policy. The
  service connection closed after 613.658 seconds, 34,736 tokens, and two tool
  calls, before `Solution.tla` was produced. Record this as a hash-linked
  infrastructure error, not as an agent failure or semantic verdict.
- [x] Retry TCP with Claude Code and Fable 5 seed 2. The agent exceeded the
  250,000-token limit after 675.87 seconds and four tool calls without creating
  `Solution.tla`. Record this as an agent-side budget failure, separate from the
  seed-1 infrastructure failure and from semantic correctness.
- [x] The only untried strictly smaller configuration among 38 exact-retry
  candidates was Safra's upstream `EWD998Small.cfg` (`N = 3` instead of 4).
  Its missing CommunityModules closure was recovered byte-for-byte; both
  directions then remained SANY-clean timeouts at 60 and the maximum audited
  120 seconds, reaching about 4.7 million distinct states with growing queues.
  No semantic verdict or contract is claimed.
- [x] Import four additional upstream-only replacement candidates with exact
  configs, licenses, references, rationale docs, and source-smoke evidence:
  an MPMC condition-variable queue (10 distinct states), client-centric
  2PL/2PC (49,884), MVCC termination (56,585), and Bully election (about
  129,800). The first three are quota-matched ready replacements. Keep Bully
  as a reserve because its upstream `RandomSubset` makes the explored graph
  vary between runs; do not repair or rewrite that transition semantics.
- [x] Complete a fresh parallel GitHub search over consensus, reconfiguration,
  membership, clocks, storage, and replication repositories. Forty-nine fresh
  repositories or source surfaces received deep review. Seven exact-ready
  surfaces across six independent lineages remain as import candidates: a
  pre-AI Zcash block-synchronization model, two linked Scalecube election
  surfaces, vector clocks, refined gossip, MongoDB secondary range deletion,
  and Venice LeapFrog divergence detection. The two Scalecube surfaces count
  as one lineage. Direct Raft, Chatmail membership, Venice leader-follower,
  and Raft LeaseGuard sources exceeded the unchanged 600-second limit and were
  rejected without reducing their upstream scopes. At audit time these
  candidates did not reduce the 12 replacement slots because they were not
  yet imported and validated.
- [x] Import the pre-AI Zcash block-synchronization candidate with its exact
  MIT-licensed root, three dependencies, finite config, README, and source
  hashes. The simple diagnostic passes package, SANY, TLC, required API,
  observed action coverage, and basic non-vacuity with 1,927 generated and 727
  distinct states. Required-action reachability and semantic calibration
  remain explicit TODOs; this import is not yet in the scored slate.
- [x] Import four exact-ready reconfiguration and clock surfaces: Scalecube
  dynamic self-electing quorum, its linked static lease base, bounded vector
  clocks, and refined fair-channel gossip. All four keep the exact licensed
  root, config, documents, and checked properties. Their simple diagnostics
  pass package, SANY, TLC, required API, observed coverage, and basic
  non-vacuity. The largest explores 614,330 distinct states. The two Scalecube
  surfaces count as one lineage. Required-action reachability, semantic
  binding, and scored-slate placement remain TODOs.
- [x] Import MongoDB secondary range-deletion safety and Venice LeapFrog
  divergence detection with their exact roots, dependencies, finite configs,
  documentation, license evidence, and source hashes. Both simple diagnostics
  pass all currently implemented source-ready gates. MongoDB is a 39-state
  anchor with all seven declared actions observed; Venice explores 52,917
  distinct states with both declared actions observed. Semantic binding and
  scored-slate placement remain TODOs.
- [x] Insert all seven fresh imports into the exact 150-task scored slate.
  They replace three invalid Dfinity configurations, Kafka replication,
  Kraft pull-Raft, Kraft reconfiguration, and Raft add/remove reconfiguration.
  The slate now selects 150 of 196 committed packages, retains four reserves,
  and records 42 retired packages. The domain allocation remains 88
  distributed and 62 concurrent tasks. Semantic lifecycle counts are refreshed
  only after this slate revision is committed.
- [x] Refresh the scored property and contract queues after the seven source
  replacements. All 150 selected tasks still have a meaningful configured
  upstream property. Seventy-five have contracts and 75 still need exact
  bindings. The remaining contract queue is 8 prompt alignments, 10 config
  bindings, 5 operator resolutions, 18 configured aliases, and 34 direct-root
  bindings.
- [x] Remove the seven retired source defects from the active diagnostic
  disposition registry. The selected set now has 43 non-clean source
  diagnostics: 6 expected counterexamples, 16 general adapters, 16
  high-resource retries, 4 source defects, and 1 pinned-tool incompatibility.
  The last two classes define the remaining five replacement slots.
- [x] Refresh the per-task lifecycle after the replacements. Source runtime
  verification rises from 100 to 107 tasks; 43 remain bounded-config-only.
  Simple diagnostics are partial for 107 and fail for 43, with required-action
  reachability still explicitly `not_run` for all 150. Exact bindings remain
  53, contracts remain 75, replacement searches fall from 12 to 5, and zero
  tasks are officially eligible.
- [x] Create strict exact-config bindings for the two Pduarte tasks. Refined
  gossip passes both directions with 10,108 distinct states; vector clocks
  passes both directions with 563,212 distinct states. Their source simple
  diagnostics still do not observe `Send` and `Receive`, respectively, so the
  mechanical bindings are valid but calibration acceptance remains blocked by
  required-action reachability.
- [x] Create strict bindings for Venice LeapFrog and Scalecube static lease
  election. Venice passes both directions with 52,917 distinct states while
  preserving its two exact source state constraints. Static lease passes both
  directions with 12,333 distinct states. Dynamic self-electing quorum is
  SANY-clean but times out in both directions at the audited 120-second retry;
  it remains high-resource infrastructure work and is not promoted.
- [x] Create strict bindings for MongoDB range deletion and Zcash block
  synchronization. MongoDB passes both directions with 39 distinct states.
  Zcash passes both with 727 after a general fail-closed adapter learned to
  bind a config constant to a nullary operator exported by a pinned reachable
  module. The Zcash unsupported-shape and stale-image attempts remain frozen
  before the strict passing report. Zcash semantic identity is valid, but its
  required-action reachability diagnostic still blocks calibration acceptance.
- [x] Refresh all lifecycle records after the six new exact bindings. The
  scored slate now has 81 semantic contracts, 69 tasks without contracts, and
  58 validated exact-config identity bindings. The simple evaluator records
  required-action reachability as 16 pass, 29 fail, and 105 not run. Isolated
  reachability failures stay diagnostic-only and do not become source defects.
  Source runtime readiness remains based on package, SANY, and TLC execution.
  Five source replacements and all 150 calibration decisions remain open.
- [x] Bind the SafeAtomic checksum-sidecar and Minimalstdlib lock-free skip-list
  tasks to their exact upstream configurations. SafeAtomic passes both
  directions with 259 distinct states and depth 9. The skip-list passes both
  directions with 12,487 distinct states and depth 55. Prompt changes only
  replace vague API text with exact names and arities from the pinned source;
  no protocol behavior, property, or finite scope was added.
- [x] Refresh lifecycle records after these two concurrent bindings. The
  authoritative registry now records 83 contracts, 67 tasks without contracts,
  60 exact mechanical bindings, 60 exact bidirectional identity passes, five
  replacement searches, and zero tasks eligible for official scoring.
- [x] Bind three more direct-root tasks under their exact upstream finite
  configs. The MPMC condition-variable queue passes both directions with 10
  distinct states, SafeAtomic visibility with 15, and Wasp consensus-journal
  recovery with 66,240. All six directional checks pass. Only evaluator
  metadata and source-grounded calibration notes are added.
- [x] Add reusable fail-closed config adapters for balanced multiline finite
  literals, parameterized exported substitutions, bounded expression names,
  and copied exact operator dependencies. Write-through cache refinement then
  passes both directions with 5,196 distinct states. Dfinity governance and
  CCF abstract consensus cross setup but time out at 60 seconds in both
  directions, so they remain neutral infrastructure work.
- [x] Bind three further direct-root tasks. Simple resource allocation passes
  both directions with 400 distinct states, one-shot chain replication with
  36,774, and scheduling resource allocation with 1,690. Exact pinned configs
  and full declared state are preserved.
- [x] Bind two configured-alias tasks. Resource-allocator refinement passes
  both directions with 1,690 distinct states, and nonblocking atomic commit
  with 4,284. Succinct atomic swap times out at 60 seconds in both directions
  and remains unpromoted and semantically unassessed.
- [x] The fast-fill phase is complete: all 150 selected tasks are source-ready
  and all source-ineligible placeholders are replaced. Run the first complete
  pass@1 immediately after all exact semantic bindings are validated, and
  strengthen or replace tasks only in response to measured eligible results.
- [x] Complete another GitHub-wide search for the five remaining source
  defects. VoteProof, CCF single-node consistency, Turso SQLite transactions,
  and cactus-rt double buffer are release-ready exact sources. MongoDB replica
  reconfiguration passes unchanged but remains a private lead because its
  wrapper/config redistribution terms need review. Import the four ready
  sources now and continue searching for one licensed fifth replacement.
- [x] Fill the last search gap with the official TLA+ Examples Nano blockchain
  model. Its exact small config passes unchanged with 3,003 distinct states
  and checks the protocol-specific safety invariant. The source has an MIT
  project license and January 2023 history. Use it instead of the unresolved
  MongoDB license lead.
- [x] Import the exact Turso SQLite WAL transaction surface. The package keeps
  the pinned MIT license, source, config, and documentation. Its generous
  unchanged diagnostic passes with 1,750,336 distinct states, all five
  configured invariants, and all seven required actions reached. Semantic
  binding and scored-slate replacement remain TODOs.
- [x] Import the exact cactus-rt real-time double-buffer surface. The package
  keeps the pinned MPL-2.0 license, implementation documentation, TLA+ root,
  and config. Its generous unchanged diagnostic passes with 4,904 distinct
  states and all twelve required leaf actions reached. Semantic binding and
  scored-slate replacement remain TODOs.
- [x] Import Byzantine Paxos VoteProof and CCF single-node consistency from
  exact pinned upstream files. VoteProof exhausts 6,962 distinct states; its
  translated composed procedure lacks a named TLC coverage count, which stays
  diagnostic-only. CCF exhausts 63,449 distinct states in its positive config
  and reproduces the exact 34-state witness in its upstream negative-control
  config. Both packages include what/why docs and immutable source links.
- [x] Import the exact TLA+ Examples Nano blockchain small model. All five
  source files match pinned commit `47b0e2cc` byte for byte. The unchanged
  upstream config passes SANY, TLC, required-API, basic non-vacuity, and
  `Next` reachability diagnostics with 3,003 distinct states at depth 7. The
  package includes source links and what/why docs. Semantic binding and the
  scored-slate replacement remain TODOs.
- [x] Insert the five final audited sources into the exact 150-task slate.
  They replace EWD426, the spanning checker, and three VSR surfaces that could
  not meet the unchanged-source runtime requirements. The authoritative set is
  now 86 distributed and 64 concurrent tasks from 201 committed packages,
  with four reserves and 47 retired packages. This is an explicit
  readiness-first deviation from the initial 90/60 target. Aggregate property
  and semantic lifecycle regeneration remains the next milestone.
- [x] Regenerate the property and contract queues for the final slate. All 150
  tasks retain meaningful upstream checks. A general fail-closed adapter admits
  embedded `TLC!Assert` checks only when an exact pinned run has positive
  coverage on the exact assertion line; cactus has two such reached checks.
  The selected set has 87 contracts and 63 remaining bindings. The next queue
  contains 48 distributed and 15 concurrent tasks. Semantic lifecycle refresh
  remains separate because it reads only committed audit inputs.
- [x] Refresh the per-task lifecycle registry from the committed final-slate
  audits. It records 68 exact mechanical bindings, 19 present but unvalidated
  bindings, and 63 absent bindings. All 150 replacement states are now
  `not_needed`; all 150 calibration decisions remain `not_started`; official
  eligibility remains zero. Simple diagnostics report 17 pass, 66 partial,
  and 67 fail, but these values remain diagnostic-only.
- [x] Bind CCF single-node consistency to its exact positive upstream surface.
  The unchanged `MCSingleNode.cfg` passes both behavioral directions with
  152,006 generated states, 63,449 distinct states, and depth 15. The separate
  commit-reachability config remains an expected 34-state negative control.
  The full hash-linked identity report is stored inside the task package.
  Aggregate contract and lifecycle refresh remains the next milestone.
- [x] Bind cactus double-buffer and Turso SQLite WAL to their exact upstream
  configurations. Cactus passes both directions with 4,904 distinct states at
  depth 48. Turso passes both directions with 1,750,336 distinct states at
  depth 24; its config-only model values use the general audited adapter.
  Both task packages retain their full diagnostic-only identity reports.
  Aggregate contract and lifecycle refresh remains separate.
- [x] Make exact identity evidence task-local and fail-closed. The lifecycle
  builder accepts `exact-source-identity.json` only when it names its enclosing
  task, contains one task, and declares audited exact-config semantics. CCF,
  cactus, and Turso use this form. Cactus and Turso were rerun after the first
  reports lacked the exact-config attestation bit; the corrected reports keep
  the same passing state graphs and now satisfy the admission rule.
- [x] Add two general exact-config adapters and bind Nano blockchain and
  Byzantine Paxos VoteProof. The first adapter recovers multiline
  parameterized operator bodies and their exact dependency closure; Nano passes
  both directions with 3,003 distinct states at depth 7. The second accepts
  valid TLA+ infix formals while refusing to copy them as identifier-only scope
  helpers; VoteProof passes both directions with 6,962 distinct states at depth
  14. Neither adapter rewrites upstream source, configuration, or protocol
  semantics. Both tasks retain task-local exact reports.
- [x] Refresh the final binding queue after the five new exact tasks. The
  selected set has 92 contracts and 58 tasks left: 45 distributed and 13
  concurrent. The queue contains seven prompt-alignment cases, five config
  adapter gaps, five operator-resolution gaps, 15 configured-alias retries,
  and 26 direct-root retries. Thirty-six high-confidence surfaces remain
  without contracts.
- [x] Refresh the task lifecycle from the committed task-local identity
  reports. It records 73 exact bindings, 19 present but unvalidated contracts,
  and 58 absent contracts. Exact identity states are 73 pass, four evaluator
  infrastructure cases, nine legacy results needing exact-config review, and
  64 not run. Calibration remains `not_started` for all 150 tasks.
- [x] Probe two more direct-root tasks without weakening their scopes.
  Scalecube self-electing quorum is SANY-clean but both exact five-node
  directions exceed 60 seconds and remains unpromoted. Bully leader election
  exposes a general evaluator limitation: two module instances make different
  valid `RandomSubset` Java-override choices, so pointwise initial-state
  equality is unsound. Both failures are stored as task-local probes and
  statuses; neither is counted as a semantic mismatch or exact binding.
- [x] Probe the exact upstream configurations for asynchronous Byzantine
  agreement and Bosco without weakening their scopes. Both use the upstream
  `N = 4`, `T = 1`, `F = 1` configuration and pass SANY in both directions.
  Both directions remain incomplete after 120 seconds: ABA reaches about 27
  million generated states and 2.05 million distinct states, while Bosco
  reaches about 489 thousand generated states and 101 thousand distinct
  states. The task-local evidence is stored as diagnostic probes with explicit
  `exact_config_timeout` status. Neither task has been promoted or counted as
  an exact binding.
- [x] Add narrow source adapters for two pinned Paxos artifacts and keep both
  outcomes fail-closed. The parser now stops at the first balanced outer-module
  terminator, preserves a valid PlusCal-generated numeric-leading state name,
  and resolves `Cardinality` only through an exact reachable `EXTENDS
  FiniteSets` edge. Byzantine Paxos consistency proof and Disk Paxos both pass
  SANY in both directions but exceed the unchanged 120-second finite-evaluator
  limit. They retain diagnostic probes and explicit timeout statuses, with no
  promoted contract, configuration, or interface.
- [x] Bind the Serverbox task scheduler with its unchanged upstream finite
  configuration. Both exact behavioral directions finish with 2,240,171
  distinct states at depth 59, in 90.93 and 94.59 seconds. The prompt,
  semantic contract, constants, observable state, `Init`, and `Next` match the
  pinned upstream model. This is an exact binding, not a calibration decision.
- [x] Bind the related Ubisoft task scheduler independently rather than
  inferring equivalence from its lineage. Both exact directions finish with
  1,761,885 distinct states at depth 46, in 73.59 and 73.88 seconds. Its
  contract and finite configuration match its own pinned upstream files. This
  is also an exact binding and remains a calibration TODO.
- [x] Refresh the contract queue and task lifecycle after the Serverbox
  promotion. The scored slate now has 93 contracts and 57 missing contracts:
  45 distributed and 12 concurrent. It has 74 exact bindings, 19 present but
  unvalidated bindings, and 57 absent bindings. Exact identity states are 74
  pass, four evaluator-infrastructure cases, nine legacy results needing
  exact-config review, and 63 not run. Calibration remains `not_started` for
  all 150 tasks.
- [x] Refresh the lifecycle again after Ubisoft and the two Paxos adapters.
  The scored slate now has 94 contracts and 56 missing contracts: 45
  distributed and 11 concurrent. It has 75 exact bindings, 19 present but
  unvalidated bindings, and 56 absent bindings. Exact identity states are 75
  pass, four evaluator-infrastructure cases, nine legacy results needing
  exact-config review, and 62 not run. The next queue contains six prompt
  alignments, four config-adapter gaps, five operator-resolution gaps, 16
  configured-alias retries, and 25 direct-root retries. Calibration remains
  `not_started` for all 150 tasks.
- [x] Probe four more unchanged upstream configurations and keep every timeout
  fail-closed. Poison-apple blocking queue exceeds 120 seconds in both
  directions after finding more than 6.4 million distinct states. PingCAP Raft
  merge and standard Raft exceed 60 seconds in both directions. Joint-consensus
  Raft exceeds both the first 60-second probe and the audited 120-second retry,
  reaching about 480 thousand distinct states while still growing. All eight
  directions are SANY-clean. Each task now has a task-local probe, explicit
  timeout status, exact prompt API, pinned source links, and regression tests.
  None has a promoted contract or contributes to semantic correctness.
- [x] Audit the configured-Spec bindings for Raft-fsync and pull-Raft variant
  2. Both exact directions are SANY-clean and exceed 60 seconds under their
  unchanged configurations; earlier audited evidence also records 120-second
  timeouts in both directions. Their prompts now enumerate the pinned source
  API and only the invariants enabled by each exact configuration. Both remain
  unpromoted with explicit timeout status and regression coverage.
- [x] Refresh the derived contract and lifecycle registries from committed
  evidence. Exact prompt alignment raises high-confidence declared surfaces
  from 35 to 39, while the binding total correctly remains 75 exact, 19
  present-unvalidated, and 56 absent. The lifecycle also links the new Fable 5
  resource-limit diagnostic. Calibration remains `not_started` for all 150
  tasks.
- [x] Refresh observable interfaces and lifecycle state after the ArmoniK,
  KAME, and synchronous-termination evidence milestones. The interface audit
  now covers 107 contract-bearing packages: 49 automatic exact, 19 preserved,
  and 39 unresolved. Exact identity passes increase from 75 to 76. Mechanical
  bindings remain 75 exact, 19 present but unvalidated, and 56 absent;
  calibration remains `not_started` for all 150 and official eligibility
  remains zero. The calibration policy builder now requires protocol-mutant
  discrimination, matching the frozen decision schema.
- [x] Fix task-local exact-report precedence in the global finite-dossier
  generator. Selection now prefers a valid committed task-local identity,
  then an exact path-and-hash report already pinned by a committed dossier,
  then one unique registry pass. Ambiguous history remains fail-closed. The
  refresh raises generated exact dossiers from 58 to 82 across 108 contract
  packages, adds 22, and removes none; 8 remain ambiguous, 12 lack evidence,
  and 6 are rejected as non-exact.
- [x] Make all five earlier projected-trace batch registries immutable
  historical snapshots. Their validators no longer recompute selection from
  today's larger task inventory or compare historical tool hashes with current
  source files. They still verify the committed registry bytes, frozen
  selection and ranking, result reconciliation, exact trace-evidence hashes,
  exhausted-graph metadata, and cumulative batch composition. Refresh and
  overwrite operations now fail closed and require a new batch version.
- [x] Promote six safe frozen exact graphs into task-local trace evidence:
  asyncio lock cancellation, B-tree key/value operations, KAME chunk recycle,
  KAME orphan-chain adoption, KayaDB WAL recovery, and a reusable thread
  barrier. Each package now has the unchanged exhausted graph, 20
  action-covering positive traces, 20 machine-derived negative traces, and
  source-linked required-action reachability. The batch registry records all
  19 rejected frozen bases and their fail-closed reasons. This evidence is
  diagnostic only; candidate replay and the remaining calibration gates are
  still required, and every official pass remains null.
- [x] Complete candidate-facing trace replay for the reusable six-thread
  barrier. The exact header-only candidate admits all 20 positive traces and
  rejects all 20 negative traces under the unchanged `N = 6` scope. Replay is
  network-disabled and records the pinned image, TLA+ JAR, and every source,
  config, identity, dossier, and trace-basis hash. The shared trace monitor now
  ignores quoted strings when finding model-value atoms and accepts upstream
  atoms such as `Task1`. This remains diagnostic evidence; other calibration
  gates and reviews are pending.
- [x] Complete exact candidate-facing trace replay for KayaDB WAL crash
  recovery. A reusable nullary-action adapter derives its 40 witnesses only
  from the committed exact graph and fails closed on parameterized actions.
  The header-only candidate admits all 20 positive traces and rejects all 20
  negative traces with no timeout under the unchanged finite scope. Replay
  uses the current pinned image, 8 CPUs, 16 GiB, and the pinned TLA+ JAR.
  Properties, mutants, robustness, and reviews remain pending, so official
  correctness is null.
- [x] Recheck the asyncio lock-cancel-holder task under the current exact-config
  policy. The unchanged source, configured `Spec`, finite constants, state
  constraint, and action constraint pass both behavioral directions with
  1,586 generated states, 295 distinct states, and depth 8. The frozen report
  is diagnostic and keeps `official_pass: null`.
- [x] Promote the committed asyncio exact-config report into the task package
  without replacing its existing contract or finite configuration. A reusable
  fail-closed promoter now requires a committed single-task bidirectional pass,
  exact configured semantics, current source/config hashes, and null official
  claims. The task-local identity is byte-identical to the frozen report. Its
  finite dossier and lifecycle registry still need the new identity reference.
- [x] Rebuild the asyncio finite dossier from the committed task-local identity.
  Its gold evidence now points to the exact-config report in the task package,
  and the recorded source/candidate counts match the new frozen run. The global
  dossier audit is deterministic and no other task dossier changed. Lifecycle
  regeneration remains the next derived-state step.
- [x] Refresh lifecycle state after the asyncio exact promotion. The scored set
  now records 77 exact bindings, 18 present but unvalidated bindings, and 55
  absent bindings. Exact-config identity passes rise to 77 and legacy passes
  needing current-policy review fall to eight. Calibration acceptance and
  official eligibility remain zero.
- [x] Replay all asyncio lock-cancel-holder trace evidence against its newly
  promoted exact candidate. The unchanged header-only candidate admits 20 of
  20 positive traces and rejects 20 of 20 negative traces under the pinned
  finite configuration. All 40 records are machine validated and bind the
  current task-local identity, dossier, source closure, trace bases, image, and
  TLA+ JAR hashes. Mutants, source properties, robustness, and reviews remain
  separate pending gates; official correctness stays null.
- [x] Recheck the fixed asyncio canceled-waiter task under the current
  exact-config policy. Both behavioral directions exhaust 324 generated and
  116 distinct states at depth 7 under the unchanged upstream configuration.
  The diagnostic exact pass is frozen with `official_pass: null`; task-local
  identity and dossier promotion remain mechanical follow-up work.
- [x] Promote the fixed asyncio canceled-waiter exact report task-locally with
  the reusable committed-report validator. The copied identity is byte-exact;
  the source, contract, configuration, and protocol behavior are unchanged.
  Its finite dossier and lifecycle state remain the next derived updates.
- [x] Rebuild the fixed asyncio task's finite dossier from its committed local
  identity and refresh the global dossier audit. Only this task dossier changes;
  it now records the exact 116-state run and local identity hash. Lifecycle
  regeneration remains pending.
- [x] Refresh lifecycle state after the fixed asyncio promotion. Exact bindings
  rise to 78, present-but-unvalidated bindings fall to 17, and legacy identity
  reviews fall to seven. The 55 absent bindings, zero accepted calibrations,
  and zero officially eligible tasks are unchanged.
- [x] Review Byzantine Paxos consensus under exact-config rules and preserve the
  result as evaluator infrastructure. Its configured temporal behavior is not
  in the evaluator's supported canonical `Init /\ [][Next]_vars` form, so no
  behavioral direction is claimed and no semantic failure is recorded. A
  general temporal-composition adapter or a quota-matched replacement is
  required; the upstream formula is not rewritten by hand.
- [x] Recheck KAME microscopic chunk recycling under current exact-config rules.
  Both directions exhaust 12,539 generated and 3,922 distinct states at depth
  19 using the unchanged source and finite configuration. The result is a
  diagnostic pass with null official correctness; task-local identity and
  dossier promotion are the next mechanical steps.
- [x] Promote the committed KAME recycle exact report task-locally. The identity
  is byte-identical to its frozen report and passes the reusable source/config
  validation. No source, transition, contract, or finite scope changed; dossier
  and lifecycle regeneration remain pending.
- [x] Rebuild the KAME recycle finite dossier from the committed local identity
  and refresh the global dossier audit. Only this task dossier changes; its
  exact 3,922-state evidence is now task-local. Lifecycle refresh remains next.
- [x] Refresh lifecycle state after the KAME pass and Byzantine adapter stop.
  Exact bindings rise to 79, present-but-unvalidated bindings fall to 16,
  current-policy legacy reviews fall to five, and evaluator-infrastructure
  identities rise to five. Absent bindings remain 55; no calibration or
  official-score claim is made.
- [x] Recheck ScaleCube static-lease election under current exact-config rules.
  The unchanged source and finite configuration pass both directions with
  792,348 generated states, 12,333 distinct states, and depth 10. The result is
  diagnostic-only and null-scored; local identity and dossier promotion remain
  mechanical follow-up work.
- [x] Promote the committed ScaleCube exact report into the task package. The
  byte-identical local identity passes the reusable source/config checks and
  changes no protocol semantics or finite scope. Dossier and lifecycle refresh
  remain pending.
- [x] Rebuild the ScaleCube finite dossier from its committed local identity and
  refresh the global dossier audit. Only this task dossier changes and now
  records the exact 12,333-state evidence. Lifecycle refresh remains next.
- [x] Recheck poison-pill blocking queue under current exact-config semantics.
  Both directions exhaust 5,005,559 generated and 977,598 distinct states at
  depth 15 under the unchanged upstream scope. The source-grounded configured-
  specification adapter succeeds; the report remains diagnostic-only and
  null-scored. Task-local identity and dossier promotion remain follow-up work.
- [x] Promote the poison-pill exact report into its task package. The local
  identity is byte-identical to the committed report and passes the reusable
  source/config checks without changing the queue model or its finite scope.
  Dossier and lifecycle refresh remain pending.
- [x] Rebuild the poison-pill finite dossier from the committed task-local
  identity and refresh the global dossier audit. Only this task dossier changes;
  it now records the exact 977,598-state result. Lifecycle refresh remains next.
- [x] Refresh lifecycle after the ScaleCube and poison-pill promotions. Exact
  bindings rise to 81, present-but-unvalidated bindings fall to 14, and only
  three legacy identity passes still need current-policy review. The five
  evaluator-infrastructure cases and 55 absent bindings are unchanged.
- [x] Review CCF multi-node consistency under current exact-config rules and
  stop at evaluator infrastructure. The selected root inherits observable
  variables `history` and `ledgerBranches`, but the current candidate-surface
  validator only accepts root-local declarations. No direction is compared and
  no semantic failure is claimed. This needs a general inherited-variable
  adapter or a source replacement, not a hand-written protocol repair.
- [x] Probe Bully leader election as a no-contract binding candidate and stop
  fail-closed. The upstream `Randomization` operator makes two header-identical
  module instances choose different initial failed-peer sets inside the same
  comparison wrapper, so exact source identity is not assessable. The report is
  evaluator infrastructure, not a semantic mismatch or model score. Replace
  this slot unless a general sound adapter can preserve the upstream behavior.
- [x] Probe the four-processor Dijkstra mutex wrapper and stop at the same
  inherited-variable infrastructure boundary as CCF. Root `MC.tla` inherits
  `b`, `c`, `k`, `pc`, and `temp`; the current text-only root check cannot
  certify them, so no behavioral comparison or semantic verdict is recorded.
  The general module-closure adapter is active work; no local declaration is
  added to the upstream model.
- [x] Recheck CF1S one-step crash consensus under current exact-configuration
  rules. Both behavioral directions exhaust 24,495,606 generated and 2,057,174
  distinct states at depth 25 under the unchanged source and finite scope. The
  result is diagnostic-only and remains null-scored. Task-local identity and
  dossier promotion are the next mechanical steps.
- [x] Promote the CF1S exact result into its task package and rebuild its finite
  evaluation dossier. The task-local identity is byte-identical to the
  committed strict report, and the dossier pins the same 2,057,174-state graph
  in both directions. This changes no protocol transition or finite scope and
  does not make the task officially eligible.
- [x] Review Practical SMR MultiPaxos under current exact-configuration rules
  and stop at evaluator infrastructure. Its model-checking root inherits the
  required observable variables from `MultiPaxos.tla`; the root-local surface
  check rejects them before either behavioral direction runs. Source, finite
  configuration, and identity-candidate hashes remain unchanged, and no model
  failure or score is recorded. The general inherited-state adapter must be
  applied before retrying this task.
- [x] Add a general fail-closed inherited-state adapter. Semantic evaluation
  now collects variables only from pinned modules reachable from the selected
  root through `EXTENDS` or `INSTANCE`, and rejects missing modules, ambiguous
  module names, and duplicate variable owners. Generic tests and the real CCF
  header-only identity regression pass. A temporary unchanged-source CCF run
  then passes both directions with 1,546,226 distinct states at depth 15.
- [x] Support valid TLA+ module names with a numeric prefix, such as the pinned
  upstream `2PCwithBTM`, while continuing to reject purely numeric names and
  keeping operator, constant, and action identifiers under their narrower
  grammar. Header-only identity generation remains reversible and tested.
- [x] Apply the same numeric-prefix grammar to the contract-scaffolding parser
  and refresh its scored-slate audit. It now supports 149 of 150 selected roots,
  records 97 contract mappings, and leaves 53 tasks without contracts. The one
  unsupported root remains explicit rather than guessed.
- [x] Keep the full source closure when an exact configuration has no same-stem
  TLA+ wrapper. Sibling-wrapper filtering now activates only when the selected
  configuration really has such a wrapper. The Practical SMR MultiPaxos
  package is the regression case, so its inherited root is no longer silently
  removed from the source inventory.
- [x] Preserve source-reachable dependencies even when they share the stem of a
  different configuration. The probe driver now follows the active wrapper's
  pinned `EXTENDS` and `INSTANCE` closure before filtering unrelated sibling
  wrappers. Phantom RCU is the regression case; missing and ambiguous module
  resolution still fails closed.
- [x] Rebuild the network-disabled evaluator from committed source after the
  inherited-state, numeric-module, and source-closure fixes. Both local tags
  now resolve to image digest `sha256:63ec3d7da86974f6637a55bc2d79dc583123bb11b20437b6ee5ddad221b7b03e`.
- [x] Recheck CCF multi-node consistency on the rebuilt evaluator. Both exact
  behavioral directions now pass, each exhausting 5,442,490 generated and
  1,546,226 distinct states at depth 15 in about 54--55 seconds. The prior
  infrastructure result is resolved; the new report remains diagnostic-only
  and null-scored until full calibration.
- [x] Promote the CCF exact pass into its task package and rebuild its finite
  evaluation dossier. The task-local identity is byte-identical to the strict
  committed report and pins the same graph in both directions. No upstream
  source or finite scope changes, and official correctness remains unset.
- [x] Retry Dijkstra four-process mutex after the inherited-state fix. SANY now
  accepts both generated wrappers, proving the earlier adapter blocker is
  resolved, but both directions reach the unchanged 60-second limit while TLC
  is still exploring. This is a neutral timeout with no semantic or official
  verdict; the allowed 120-second infrastructure retry is running.
- [x] Finish the audited 120-second Dijkstra retry. Both directions remain in
  breadth-first exploration after more than 3.3 million distinct states and
  time out cleanly, so no semantic verdict is assigned. Under the dataset
  selection rule, this slot now needs a quota-matched ready upstream source;
  we do not invent a smaller scope or extend the oracle limit.
- [x] Replace the timed-out four-process Dijkstra slot with the ready upstream
  Phantom RCU memory-safety task. The scored slate remains exactly 150 tasks
  and 64 concurrent tasks. The replacement uses an MIT-licensed pinned source,
  its unchanged upstream configuration, and an existing two-way exact pass of
  311,988 distinct states in about 13 seconds. Mutual exclusion moves from 16
  to 15 tasks and memory reclamation from 6 to 7, closer to the target mix.
- [x] Recheck selected Phantom RCU under strict exact-configuration semantics.
  Both directions pass with 1,369,630 generated and 311,988 distinct states at
  depth 56 in about 12.7--12.8 seconds. The unchanged upstream scope is two
  sections, two operations, and two threads. The report remains null-scored
  until task-local promotion and full calibration.
- [x] Promote Phantom RCU v2 into its selected task package and rebuild its
  finite evaluation dossier. The identity is byte-identical to the committed
  strict report, and the dossier pins both 311,988-state directions. Official
  correctness remains unset pending the remaining semantic gates and reviews.
- [x] Refresh the global finite-dossier audit after Phantom RCU promotion. The
  audit now resolves the selected replacement through its committed task-local
  identity and no longer relies on the older registry-level report.
- [x] Refresh the upstream-property audit for the final replacement slate. Of
  150 selected tasks, 149 configure a meaningful safety or temporal property.
  Phantom RCU configures only `TypeOk`, so it remains the one explicit manual-
  review case even though its complete finite behavioral identity passes.
- [x] Mechanically bind the Alexander dual-write/vector-clock task from its
  pinned upstream root and exact configuration. Both behavioral directions
  exhaust 526 generated and 201 distinct states at depth 17. No transition,
  property, constant, or scope is added or repaired. The result remains a
  diagnostic exact-source pass with no official score.
- [x] Generate the Alexander task's semantic contract and finite configuration
  directly from its committed exact report. Both files match the promoter's
  dry-run plan byte-for-byte. They add only the mechanical observable binding
  and exact constants needed for task-local identity promotion.
- [x] Promote the Alexander exact pass into its task package and build its first
  finite evaluation dossier. The local identity is byte-identical to the
  committed report and records the same 201-state graph in both directions.
  Official correctness remains unset until the remaining calibration gates and
  reviews are complete.
- [x] Recheck Practical SMR MultiPaxos after the inherited-state and source-
  closure fixes. Both exact directions now pass with 6,478,046 generated and
  2,062,561 distinct states at depth 28 in about 94--96 seconds. The result is
  diagnostic-only and remains null-scored pending full calibration.
- [x] Repeat Practical SMR MultiPaxos with strict configured-spec preservation.
  The evaluator mechanically resolves upstream `Spec` to `Init` and `Next`
  through the pinned module closure, preserves the exact finite configuration,
  and reproduces the same 2,062,561-state graph in both directions. This v3
  report is now eligible for task-local identity promotion, not official score.
- [x] Restore the Practical SMR task-local finite configuration to the exact
  bytes recorded by v3. The only change is the upstream trailing space after
  `CONSTANTS`; before the required final newline, its bytes match the
  mechanically extracted scope. No constant, value, transition, property, or
  scope changes.
- [x] Normalize the Practical SMR sidecar with the single final newline required
  by the dossier format. The semantic content remains byte-for-byte the strict
  report's extracted scope; this resolves only the package serialization gate.
- [x] Promote Practical SMR MultiPaxos v3 into its task package and build its
  finite evaluation dossier. The identity is byte-identical to the committed
  strict report and records both 2,062,561-state directions. Official
  correctness remains unset; the global dossier audit refresh is separate.
- [x] Refresh the global finite-dossier audit after the Practical SMR promotion.
  The audit now selects the committed task-local v3 identity and dossier rather
  than treating multiple historical reports as ambiguous.
- [x] Promote the KAME separate-counts orphan-chain exact identity and extract
  its first bounded semantic evidence without changing the upstream model or
  scope. The unchanged graph has 1,944 distinct states, 7,299 labelled edges,
  and depth 14. All eight source `Next` actions are reachable. The package now
  contains 20 positive traces and 20 negative traces mechanically selected
  from absent final edges. This is diagnostic calibration evidence only;
  safety, liveness, mutants, robustness, and reviews remain required.
- [x] Extend KAME separate-counts with candidate replay and source-authored
  property controls. The exact candidate admits 20 of 20 positive traces and
  rejects 20 of 20 negative traces. The unchanged safety and liveness configs
  both exhaust 1,944 states; the upstream live-removal control produces its
  expected `Inv_NoBadRelease` counterexample. All six abstract-node
  permutations preserve the graph counts. The dossier passes 9 of 12 checks
  and remains unaccepted: only one of 12 required source-grounded mutants is
  available, no upstream unfair control or alternate scope exists, and both
  reviews are missing.
- [x] Complete candidate-facing trace replay for the synchronous termination
  abstraction. The exact header-only candidate admits all 20 positive traces
  and rejects all 20 negative traces under the unchanged `N = 7` scope. Replay
  is deterministic, network-disabled, and uses mechanically derived action
  arguments. The fail-closed dossier now passes 10 of 12 machine checks. It is
  still not accepted because fairness discrimination and an alternate finite
  scope are unsupported by the pinned source, and two reviews are missing.
- [x] Extract the first exact ArmoniK TaskProcessing1 trace evidence from the
  unchanged upstream source and configuration. Its full-state graph has 216
  states and 1,122 labelled edges at depth 6. All eight source actions are
  reachable. Twenty positive traces cover every action, and 20 negative traces
  use mechanically selected absent final edges. These files remain diagnostic
  evidence with `official_pass` unset; candidate replay, properties, mutants,
  robustness, and reviews are still required.
- [x] Promote the validated ArmoniK identity into a task-local semantic
  contract and exact finite configuration. The contract records the audited
  `FiniteSets` export for `IsDenumerableSet <- IsFiniteSet`; it does not alter
  the pinned upstream source, transition relation, or `Task = {t, u, v}`
  scope. Aggregate lifecycle counts must be refreshed after this commit.
- [x] Complete the first joined ArmoniK calibration dossier. The exact
  header-only candidate passes all 40 trace replays. Source and candidate both
  exhaust 216 states and 1,122 labelled edges; `TypeOk` and all five configured
  temporal properties pass, and all six task-name permutations preserve the
  graph. The dossier passes 9 of 12 checks but remains unaccepted because the
  pinned package has no designated mutant, unfair control, or alternate finite
  scope, and two reviews are missing.
- [x] Generate ArmoniK's task-local observable interface from its exact combined
  `Expose` sentence and two explicit prompt-local cross-references. The general
  fail-closed parser now recognizes named `ASSUMPTION` definitions and records
  32 uniquely resolved operator signatures with pinned source lines, hashes,
  and immutable URLs. The required-API diagnostic passes without changing the
  prompt or source.
- [x] Bind the Byzantine Paxos vote-proof exact candidate to every property in
  its unchanged upstream configuration. Source and header-only candidate both
  exhaust 318,877 generated and 6,962 distinct states at depth 14, pass
  `TypeOK`, `VInv1`--`VInv4`, and `Refines`, and have identical projected
  state/action graphs. The task remains unaccepted: direct named-action
  reachability, candidate trace replay, source-grounded negative controls,
  robustness, and two independent reviews are still pending. No transition,
  property, constant, or finite scope was added.
- [x] Refresh the scored lifecycle after the ArmoniK promotion and finite-
  dossier recovery. The scored set now has 95 contract mappings, 76 exact
  mechanical bindings, 19 present but unvalidated bindings, and 55 absent
  bindings. Exact identity remains 76. Missing finite dossiers fall to 74 and
  missing observable interfaces fall to 88. Calibration acceptance and
  official eligibility remain zero.
- [x] Extract and replay exact trace evidence for the cigarette-smokers anchor.
  The unchanged inherited source has 6 states and 12 labelled edges:
  `startSmoking` contributes 3 and `stopSmoking` contributes 9. Both required
  actions are reachable. The header-only exact candidate admits all 20 positive
  traces and rejects all 20 negative traces. This small task validates the
  trace pipeline but remains only an anchor; property, mutant, robustness, and
  review gates are still required before calibration acceptance.
- [x] Join source-authored property evidence for the cigarette-smokers anchor.
  The checker config, direct protocol config, and exact candidate all exhaust
  the same 6 states at depth 2 and pass `TypeOK` and `AtMostOne`. The dossier
  passes 9 of 12 checks but remains unaccepted: the two pinned upstream configs
  provide no mutant control, configured fairness case, temporal property, or
  alternate scope, and two reviews are missing.
- [ ] Thirty public development tasks completed.
- [ ] All 150 private scored tasks are calibration-ready and release-complete.
- [ ] Final lineage deduplication and upstream-version accounting validated.
- [x] Final 86/64 domain allocation and every category deviation are recorded
  by the deterministic scored-slate registry and regression tests.

The hand-authored reset is complete. Git history preserves the old retirement
inventory; it is not part of the current documentation set. The artifact
import ledger is authoritative for breadth-pass status, and the source
registry is authoritative for provenance.

### 7.4 Frontier calibration

- [x] Offline frontier-run protocol implemented.
- [x] Continuous early calibration is part of ingestion: newly promoted tasks
  are sampled with Fable 5 and Sol before the complete slate is ready, while
  selected-task diagnostics remain separate from benchmark-wide pass@1.
- [x] Complete the current 2,000,000-token Fable 5 seed-1 diagnostic on three
  exact-bound hard tasks. Client-centric 2PL and TCP exceed the token limit;
  MVCC completes within budget. Client-centric 2PL is not SANY-clean, while
  the executable MVCC and TCP candidates mismatch the oracle in both bounded
  directions. No task passes bounded equivalence, and no official score is
  reported. Full evidence is in
  `docs/archive/calibration/early-hard3-fable-seed1-2m.md`.
- [x] Run Sol seed 1 on exact-bound nonblocking atomic commit with the generous
  profile. It reaches 2,411,062 measured tokens in 727.663 seconds and is
  stopped by the two-million-token cap after 29 tool calls. Its candidate is
  SANY/TLC-clean but omits required `Init` and `Next` names, so both semantic
  wrappers stop before comparison. This is a resource/API diagnostic, not a
  correctness result. The evidence shows that the token cap must be raised
  and retested before the official schedule is frozen. Full evidence is in
  `docs/archive/calibration/nonblocking-atomic-commit-sol-seed1-2m.md`.
- [x] Raise the official generation token ceiling to 5,000,000 measured tokens.
  The two-million-token Sol diagnostic reached its cap after only 727.663
  seconds and 29 tool calls, so it did not exercise the 90-minute or 300-call
  limits. Keep those limits and the 8-CPU/16-GiB sandbox unchanged. Retest both
  frontier systems before freezing the official schedule; if token exhaustion
  remains a common first-order failure, revise the ceiling again before any
  official run.
- [x] Rerun nonblocking atomic commit with Sol seed 1 under the five-million-
  token profile. The agent completes in 892.445 seconds with 2,585,482 tokens
  and 22 tool calls. Its candidate is SANY/TLC-clean and reaches all observed
  candidate actions. After correcting the evaluator's candidate-side operator
  binding from generic `Init`/`Next` to the prompt-required `InitNB`/`progNNB`,
  both semantic directions are assessed and both reject the candidate at the
  initial state because it changes observable record field names. This is a
  completed semantic diagnostic and remains outside official scoring. Full
  evidence is in
  `docs/archive/calibration/nonblocking-atomic-commit-sol-seed1-5m.md`.
- [x] Run Fable 5 seed 1 on nonblocking atomic commit under the five-million-
  token profile. The runner stops the agent after 1,296.541 seconds, 5,074,857
  measured tokens, and 37 tool calls. This occurs far before the 90-minute and
  300-call limits. The partial candidate is SANY-clean, its simple TLC check
  reaches the separate 120-second evaluator limit, and bounded comparison
  finds a candidate-to-oracle mismatch. Because generation is interrupted,
  this is a resource-limit diagnostic rather than a completed-agent result.
  Full evidence is in
  `docs/archive/calibration/nonblocking-atomic-commit-fable-seed1-5m.md`.
- [x] Raise the generation token safety ceiling to 20,000,000 measured tokens.
  The five-million-token Fable run shows that the old ceiling can stop an
  actively working agent after only 21.6 minutes. Keep 90 minutes, 300 calls,
  8 CPUs, and 16 GiB unchanged. Run both frontier systems under this profile
  before freezing the official schedule. Token use remains a secondary
  efficiency metric and simple evaluation remains diagnostic only.
- [x] Complete the 20-million-token Fable 5 rerun on nonblocking atomic commit.
  The agent finishes normally in 1,566.26 seconds using 2,874,246 measured
  tokens and 44 tool calls, far below every generation limit. Its candidate is
  SANY-clean. Exact bounded comparison accepts all upstream behavior in the
  candidate, but rejects candidate behavior after a four-step witness because
  the candidate permits an extra coordinator-abort transition. This is a real
  completed-agent semantic failure, not a resource failure. It remains an
  early diagnostic and contributes no official score. Full evidence is in
  `docs/archive/calibration/nonblocking-atomic-commit-fable-seed1-20m.md`.
- [x] Build the first fail-closed calibration evidence dossier for Cactus
  double buffer. An unchanged upstream TLC run exhausts 4,904 distinct states
  at depth 48 and reaches all three upstream assertions. Seven mechanical
  checks have exact evidence. The task remains unaccepted because positive and
  negative trace discrimination, candidate-facing hidden safety, hidden
  liveness execution, robustness, and two independent reviews are still
  missing. The generator does not create protocol semantics, properties,
  finite scopes, or review decisions.
- [x] Mechanically connect the Cactus task-local exact identity to a finite
  evaluation dossier. The task-scoped generator reads only committed source,
  manifest, contract, exact configuration, and bidirectional identity
  evidence. It does not refresh or delete any other task dossier. This removes
  an infrastructure blocker for projected-trace extraction without changing
  Cactus semantics or its still-unaccepted calibration state.
- [x] Extract the Cactus positive trace corpus from the exhausted 4,904-state
  upstream graph. Twenty deterministic traces cover all 12 reachable source
  actions; the longest selected witness has depth 42. Every step is checked
  against the exact projected graph, every provenance hash is validated, and
  the projection is the complete source state rather than a lossy auxiliary
  projection.
- [x] Derive 20 Cactus near-miss negative traces mechanically from the exact
  graph. Every prefix is a valid source path and each designated last step
  targets the nearest projected state for which the same source/action edge is
  absent. The corpus distinguishes all 12 source actions without changing the
  protocol or finite scope. The combined discrimination gate remains
  `partial` until the candidate-facing replay adapter is validated. The
  separate requirement for at least 12 source-derived protocol mutants and
  machine distinguishing witnesses also remains missing.
- [x] Validate the candidate-facing Cactus trace replay adapter. Trace steps
  now constrain both the exact observable pre-state and post-state, preventing
  an invalid step from matching a different source state. The reversible
  header-only exact source candidate admits all 20 positive traces and rejects
  all 20 negative traces with zero timeouts. The trace-discrimination gate is
  now complete for Cactus; this is still not a calibration decision.
- [x] Validate Cactus liveness through the candidate-facing module boundary.
  The exact source identity candidate satisfies source-defined `Termination`
  under the original `WF_vars(reader)` and `WF_vars(writer)` assumptions.
  Removing both fairness assumptions, retaining only reader fairness, or
  retaining only writer fairness produces the expected temporal lasso in all
  three cases. The transition relation and finite scope are unchanged. This
  completes the task's four required fairness/lasso cases.
- [x] Prove Cactus buffer-slot permutation robustness on the exact graph. The
  slot swap `1 <-> 2` is an involutive, action-preserving automorphism over all
  4,904 states, 9,024 labelled edges, 12 actions, and both initial states. It
  forms 2,452 swapped state pairs with no fixed state. The full robustness gate
  remains `partial`: the pinned upstream import contains no alternate finite
  configuration, and no replacement scope is invented.
- [x] Build and bind 12 source-derived Cactus protocol mutants. Every mutant
  changes one token in the pinned translated TLA+ source and uses the unchanged
  exact finite configuration. TLC exhausts every retained mutant. Machine-
  checked edge witnesses prove that 11 mutants accept an oracle-invalid edge
  and one rejects an oracle-valid edge. The suite contains seven Boolean
  flips, three increment changes, and two strict-boundary changes. Mutated
  source files are not stored. This completes the Cactus mutant gate, but does
  not by itself make the task eligible for accepted calibration.
- [x] Bind the three upstream Cactus safety assertions to the exact candidate.
  The candidate changes only the module header from `double_buffer` to
  `Solution`; its digest matches the exact-identity record. The unchanged
  upstream configuration again exhausts 9,026 generated and 4,904 distinct
  states at depth 48. All three source assertions keep the same predicate,
  line, and positive coverage count. This completes the candidate-facing
  hidden-safety gate without adding a predicate, transition, constant, or
  finite scope. Full robustness and two independent reviews still block task
  acceptance.
- [x] Promote `minimalstdlib-lockfree-skiplist-reclamation` into task-local
  semantic packaging. Its local identity file is byte-identical to the frozen
  passing registry report. The observable interface and finite dossier are
  generated mechanically from the unchanged pinned source and exact upstream
  configuration. Both identity directions exhaust 40,096 generated and 12,487
  distinct states at depth 55. The five upstream configurations remain
  unchanged. Action traces, mutants, candidate-facing safety and liveness,
  robustness, and independent reviews remain explicit calibration TODOs.
- [x] Extract the exact skip-list action graph and trace bases. The unchanged
  upstream scope exhausts 12,487 distinct states and 27,608 labelled edges at
  depth 55. Twenty positive traces cover all 19 reachable direct `ThreadStep`
  disjuncts, and twenty machine-derived negative traces distinguish all 19.
  `RemoveBottomStolenByOther` and `RemoveMarkGotoRetry` are unreachable in this
  exact scope and remain explicit coverage gaps; no wider impossibility claim
  is made. A shared negative-trace metadata alias bug was also fixed, and the
  dependent Cactus replay evidence was regenerated and revalidated.
- [x] Bind skip-list safety and liveness to the exact identity candidate. The
  candidate and source exhaust identical graphs for all five unchanged
  upstream configurations; the largest has 1,011,937 distinct states. All four
  configured invariants are exercised and pass. Three upstream fair liveness
  cases pass. A fourth fairness-only case selects the existing source `Spec`
  instead of `SpecFair`, keeps the exact constants, invariants, property, Init,
  and Next, and produces matching temporal lassos for source and candidate.
  This completes the candidate safety and liveness/fairness gates without
  adding protocol behavior, predicates, constants, or scopes.
- [x] Audit skip-list robustness across every unchanged upstream configuration
  and available permutation. The exact candidate passes all five upstream
  scopes, from 14 to 1,011,937 distinct states. Full robustness remains
  incomplete: the exact key swap is not a graph automorphism because upstream
  `Init` uses `CHOOSE` for the initial operation key; the two-thread scope has
  no committed labelled graph; and every CPU scope is a singleton. These are
  recorded as source-evidence limits rather than repaired with a new config or
  new initialization rule.
- [x] Connect all 40 skip-list projected traces to the exact candidate. The
  replay adapter uses all 13 observable variables as pre- and post-state
  constraints, the exact upstream action signatures, the unchanged finite
  scope, and the pinned toolchain. It admits 20 of 20 positive traces and
  rejects 20 of 20 machine-derived negative traces with no timeout. This
  completes candidate-facing trace discrimination without adding behavior or
  hiding auxiliary state assumptions.
- [x] Build 12 source-derived skip-list protocol mutants under the unchanged
  exact configuration. Every retained mutant exhausts twice and has a reachable
  machine distinguishing edge. Nine accept an oracle-invalid edge and three
  reject an oracle-valid edge. The suite covers boundary, increment, decrement,
  membership, and set-update mistakes; seven bounded-equivalent candidates are
  rejected fail-closed. Regeneration is byte-identical, and no mutant TLA+
  source is stored.
- [x] Join the skip-list evidence into one fail-closed task dossier and audit
  required actions across all five unchanged upstream configurations. Source
  and exact-candidate counts match in all ten runs. The additional configs
  recover `RemoveBottomStolenByOther`, but `RemoveMarkGotoRetry` is never
  reached. The required-action gate therefore fails, and the task is not
  eligible for official scoring. The dossier also records failed key-swap
  robustness and missing independent reviews. We do not invent a new scope or
  repair the upstream transition; the task needs an upstream-supported config
  or a quota-compatible replacement.
- [x] Add exact bounded comparison for legal candidate auxiliary state. The
  evaluator now exhausts source and candidate full-state graphs separately and
  checks weak observable trace inclusion in both directions with a powerset of
  possible hidden target states. Observable-stable transitions receive full
  epsilon closure, so several auxiliary-only steps can precede a visible step
  without losing hidden-state correlation. Graph timeouts, truncation, and
  product-state caps stay infrastructure failures. Unit tests cover multi-step
  hidden transitions, hidden-state correlation, nondeterministic branches,
  strict non-stuttering mode, epsilon cycles, and fail-closed resource caps.
  Liveness, fairness, and required action names remain separate gates.
- [x] Complete the generous-resource Codex seed-1 skip-list pilot. The agent
  finishes normally after 1,050.051 seconds, 3,726,960 measured tokens, and 29
  tool calls. Its candidate passes SANY and its own TLC configuration. After
  the auxiliary-state evaluator fix, both bounded directions fail at the
  initial observable state. The candidate changes control-state strings and
  the initial operation-key domain. This is a completed semantic failure, not
  a resource failure. It remains diagnostic-only because the source task is
  not calibration-eligible. Full evidence is in
  `docs/archive/calibration/minimalstdlib-lockfree-skiplist-sol-seed1-20m.md`.
- [x] Run the matching generous-resource Fable 5 seed-1 skip-list pilot. The
  provider connection reset after all ten client retries, 3,869.643 seconds,
  162,570 measured tokens, and three tool calls. No candidate was produced.
  The frozen diagnostic classifies this as `infrastructure_error` with
  `official_pass: null`; it is excluded and must be rerun in the same seed
  slot. This is provider evidence, not a model or task failure. The hash-linked
  records are
  `registry/frontier-raw-minimalstdlib-lockfree-skiplist-reclamation-claude-seed1-v1.json`
  and
  `registry/frontier-diagnostic-minimalstdlib-lockfree-skiplist-reclamation-claude-seed1-v1.json`.
- [x] Retry the same Fable 5 skip-list seed under the 90-minute, 20-million-
  token, 300-call budget. The provider again ends with `ECONNRESET` after ten
  client retries, 4,038.681 seconds, 146,993 measured tokens, and two tool
  calls. No candidate exists. Frozen v2 evidence keeps this slot as an
  `infrastructure_error` with `official_pass: null`; it is not a model zero.
- [x] Harden aggregate baseline scoring against inconsistent provider-failure
  records. Any termination other than normal completion or a declared resource
  limit is forced to ineligible with `official_pass: null`, even if an input
  record incorrectly claims a pass. Missing Docker resource attestation also
  fails closed without creating a scored zero. Regression tests cover the
  exact Fable `ECONNRESET` form and a deliberately inconsistent run record.
- [x] Promote `synchronous-termination-abstraction` into task-local exact
  evidence. Its identity record is byte-identical to the frozen passing report.
  A fresh unchanged `N = 7` run exhausts 3,722 generated and 129 distinct
  states at depth 1. The labelled graph has 1,025 edges and all 129 states are
  initial. All three required actions are reachable: 2 detection edges, 455
  termination edges, and 568 wakeup edges. Twenty positive and twenty negative
  traces cover and distinguish all three actions. No transition, property, or
  finite scope was added.
- [x] Bind synchronous-termination safety, configured liveness, and participant
  permutation robustness to the exact candidate. Source and candidate each
  exhaust 3,722 generated and 129 distinct states. `TypeOK`, `TDCorrect`,
  `Quiescence`, and `Liveness` pass under the source-defined weak fairness of
  `DetectTermination`. Six participant-swap generators preserve all states,
  all initial states, and all 1,025 labelled edges, which covers every
  permutation of seven participants. Fairness discrimination remains
  unsupported because the upstream source defines no unfair behavior spec or
  designated unfair case. No derived unfair config was invented, so this
  report alone cannot make the task calibration-eligible.
- [x] Build 12 source-derived synchronous-termination mutants under the
  unchanged `N = 7` configuration. Every retained one-token mutant has a
  reachable labelled-edge witness: nine admit an oracle-invalid edge and three
  reject an oracle-valid edge. Nine exhaust the full upstream configuration,
  two expose an invariant counterexample, and one exposes a temporal
  counterexample. Eight unsupported or bounded-equivalent candidates are
  rejected fail-closed. Mutated source files are not stored, and the suite does
  not add protocol behavior or a finite scope.
- [x] A post-attestation provider transport failure was excluded and rerun in
  the same seed slot.
- [x] First artifact-only frontier semantic smoke evaluation completed before
  the breadth pass reaches 150.
- [x] First paired hard-task breadth pilot completed on VSR Revisited: both
  named systems failed resource and exact-interface requirements; semantic
  equivalence remained unassessed and no complete-set claim was made.
- [x] Four current hard-task Fable 5 pilots completed. All four failed the
  planned token/package gates, for selected-sample package success 0/4;
  none reached behavioral comparison, so this is not a semantic or 150-task
  score.
- [x] SDP zero-trust replacement Fable 5 seed 1 completed as an early build
  diagnostic. It reached the 45-minute limit after 214,821 measured tokens and
  eight tool calls, with no `Solution.tla`. This is a package-completion failure,
  not an official semantic result, because the SDP wrapper binding is not ready.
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
  the mandatory 250,000-token limit. It is an eligible mandatory-budget
  failure and an anchor semantic success, not a complete-set score.
- [x] Lamport-Bakery Fable 5 seed 1 used 292,869 runtime-metered tokens in
  600.444 seconds and four tool calls, then terminated without producing
  `Solution.tla`. It fails the mandatory resource and package gates; semantic
  equivalence is unassessed and this remains selected-task evidence only.
- [x] Distributed-spanning-tree Fable 5 seed 1 passed both bounded refinement
  directions at 396 generated and 26 distinct states, but used 251,972 tokens
  and failed the mandatory budget by 1,972. It is an eligible anchor/resource
  failure and a bounded semantic success, not a hard-task or complete-set
  score.
- [x] Parallel-Misra-reachability Fable 5 seed 1 used 281,715 tokens over
  612.098 seconds and four tool calls, then terminated without `Solution.tla`.
  It fails the mandatory resource and package gates; semantic equivalence is
  unassessed and this is selected-task evidence only.
- [x] Readers–writers-lock Fable 5 seed 1 passed SANY, TLC, and both bounded
  refinement directions at 81,201 generated and 21,527 distinct states to
  depth 13. It used 272,554 runtime-metered tokens over 159.140 seconds and
  eight tool calls, so it fails the mandatory token budget. This is anchor
  semantic success and selected-task resource evidence, not a complete-set
  score.
- [x] Paxos-model-checker Fable 5 seed 1 used 275,532 runtime-metered tokens
  over 785.319 seconds and four tool calls, then terminated without producing
  `Solution.tla`. It fails the mandatory resource and package gates;
  behavioral equivalence is unassessed and this is selected-task evidence
  only.
- [x] Practical-SMR-MultiPaxos Fable 5 seed 1 used 281,281 runtime-metered
  tokens over 1,515.753 seconds and four tool calls, then terminated without
  producing `Solution.tla`. It fails the mandatory resource and package
  gates; behavioral equivalence is unassessed and this is selected-task
  evidence only.
- [x] PingCAP-distributed-transaction Fable 5 seed 1 reached the 45-minute
  wall-time limit after 2,700.058 seconds, 60,813 runtime-metered tokens, and
  two tool calls, without producing `Solution.tla`. It fails the mandatory
  wall-time and package gates; behavioral equivalence is unassessed and this
  is selected-task evidence only.
- [x] KAME-thread-epoch-seqlock-reclamation Fable 5 seed 1 produced a
  SANY-clean candidate but used 257,705 runtime-metered tokens over 672.962
  seconds and four tool calls, failing the mandatory token gate. Both bounded
  refinement directions reject its incompatible initial function domains and
  values. This is selected-task resource and semantic-failure evidence, not a
  complete-set score.
- [x] Azure-CoW-B+tree-crash-consistency Fable 5 seed 1 used 286,713 tokens
  in 369.771 seconds and produced a SANY/TLC-clean candidate. Its semantic
  mismatch used record-field names that the prompt had not specified, so the
  semantic result is excluded. Commit `2584b6e` declares the exact page and
  in-flight schemas; a current-prompt rerun is required. The mandatory token
  failure remains valid selected-task resource evidence.
- [x] Azure-CoW-B+tree-crash-consistency current-schema Fable 5 seed 1 used
  288,984 tokens in 470.967 seconds and six tool calls. The token limit alone
  fails the task. Its SANY/TLC-clean candidate admits oracle behavior, but the
  candidate-to-oracle direction fails after one step. The exact record schemas
  were present in this prompt, so the mismatch is valid selected-task post-fix
  semantic evidence. It is not a complete-set score.
- [x] CCF-multi-node-consistency Fable 5 seed 1 is retained only as a
  pre-API-alignment resource diagnostic. It used 288,598 tokens over
  1,394.584 seconds and four tool calls, exceeded the mandatory budget, and
  produced a SANY-valid module. Its semantic sidecar is excluded because the
  archived prompt did not require the candidate-level `Next` expected by the
  wrapper; commit `1a60960` corrected that prompt defect, so a current-prompt
  rerun is required for semantic evidence.
- [ ] Rerun the ineligible Azure Sol seed after provider capacity returns; it
  produced no model output and cannot enter a denominator.
- [ ] Rerun Lamport-Bakery Sol seed 1 after provider capacity returns on
  2026-07-25. Codex CLI was upgraded from 0.142.5 to 0.144.6, after which the
  provider rejected the turn at zero tokens and zero tool calls solely for
  account capacity; the attempt is excluded from every denominator and is not
  evidence of benchmark difficulty.
- [ ] Full 150-task first-pass evaluation completed for both named systems.
- [x] Separate agent supervision, evaluator selection, and score aggregation.
  The batch interface selects `simple` or `semantic`; the simple scorer applies
  quota and infrastructure policy without changing agent execution.
- [x] Add deterministic four-way sharding and verify that every named model
  plan contains 150 unique seed-1 slots split as 38, 38, 37, and 37.
- [ ] Full three-seed schedule completed for both named frontier systems.
- [ ] Strong open-weight, one-shot, and verifier-enabled baselines completed.
- [ ] Release-wide less-than-40% condition established for both named systems.
- [ ] Anchor success confirmed at or above 10%.

The current run policy is documented in [`BASELINES.md`](BASELINES.md).
Hash-linked run evidence is stored in `docs/archive/calibration/`. Only
post-attestation, semantically eligible runs enter the official denominator.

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
- [x] 201 byte-preserving breadth packages retained and prompt-validated;
  exactly 150 are selected after reserves and audit-only replacements.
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
  preserving exact category and 90/60 domain quotas: retain 163 packages,
  hold three scheduling reserves, and keep ten replaced packages as audit
  history.
- [x] Preserve a machine-checked 150-slot allocation with exact category and
  90/60 domain quotas even while source gaps remain explicit.
- [ ] Require the fast admission bar: source/license record, pinned commit,
  executable oracle, structured prompt, rationale, and one bounded run.
- [x] Add artifact and candidate build/TLC diagnostics before 150 tasks.
- [x] Run the simple evaluator immediately on source-ready tasks and publish
  its package/build results as diagnostic-only evidence.
- [x] Make evaluator selection and score aggregation pluggable, with typed
  `simple` and `semantic` evaluator profiles, a separate simple-milestone
  scorer, and deterministic shard metadata.
- [x] Freeze the rapid five-task sample before observing any sampled-task
  outcomes. The sample contains two distributed and three concurrent tasks.
- [ ] Run the same five sampled tasks with Codex + GPT-5.6 Sol and Claude Code
  + Fable 5. Close the first rudimentary milestone only if each agent fails at
  least four tasks under the simple evaluator.
- [x] Complete the five sampled Codex + GPT-5.6 Sol slots. Codex passed two and
  failed three, for exactly 40%. The below-40% and four-failure conditions are
  not met. All three failures missed required-action reachability; all five
  packages passed package, SANY, TLC, action-coverage, and basic non-vacuity.
- [x] Record the owner's post-result decision that the exact 2/5 Codex result
  is acceptable for the first rudimentary milestone. Keep it distinct from a
  strict below-40% claim.
- [ ] Rerun the five sampled Claude Code + Fable 5 slots after provider
  capacity returns. The first calls produced zero tokens and are excluded.
- [x] Freeze Claude Code + Sonnet 5 as the owner-authorized substitute for the
  first rudimentary milestone before any Sonnet task verdict was observed.
- [x] Close the first rudimentary implementation milestone by explicit owner
  scope decision after the fresh Sonnet sample produced three valid results.
  Preserve the incomplete 2/3 partial result and do not claim that Sonnet met
  the at-most-40% target.
- [x] Remove superseded planning snapshots, calibration notes, probe artifacts,
  and duplicate Reaper papers in a separate post-milestone cleanup commit.
- [x] Keep Sonnet 5 for infrastructure reruns and change only its effort from
  `max` to `high` after single-call `max` streams also disconnected.
- [x] Allow recorded `medium` and `low` Sonnet 5 infrastructure reruns without
  changing the model, task, seed, evaluator, or resource limits.
- [x] Freeze a deterministic five-task extension after the Codex v1 result was
  exactly 40%. The combined ten-task result is below 40% only with at most
  three passes. The extension uses SHA ranks six through ten from the same
  seed; its selection does not depend on task content or v1 outcomes.
- [x] Cancel the five-task extension before any extension result became terminal
  after the owner accepted the 2/5 Codex result. No extension outcome is used.
- [x] Treat required-action reachability as not applicable when a source API
  explicitly declares no required actions. This avoids rerunning a model for a
  scorer-only applicability error found during the full Codex run.
- [x] Treat required-action reachability as not applicable after its required
  API or successful-TLC prerequisite fails. The failed prerequisite keeps the
  slot in the denominator as a model failure; it is not evaluator
  infrastructure.
- [ ] Run the full 150-task, seed-1 simple-evaluator benchmark for Codex with
  GPT-5.6 Sol and Claude Code with Fable 5. Count wall-time, token, and tool-call
  exhaustion as task failures; rerun provider and evaluator infrastructure
  exclusions; publish both simple pass rates and verify whether each is below
  40%.
- [x] Enable TLC coverage in source and candidate smoke diagnostics and record
  observed action labels plus basic non-vacuity without treating them as
  semantic evidence. TCP currently exposes 20 observed action labels.
- [x] Implement machine-readable required-API and required-action reachability
  checks and apply them to all 150 stored source diagnostics. Current results
  are 16 pass, 29 fail, and 105 not run. These are early diagnostics only;
  coverage observation alone does not prove semantic reachability.
- [x] Normalize TCP's observable interface into exact source-backed action
  signatures and required operator names so the fail-closed interface generator
  can bind its API without inferring arities.
- [x] Generate the TCP machine-readable interface and include every exact
  exported substitution constant. The current committed-contract audit has 47
  automatically generated interfaces, three preserved interfaces, and 27
  unresolved contract tasks.
- [ ] **TODO — semantic calibration:** finish validated mechanical bindings
  for every scored task; simple-evaluator success does not complete this item.
- [x] Define a fail-closed calibration-decision registry. Exact identity is
  necessary but not sufficient: acceptance also requires action reachability,
  positive/negative trace discrimination, hidden safety, applicable
  liveness/fairness, robustness, and two independent reviewers. The registry
  starts empty, so all 150 decisions remain `not_started`.
- [x] Connect calibration decisions to the generated task-state registry. The
  builder now verifies every evidence path and SHA-256 hash at committed
  `HEAD`, requires two distinct reviewers and all eleven checks for acceptance,
  and removes `calibration_not_accepted` only for a valid accepted decision.
- [x] Rebuild the semantic evaluator from clean committed `HEAD` after the
  standard-library binding adapter changes. The local content pin is
  `sha256:2667fa12d449ebca0c926184920f705e5f8f6f4c51f7387e1c30dc179e34fc27`
  from commit `7ca1c85`; uncommitted workspace files were excluded with
  `git archive`.
- [x] Validate the exact Armonik TaskProcessing1 source identity through the
  new standard-library binding adapter. Both directions pass with the unchanged
  upstream `Task = {t, u, v}` scope: 1,339 generated states, 216 distinct
  states, and depth 6 per direction. The task remains outside official scoring
  until its other calibration gates and two reviews are complete.
- [x] Complete the first artifact-only Sol/Fable semantic pilot on the retained
  fully scored upstream-derived tasks.
- [x] Add deterministic, network-disabled automatic gold probing and promote
  69 passing declared-surface, transitive-export, configured-specification,
  and audited-config tasks; 92 task-local bounded contracts are now committed
  in total.
- [ ] Bind the 58 tasks without semantic contracts using exact upstream
  configurations and generalized fail-closed adapters.
- [x] Replace all known source-ineligible slots with licensed open-source tasks
  that already provide executable finite configurations and meaningful
  upstream properties.
- [ ] Run the full frontier pass@1 evaluation immediately after all 150 have
  calibration-ready semantic bindings.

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
quota-complete coverage, executable provenance, and the minimum sound bounded
binding needed to measure behavior; exhaustive release curation is not on the
critical path to the first full pass@1. Once all 150 tasks have those bindings,
both named frontier systems are evaluated immediately. If either complete-set
pass@1 is at least 40%, or a category-level breakdown reveals a concentrated
easy stratum, affected tasks are replaced or strengthened using harder
upstream algorithms, upstream protocol versions, source-justified
fairness/liveness obligations, configurations that activate rare transitions,
and additional source-derived tests. Every replacement preserves the domain
and category quota. Curators may not make a task harder by inventing new
transition semantics, and no task is removed merely because one model solved
it in one seed.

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

1. bind the 55 packages without contracts using automatic audited extraction,
   exact upstream configurations, and bidirectional source-oracle probes;
2. replace unchanged-config timeout or infrastructure cases with quota-matched
   ready upstream sources when a general evaluator adapter cannot resolve them;
3. review the nine legacy identity passes under exact-config rules and preserve
   infrastructure failures as diagnostics rather than semantic failures;
4. extend the Cactus calibration pipeline to every exact-bound task, adding
   machine-audited trace discrimination, candidate-facing hidden safety,
   applicable liveness/fairness, and robustness without inventing semantics;
5. obtain two independent reviews and accepted calibration decisions for all
   150 tasks, with every evidence path and hash validated from committed HEAD;
6. continue paired Fable 5 and Sol diagnostics during construction, but keep
   these results outside official pass rates;
7. only after all 150 tasks have exact bindings and accepted calibration,
   run the official three-seed pass@1 schedule for both frontier systems;
8. if either measured pass@1 is at least 40%, identify the solved categories
   from gate-level results and replace or strengthen tasks using only upstream
   semantics; keep the allocation near its target when suitable ready sources
   exist, but do not delay measurement to preserve a percentage;
9. rerun every affected task, iterate until both named systems are below 40%,
   then complete the three-seed schedule and the deep hidden-gate, mutant,
   liveness, license, and expert audits.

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
