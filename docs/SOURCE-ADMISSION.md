# Source admission rules

## Purpose

This document explains how we decide whether an open-source TLA+ project can
provide a benchmark task.

A repository is not ready just because it contains a `.tla` file. A benchmark
task needs enough upstream evidence to run, understand, and redistribute the
model without adding new protocol logic.

The rules protect three parts of the benchmark:

1. **Correctness:** the oracle must describe the upstream algorithm.
2. **Reproducibility:** another team must be able to run the same model.
3. **Legal release:** we must be allowed to publish the required files.

## Readiness levels

Every candidate has one of these levels.

### Discovered

The search found a repository with possible TLA+ material. This level makes no
claim about quality or usability.

### Static-qualified

The repository passes all file and license checks. The source, configuration,
properties, documentation, and dependency files are present at one pinned
commit. This level does not claim that TLC finishes.

### Runtime-verified

SANY loads the full module graph, and TLC finishes the chosen finite model
within the benchmark limit. The expected upstream properties are checked.

### Admitted

The task is runtime-verified, has a clear independent lineage and category,
and can support a natural-language prompt without exposing the source model.

Only admitted tasks count toward the 150-task target.

## Required checks and their reasons

### 1. Explicit license

**Rule:** The exact source revision must contain a license that allows the
required use and redistribution. A repository with no license is rejected.

**Reason:** Public GitHub access does not grant redistribution rights. The
benchmark must ship or privately store the oracle, configuration, dependency
files, and license notice. Guessing the license creates release risk.

**Evidence:** License identifier, path, URL, and file hash.

### 2. Executable TLA+ or PlusCal root

**Rule:** The project must provide a complete TLA+ module, or PlusCal source
that translates with the pinned translator. Pseudocode, proof fragments, and
partial modules do not qualify.

**Reason:** A partial model would force us to write missing protocol behavior.
That would change the source and weaken provenance.

**Evidence:** Root module path, module name, source hash, and PlusCal mode.

### 3. Complete dependency graph

**Rule:** Every non-standard module needed by SANY and TLC must exist at a
pinned revision. Module names and flattened file names must be unique.

**Reason:** Missing or changing dependencies can change semantics and make the
result impossible to reproduce.

**Evidence:** Dependency paths, revisions, hashes, and license records.

### 4. Upstream finite configuration

**Rule:** The project must provide a committed finite TLC configuration or an
equivalent upstream finite model wrapper. We do not create a new scope only to
make the task run.

**Reason:** Finite constants and overrides affect protocol behavior. A bound
chosen by us may remove failures, phases, or fault cases.

**Evidence:** Config path and hash, constants, overrides, constraints, and run
instructions.

### 5. Upstream correctness properties

**Rule:** The finite model must check at least one meaningful invariant or
temporal property supplied by the project. `TypeOK` alone is not enough for
final admission.

**Reason:** Properties state intended behavior and support later hidden safety
and liveness gates.

**Evidence:** Property names, kinds, source paths, config directives, and
expected failing variants.

### 6. Useful protocol documentation

**Rule:** The project must explain the algorithm, state machine, implementation
mapping, paper, RFC, or design problem well enough to write a standalone prompt.

**Reason:** If the only description is TLA+ code, curators may copy its
structure into prose or misunderstand the algorithm.

**Evidence:** Stable links to a README, design document, paper, RFC, or source
comments.

### 7. Pinned revision

**Rule:** Every accepted file must come from one recorded commit or release.
Branch names such as `main` are not stable evidence.

**Reason:** A moving branch can change the model, property, license, or runtime
after results are published.

**Evidence:** Full commit hash or release digest.

### 8. Successful bounded run

**Rule:** SANY must load the task. TLC must finish the selected exhaustive model
within 120 seconds during source screening. Final tasks must meet the tighter
limits in `PLAN.md`.

**Reason:** A config file is not proof that a model still runs. Tool changes,
missing files, large state spaces, and stale instructions are common.

**Evidence:** Tool version and hash, command, exit code, duration, generated
states, distinct states, depth, and checked properties.

### 9. Relevant concurrent or distributed behavior

**Rule:** The task must model communication, failures, replication,
synchronization, shared-memory interleavings, recovery, scheduling, or another
in-scope concurrent behavior. Sequential puzzles are rejected.

**Reason:** General TLA+ exercises would consume category slots and make the
benchmark score hard to interpret.

**Evidence:** Domain, category, participants, communication or memory model,
fault model, and concurrency mechanism.

### 10. Independent semantic lineage

**Rule:** Different configs, encodings, bug/fix pairs, or small parameter
changes do not become separate lineages. They may become variants only when the
protocol semantics change in a useful and documented way.

**Reason:** Counting small copies inflates dataset size, narrows coverage, and
breaks independence assumptions in statistical analysis.

**Evidence:** Lineage ID, related roots, deduplication decision, and variant
reason.

### 11. Prompt suitability

**Rule:** Curators must be able to describe the model in clear natural language
without TLA+ fragments, source-only identifiers, or hidden assumptions.

**Reason:** If source code is needed to understand the prompt, the task does not
test natural-language formalization. Missing assumptions also create unfair
failures.

**Evidence:** Main assumptions, state, transitions, faults, fairness,
properties, and observable interface.

### 12. No benchmark-authored protocol repair

**Rule:** We may write adapters, wrappers, prompts, trace checks, and hidden
tests. We may not add missing protocol transitions, invariants, or arbitrary
finite bounds to qualify a source.

**Reason:** Mechanical evaluator work preserves upstream behavior. Protocol
repair creates a new oracle owned by the benchmark team.

### 13. Auditable independent authorship

**Rule:** The exact oracle path must have an auditable history independent of
the model families evaluated by this benchmark. Reject a source when its TLA+
or configuration commits name Codex, Claude, Fable, or another evaluated model
as an author or co-author. Also reject a fresh mirror that hides the original
path history unless independent provenance can be established.

**Reason:** A model-generated oracle creates circular evaluation. The same
model family may reproduce its earlier output, style, mistakes, or identifiers.
This can inflate scores and makes the oracle weaker evidence than a reviewed
human or long-lived project artifact. A hidden history prevents the same
check.

**Evidence:** Path-specific commit history, author names and dates, commit
messages, AI co-author markers, original repository links, and any paper or
implementation review record.

## Rejection reasons

Audits use stable rejection codes:

- `missing_license`
- `missing_executable_root`
- `missing_dependency`
- `missing_finite_config`
- `missing_meaningful_property`
- `missing_protocol_docs`
- `unbounded_or_over_budget`
- `unsupported_tool_semantics`
- `out_of_scope`
- `duplicate_lineage`
- `prompt_not_self_contained`
- `runtime_failure`
- `ai_authorship_risk`
- `unauditable_authorship_history`

A rejected project stays in the search registry. It may be checked again after
the upstream project changes. We do not delete negative results.

## Admission decision

Let each required check be a Boolean value (c_i). A task is admitted only if

\[
\operatorname{Admit}(t) = \bigwedge_i c_i(t).
\]

There is no weighted score and no exception for filling a quota. A missing
required check means the task is not ready.

Domain and category counts are selection targets, not admission checks. Search
the target category first. If it has no ready source, a ready task from another
distributed or concurrent category may fill the slot. Record the resulting
mix in the scored-slate registry. Never weaken an admission check or create
missing protocol semantics merely to preserve a percentage.
