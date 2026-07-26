# Evaluator package generation: what is mechanical and what is not

Scope: how much of a private evaluator package under
`dataset/tasks/<task>/evaluator/` can one general `tlacurator` command produce,
and which of the 20 candidate tasks are cheapest to promote.

All paths are absolute-relative to the repository root
`/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo`.

This report describes structure and counts only. It contains no hidden check
text, no trace data, and no mutant text.

---

## 1. Headline finding

The 34 deleted scripts under `src/tla_dataset_curator/evidence/` did **not**
build the six complete evaluator packages. They belong to a different, parallel
artifact family.

Two separate pipelines existed:

| | Pipeline A: projected trace basis | Pipeline B: evaluator package |
|---|---|---|
| Input | pinned upstream `.tla` + `analysis/semantic-validation/contract.yaml` | a frozen golden `Solution.tla` |
| Method | exhaust the state graph in TLC, dump DOT, project on contract variables | a curator writes traces, mutants, and hidden checks by hand |
| Output | `projected-trace-basis.json`, `negative-trace-basis.json`, `trace-corpus.yaml`, `source-mutant-suite.json` at package root | `evaluator/traces.yaml`, `evaluator/mutants.yaml`, `evaluator/Check.tla`, `evaluator/*.cfg`, `evaluator/checks.yaml` |
| Tasks | `cactus-double-buffer`, `cigarette-smokers-synchronization`, `kame-separate-counts-orphan-chain`, `minimalstdlib-lockfree-skiplist-reclamation`, `asyncio-lock-cancel-holder-bug`, `synchronous-termination-abstraction`, `armonik-task-processing-1`, `reusable-thread-barrier-core`, `byzantine-paxos-vote-proof` | the six with `evaluator_validation: satisfied` |
| Status now | **all output artifacts are gone from `dataset/`** (`ls dataset/tasks/*/trace-corpus.yaml` and `*/projected-trace-basis.json` both return nothing) | present and validated |

Only 2 of the 34 deleted scripts targeted a real evaluator package:
`build-ring-termination-records` and `build-sequence-ring-records`. Both are
hand-written data tables, not algorithms (section 2.3).

The remaining pipeline-A scripts are the interesting part, because three of
them are genuinely general and could supply the trace half of a new evaluator
package. But their supporting library was also partly deleted (section 5).

---

## 2. Classification of the 34 deleted scripts

Recover any of them with
`git show 8d978e85^:src/tla_dataset_curator/evidence/<name>`.

### 2.1 GENERAL — task-agnostic, driven by manifest + contract only (4 files)

| Script | Lines | TLC? | Evidence |
|---|---|---|---|
| `extract_projected_trace_basis.py` | 452 | yes, 1 run | Takes `task_id` on the CLI. Reads `task.yaml`, `analysis/semantic-validation/contract.yaml`, `analysis/semantic-validation/config.cfg`, `finite-evaluation-dossier.yaml`. Builds the TLC wrapper module from contract fields alone in `wrapper_text()` — `upstream_module`, `variables`, `config_scope_constants`, `config_scope_operators`, `upstream_init_operator_path`, `upstream_next_operator_path`. No protocol name appears anywhere. |
| `select_action_covering_projected_traces.py` | 181 | no | Pure graph algorithm on the JSON produced above: BFS predecessors from the initial states, shortest reachable witness per action, then fill from the extracted traces. Policy string `shortest_reachable_witness_per_action_then_extracted_fill`. |
| `derive_negative_projected_traces.py` | 146 | no | Pure graph algorithm: for each positive trace, replace the final target with the nearest state (Hamming distance over projected values) for which the `(source, action, target)` edge is absent. Method string `nearest_absent_target_for_final_exact_transition`. |
| `run_upstream_assertion_coverage.py` | 193 | yes, 1 run | `--task-id` on the CLI. Discovers `Assert` sites from the pinned root module, runs the byte-identical upstream config with `-coverage 1`, records reachability. Delegates parsing to `scripts/build_upstream_property_audit.py`. |

`__init__.py` is empty.

### 2.2 PARAMETERISED — general algorithm, per-task constants (3 files)

| Script | Lines | Per-task input |
|---|---|---|
| `generate_source_mutant_suite.py` | 383 | The algorithm is general: `enumerate_mutations()` applies four token rules (`boolean_literal_flip`, `<=` to `<`, `#` to `=`, `+ 1` to `+ 2`) inside the PlusCal `BEGIN TRANSLATION` region, then `distinguish()` compares the mutant projected graph against the exact one and keeps the first mutant with a reachable differing edge. But it hard-refuses everything else: `if task_id != "cactus-double-buffer": raise ValueError("v1 generator is audited only for cactus-double-buffer")`, and the source path is a literal. |
| `build_exact_nullary_trace_corpus.py` | 186 | Takes a task argument; general for the subclass of tasks whose actions take no parameters. |
| `audit_exact_nullary_trace_replay.py` | 298 | Same subclass; `task_paths()` derives everything from the task id. |

`generate_minimalstdlib_skiplist_source_mutants.py` (416 lines) imports
`generate_source_mutant_suite.py` as a shared library and overrides the
mutation-span logic — evidence that the mutation engine generalised roughly one
task at a time, at the cost of a fresh 400-line wrapper each time.

### 2.3 TASK-SPECIFIC — encode protocol semantics (27 files)

Three sub-kinds.

**(a) Value renderers (`build_*_trace_corpus.py`, 9 files).** These convert
projected TLC state strings into TLA+ expressions the replay monitor can use.
The conversion is protocol-shaped:

- `build_cigarette_smokers_trace_corpus.py:41` `replay_expression()` special-cases
  variables named `dealer` and `smokers`, and rebuilds a three-key function over
  a module-level `INGREDIENTS` tuple.
- `build_asyncio_lock_cancel_holder_trace_corpus.py` carries `TASKS = ("Task1",
  "Task2", "Task3")` and 13 helper functions including `waiter_sequence` and
  `task_state_expression`.
- `build_kame_orphan_chain_trace_corpus.py` carries `NODES = ("n1","n2","n3")`
  and a `chain_in` helper.
- `build_minimalstdlib_skiplist_trace_corpus.py` carries
  `START_ACTIONS = {"StartFind","StartGc","StartInsert","StartRemove"}`.

  The exception is `build_cactus_trace_corpus.py` (219 lines), which does no
  value rewriting at all — it passes the projected strings through unchanged.
  That file is 90 percent general; only its module-level `TASK_ID` and paths are
  bound. It is the right template for a general converter.

**(b) Replay auditors (`audit_*_trace_replay.py`, 5 files).** Each pins one
Docker image id, one source path, and one header-rename rule
(`exact_solution()` rewrites `MODULE double_buffer` to `MODULE Solution` and
checks the result against a recorded digest). The replay loop itself
(`replay_one`) is identical across all five and is already reimplemented,
generally, as `_audit_trace` in `src/tla_dataset_curator/curation.py:133`.

**(c) Bespoke property and robustness audits (13 files).** For example
`audit_byzantine_paxos_voteproof_properties.py` hard-codes
`INVARIANTS = ["TypeOK","VInv1","VInv2","VInv3","VInv4"]` and
`PROPERTIES = ["Refines"]`;
`build_cactus_robustness_evidence.py` proves a slot-swap automorphism over
fields named `g_idx`, `r_current`, `r_new_value`;
`build_minimalstdlib_skiplist_robustness.py` proves key-set symmetry over
`{present, tomb, retired, fullyUnlinked}`.

**(d) The two evaluator-package builders.** `build-ring-termination-records`
(253 lines) and `build-sequence-ring-records` (562 lines) contain no algorithm.
They are literal Python lists of 20 positive and 20 negative witnesses, each
with an English description and hand-chosen post-state expressions, plus a list
of 12 `(mutant_id, kind, description, distinguishing_witness, old_text,
new_text)` tuples applied to the golden `Solution.tla` with a
`count(old) != 1` guard.

### 2.4 Tally

| Class | Count |
|---|---|
| GENERAL | 4 |
| PARAMETERISED | 3 |
| TASK-SPECIFIC | 27 |

By line count the split is worse: roughly 1 000 general lines against roughly
10 500 task-specific lines.

---

## 3. What an evaluator package must contain

### 3.1 Policy, `docs/DATASET.md`

- Layout, lines **485–494**: `checks.yaml`, `traces.yaml`, `mutants.yaml`,
  `fairness-lassos.yaml`, `Check.tla` and flat `*.cfg`, `golden/Solution.tla`,
  `mutants/`, `audit.yaml`, `generate_analysis.py`.
- Thresholds, `### Evaluator records`, lines **781–787**: three validated
  finite configurations, at least 20 positive traces, at least 20 negative
  traces, at least 12 retained non-equivalent mutants, machine-generated
  distinguishing records for each, and at least four fairness or lasso cases
  for a liveness task.
- Liveness rules, lines **789–798**: check the candidate-authored `Spec`
  directly; add a `HiddenRequiredFairness` formula built from the candidate's
  exposed actions; retain an omitted-fairness mutant that fails it.
- Witness style, lines **800–803**: reachability checks for positives,
  invariants or temporal properties for negatives, a hidden monitor module for
  full trace constraints.
- API boundary, lines **805–814**: hidden modules may reference only the
  observable API, standard modules, and their own definitions.
- Command TODOs at lines **819** and **833**: both flag that `audit-traces` and
  `record-mutant-audit` are not confirmed to merge into `evaluator/audit.yaml`.
  Section 3.4 confirms the TODOs are correct.

### 3.2 Schema

`PrivateTaskSpec` — `src/tla_agent_bench/models.py:604`. Fields:
`schema_version` (605), `task_id` (606), `golden_digest` (607, optional),
`checks` (608, `min_length=1`), `expected_action_coverage` (609),
`minimum_mutants` (610), `positive_trace_count` (611),
`negative_trace_count` (612), `fairness_lasso_count` (613). Validator
`unique_checks` (615).

`CheckSpec` — `models.py:569`, 16 fields, `_validate_module` /
`_validate_config` at 586–589 apply `_safe_relative_path` (`models.py:149`).
`Gate` enum at `models.py:128` has 10 members. `ExpectedOutcome` at
`models.py:141` has 5.

`FairnessLassoCase` / `FairnessLassoCorpus` — `models.py:654` / `662`.
`TraceStep` / `TraceWitness` / `TraceCorpus` —
`src/tla_agent_bench/evaluator/traces.py:12` / `19` / `37`.
`MutationKind` (12 members) / `MutantRecord` / `MutantCorpus` —
`src/tla_agent_bench/evaluator/mutations.py:10` / `25` / `48`.

All inherit `StrictModel` (`models.py:43`, `extra="forbid"`).

### 3.3 Validator, `src/tla_agent_bench/evaluator/validation.py`

`validate_task_package(...)` at line **137**. Under `require_private` it
enforces, at lines 174–199: `evaluator/checks.yaml` present and parsable;
public and private `task_id` equal; every `check.module` and `check.config`
resolves under `evaluator/`; and — line **186–193** — that the configured
checks cover `set(Gate) - {Gate.PACKAGE_BUILD}`, that is **all nine remaining
gates**.

`_validate_development_records(...)` at line **46** enforces: both corpora
present together (62–67); matching `task_id` (70); counted positives and
negatives **exactly equal** the declared counts (72–75); mutant count at or
above `minimum_mutants` (76–77); every witness and every mutant carries a
machine record (78–87); unique witness ids (89–91); each witness `config`
names an existing task configuration kind (98–102); every step action is a
declared observable action with matching arity (103–111); `step.post` keys are
a subset of observable variables (112–115). Note the asymmetry: `step.pre` is
not checked. For a liveness task (117–134) `fairness-lassos.yaml` must exist,
its `task_id` must match, `len(cases)` must **exactly equal**
`fairness_lasso_count`, and each `case.check_id` must be a configured check id
unless it starts with `curation-`.

The numeric floors from DATASET.md (20 / 20 / 12 / 4) are **prose only**. The
schema permits zero everywhere and the validator only checks self-consistency.

### 3.4 Curator functions, `src/tla_dataset_curator/curation.py`

| Function | Line | Reads | Writes | TLC / Docker |
|---|---|---|---|---|
| `audit_evaluator_api(task_root, toolchain) -> dict` | 52 | `task.yaml`, `evaluator/*.tla`, `evaluator/*.cfg`, `public/` | nothing persistent | **SANY only** (line 108) |
| `audit_trace_corpus(task_root, golden_root, toolchain, *, audit_output, jobs=1) -> dict` | 199 | `task.yaml`, `evaluator/traces.yaml`, golden tree, `public/**` | JSON to `audit_output`; stamps `machine_validated` and `audit_result_digest` back into `traces.yaml` (244–251) | **TLC, one run per witness** (line 169) |
| `record_mutant_audit(task_root, results_root, *, audit_output) -> dict` | 255 | `evaluator/mutants.yaml`, `results_root/<mutant_id>.json` | JSON to `audit_output`; stamps `machine_distinguished`, digest, `failed_gates` into `mutants.yaml` (302–304) | **neither** — pure result ingest |

`audit_evaluator_api` is the strongest general lever already in the repo. Its
`_observable_api_stub` (line 27) synthesises a minimal `Solution.tla` from the
declared interface, with every action and operator defined as `TRUE`, then
requires every evaluator module to pass SANY against it. That is a real
leakage check and it costs no TLC.

`audit_trace_corpus` validates a positive witness only when TLC exits 12 with
`Invariant TraceNotCompleted is violated`, and a negative witness only when TLC
exits 0 (lines 178–184). The monitor and config it uses come from
`generate_trace_monitor` (`evaluator/traces.py:89`) and `generate_trace_config`
(`evaluator/traces.py:67`), which are already fully general.

**Confirmed defects.** Both audit functions call `json.dumps` and overwrite
`--output` wholesale. Neither merges under a `traces:` or `mutants:` key. The
checked-in `evaluator/audit.yaml` files do carry those two top-level keys, so
they were merged by hand. The two DATASET.md TODOs at lines 819 and 833 are
correct and unresolved. Separately, `grep -rn "audit\.yaml" src/` returns
nothing: `audit.yaml` has no code consumer at all.

### 3.5 Observed package contents

Universal across all six complete packages (11 entries): `Check.tla`,
`checks.yaml`, `traces.yaml`, `mutants.yaml`, `fairness-lassos.yaml`,
`audit.yaml`, `success-small.cfg`, `success-medium.cfg`, `success-edge.cfg`,
`mutants/default.cfg`, and one or more `mutants/*.tla`.

Not universal despite appearing in the documented layout:
`golden/Solution.tla` is present in 4 of 6 (absent in `readers-writers-fifo`
and `ring-credit-termination`); `generate_analysis.py` is present in 3 of 6.

| Task | liveness | checks | pos/neg | mutants declared / actual | lassos | `.cfg` files | mutant `.tla` |
|---|---|---|---|---|---|---|---|
| `chang-roberts-election` | yes | 14 | 20/20 | 14 / 14 | 4 | 8 | 16 |
| `priority-message-resource-pool` | yes | 26 | 20/20 | 12 / 12 | 8 | 21 | 12 |
| `readers-writers-fifo` | yes | 18 | 22/22 | 12 / 12 | 4 | 12 | 12 |
| `ring-credit-termination` | yes | 21 | 20/20 | 12 / 12 | 7 | 15 | 14 |
| `sequence-ring-multicast` | yes | 19 | 20/20 | 12 / 12 | 4 | 14 | 12 |
| `transaction-commit` | no | 13 | 20/20 | 12 / 14 | 0 | 4 | 16 |

Two anomalies worth recording. `transaction-commit/evaluator/fairness-lassos.yaml`
uses a `lassos:` key plus a `source_scope_note:` key and would **fail**
`FairnessLassoCorpus` if it were ever loaded; it is tolerated only because that
task has `has_liveness: false`, so `validation.py:117` never reads it. And
three packages hold more `mutants/*.tla` files than `mutants.yaml` records
(16/14, 16/14, 14/12) — nothing cross-checks the directory against the corpus.

---

## 4. Per-artifact generability

Inputs assumed available: the frozen golden `Solution.tla`, the task manifest
`task.yaml` with its observable interface, and the three public task
configurations.

| Artifact | Mechanical? | What it needs from a curator |
|---|---|---|
| **3 finite configs** (`success-{small,medium,edge}.cfg`) | **Partly.** The constant assignments already exist in the public `task.yaml` `configurations[]`. The template is 5–6 lines. | The `INVARIANT` and `PROPERTY` names, which are hidden operators that do not exist until `Check.tla` is written. So: mechanical **after** `Check.tla`, not before. |
| **>=20 positive traces** | **Yes, in principle.** `extract_projected_trace_basis.py` plus `select_action_covering_projected_traces.py` produce exactly this from an exhausted graph, with guaranteed per-action coverage. | Two blockers. (i) The pipeline needs `analysis/semantic-validation/contract.yaml`, which describes the *upstream* module, not the golden `Solution.tla`; a golden-spec variant of `wrapper_text()` is needed. (ii) `project_graph` and `enumerate_positive_traces` were **deleted** (section 5). Also the projected state strings must be rewritten into TLA+ expressions — general for `cactus`-shaped values, task-specific for function- or record-valued variables (section 2.3a). |
| **>=20 negative traces** | **Yes.** `derive_negative_projected_traces.py` is 146 lines of pure graph work and asserts that every action is distinguished. | Nothing, given a full-state exhausted projection. |
| **>=12 retained mutants** | **Partly.** The token-mutation engine in `generate_source_mutant_suite.py` is general, and non-equivalence is machine-checked against the exact graph. | Three gaps. (i) It requires a PlusCal `BEGIN TRANSLATION` region; a hand-written golden `Solution.tla` has none. (ii) `MutantRecord` requires `kind` from a 12-member `MutationKind` enum, `description`, `changed_assumption`, and `distinguishing_witness` — a token flip cannot supply a semantic kind or an English rationale. (iii) DATASET.md:794 requires a retained **omitted-fairness** mutant, which no token rule produces. The six shipped packages use semantically named mutants (`omit-rm-prepare`, `manager-redecides`, `pass-ignores-black`), each authored as an anchored text substitution with a `count(old) == 1` guard. |
| **Hidden safety checks** (`Check.tla`) | **No.** | Entirely human. `ring-credit-termination/evaluator/Check.tla` defines `HiddenCounterSum`, `HiddenPendingSum`, `HiddenTerminated`, `HiddenDetected`, `HiddenSafety`, `HiddenLiveness`, `HiddenSystem`, `HiddenRequiredFairness`, plus four reachability predicates and three alternative fairness specs — 60 lines of protocol semantics. A generator can emit the module skeleton and the `EXTENDS Solution` line, nothing more. |
| **Fairness lassos** | **No.** | Each case names a `fairness_variant` ("candidate Spec", "only StartRound fair", …) and an `expected_liveness` boolean. The variants are hidden `Spec` formulas in `Check.tla`. Purely curator work. The `.cfg` files that drive them are then mechanical. |
| **`Check.tla`** | **No.** | See above. |
| **`checks.yaml`** | **Partly.** Ids, timeouts, `max_states`, and the module/config wiring are boilerplate. `positive_trace_count`, `negative_trace_count`, `minimum_mutants`, `fairness_lasso_count`, and `expected_action_coverage` are all derivable by counting the other artifacts and reading the interface. | The gate assignment per check and the one-line `description`. Nine gates must be covered (`validation.py:186–193`); a generator cannot decide which hidden config satisfies `under_specification` versus `over_specification`. |
| **`audit.yaml`** | **Yes.** Merging the outputs of `audit_trace_corpus` and `record_mutant_audit` under `traces:` and `mutants:` keys is a 10-line function that does not exist yet. | Nothing. |
| **`golden/Solution.tla`** | **No.** Prerequisite, not output. |

Rough split: the trace half is 60–70 percent mechanical; the mutant half is
about 30 percent mechanical; the hidden-check half is 0 percent mechanical.
And the hidden checks gate the configs, which gate `checks.yaml`.

---

## 5. Cost of one new evaluator package

### 5.1 Hard prerequisite: no candidate has a golden spec

Only 6 tasks have a frozen golden submission
(`ls examples/submissions` → the same six that already have complete
packages). Exactly one task in the repo has an `evaluator/golden/Solution.tla`
without any other evaluator record: `dataset/tasks/aiorwlock-current-production/`.

**None of the 20 `semantic_validation: satisfied` candidates has a golden
spec.** Authoring and freezing it — from the prompt, without reading the
upstream module, to preserve the blind-rebuild property — is therefore step 0
for every one of them, and it is entirely human or agent work.

### 5.2 Deleted library code that must return

`git show 9495fcc3^:src/tla_agent_bench/projected_trace_basis.py` still has
`projected_id` (line 106), `project_graph` (111), and
`enumerate_positive_traces` (148). The relocation in commit `9495fcc3` carried
only `RawEdge`, `RawGraph`, `parse_state_label`, and `parse_dot_graph` into
`src/tla_agent_bench/tla/trace_basis.py:66`. The two projection functions
exist nowhere in `src/`, `tests/`, `scripts/`. Any general trace generator must
restore roughly 80 lines from `9495fcc3^`.

`task_eval.py` moved to `src/tla_agent_bench/tla/probe.py` (`pinned_toolchain`
at line 662). `src/tla_agent_bench/host_lock.py:15`
(`exclusive_host_probe_lock`) is unchanged.

### 5.3 TLC budget

For a task the size of `kame-separate-counts-orphan-chain` (1 944 distinct
states):

| Step | TLC runs | Notes |
|---|---|---|
| Exhaust the golden graph and dump DOT | 1 | The only expensive run. Cost scales with the task state space. |
| Select positive traces | 0 | Pure graph work. |
| Derive negative traces | 0 | Pure graph work. |
| Screen mutants for non-equivalence | 1 per candidate mutation | The deleted engine enumerated dozens and kept the first 12 that differed. Budget 30–60 short runs. |
| `audit-evaluator-api` | 0 (SANY only) | Already general. |
| `audit-traces` | **1 per witness = 40+** | `curation.py:169`, serial by default. |
| Run each retained mutant through the scorer | **1 scoring run per mutant = 12+**, each of which runs every check in `checks.yaml` (13–26 checks) | The dominant cost. `record_mutant_audit` only ingests the results. |
| Golden run through all gates (release gate) | 1 scoring run | |

Total: roughly **90–130 TLC invocations**, of which about 40 are the trace
replay and the rest are mutant screening plus mutant scoring. On the six
existing tasks each individual run is seconds. On a candidate like
`turso-sqlite-wal-transactions` (1.75 M distinct, 16.5 M generated) the
graph-exhaustion run alone would dominate everything.

### 5.4 Curator decisions per package

1. Author and freeze `golden/Solution.tla`.
2. Author `Check.tla`: the hidden safety invariant, the hidden liveness
   property, `HiddenRequiredFairness` over the candidate's exposed actions, and
   one reachability predicate per positive property.
3. Choose the three finite scopes and name the invariant and property for each.
4. Assign each check to one of the nine mandatory gates and write its
   description.
5. Author 12+ semantic mutants: pick the guard or update to break, choose the
   `MutationKind`, write the `changed_assumption`, and bind each to a
   distinguishing witness id.
6. Author 4+ fairness cases and their `fairness_variant` names.
7. Write English descriptions for 40 witnesses (`TraceWitness.description` is
   `min_length=1` and required).

Item 7 is the one place where a generator can help most cheaply: the
description could be templated from the action and the trace kind, as
`build_cactus_trace_corpus.py` did.

Realistic estimate for a cheap task: **1 day of curator work plus 1–2 hours of
TLC**, of which a general command could remove perhaps 3–4 hours of the curator
work (traces, negatives, config boilerplate, `checks.yaml` counters,
`audit.yaml` merge) and none of the semantic work.

---

## 6. Proposed command

### 6.1 Name and signature

```
uv run tlacurator build-evaluator-records TASK
  --golden PATH            # directory holding the frozen Solution.tla (+ .cfg)
  --config KIND            # small | medium | edge; default small
  --positive N             # default 20
  --negative N             # default 20
  --max-states N           # default 10000; refuse above this
  --timeout-seconds N      # default 120
  --jar PATH               # as the other tlacurator audit subcommands
  --check                  # compare against the committed files, do not write
```

Registered in `src/tla_dataset_curator/cli.py` next to `audit-traces`
(lines 64–69), whose `task` / `--jar` / `--output` argument style it copies.

### 6.2 What it writes

Only two files, both purely derived:

- `dataset/tasks/TASK/evaluator/traces.yaml` — `TraceCorpus` with N positive
  and N negative witnesses, `machine_validated: false`,
  `audit_result_digest: null`. Positive witnesses are the shortest reachable
  witness per observable action, then a deterministic breadth-first fill.
  Negative witnesses are the nearest-absent-target derivation.
- `dataset/tasks/TASK/evaluator/audit.yaml` — merges the JSON documents that
  `audit_trace_corpus` and `record_mutant_audit` already emit, under the
  `traces:` and `mutants:` keys the committed files use. This closes the two
  DATASET.md TODOs at lines 819 and 833.

It does **not** write `Check.tla`, `*.cfg`, `checks.yaml`, `mutants.yaml`, or
anything under `mutants/`.

### 6.3 Algorithm

1. Load `task.yaml` as `TaskSpec` with `tla_agent_bench.io.load_model`.
2. Resolve the requested configuration kind from `task.configurations`.
3. Write a 6-line graph wrapper module that extends the golden `Solution` and
   exposes `Init`, `Next`, and the observable variable tuple. This replaces
   `wrapper_text()` from `extract_projected_trace_basis.py`; because the golden
   spec already satisfies the observable API, no semantic contract is needed
   and none of the contract's exotic features apply.
4. Run TLC once with `-dump dot,actionlabels,snapshot`, via
   `TlaToolchain.tlc` (`src/tla_agent_bench/tla/toolchain.py:118`), inside
   `exclusive_host_probe_lock()` (`src/tla_agent_bench/host_lock.py:15`).
   Refuse unless TLC reports `0 states left on queue` and the distinct count is
   at or below `--max-states`.
5. Parse the DOT with `parse_dot_graph`
   (`src/tla_agent_bench/tla/trace_basis.py:66`).
6. Project and enumerate with `project_graph` and `enumerate_positive_traces`,
   **restored** into `tla/trace_basis.py` from
   `git show 9495fcc3^:src/tla_agent_bench/projected_trace_basis.py`
   (lines 111 and 148).
7. Select action-covering positives and derive negatives — port
   `select_action_covering_projected_traces.py:select` and
   `derive_negative_projected_traces.py:derive` verbatim; together they are
   about 200 lines with no dependencies beyond the standard library.
8. Render witnesses. Emit the projected value strings unchanged, exactly as
   `build_cactus_trace_corpus.py` does. Validate the result with
   `TraceCorpus.model_validate`.
9. Write `traces.yaml`; under `--check`, compare bytes and exit non-zero on
   drift.

### 6.4 Existing functions it calls

| Function | Location |
|---|---|
| `load_model` | `src/tla_agent_bench/io.py` |
| `TaskSpec` | `src/tla_agent_bench/models.py` |
| `TraceCorpus`, `TraceWitness`, `TraceStep` | `src/tla_agent_bench/evaluator/traces.py:37`, `19`, `12` |
| `TlaToolchain.tlc`, `TlaToolchain.sany` | `src/tla_agent_bench/tla/toolchain.py:118`, `115` |
| `pinned_toolchain` | `src/tla_agent_bench/tla/probe.py:662` |
| `parse_dot_graph`, `parse_state_label`, `RawGraph` | `src/tla_agent_bench/tla/trace_basis.py:66`, `42`, `22` |
| `exclusive_host_probe_lock` | `src/tla_agent_bench/host_lock.py:15` |
| `ValidationFailure` | `src/tla_agent_bench/evaluator/validation.py:27` |
| `audit_trace_corpus`, `record_mutant_audit` | `src/tla_dataset_curator/curation.py:199`, `255` (for the `audit.yaml` merge) |

New code: one wrapper-module template (about 12 lines), the two ported graph
algorithms (about 200 lines), the witness renderer (about 40 lines), the
`audit.yaml` merge (about 15 lines), plus 2 restored library functions (about
80 lines). Call it **350 net new lines**, against roughly 10 500 lines of
deleted per-task script. Add a focused test with a fixture task; do not add a
second general command until this one has produced a package.

### 6.5 Failure modes — all fail closed

| Condition | Behaviour |
|---|---|
| `--golden` has no `Solution.tla`, or its module header is not `Solution` | refuse |
| TLC did not exhaust (`states left on queue` nonzero, or a timeout) | refuse; never emit a partial corpus |
| distinct states above `--max-states`, or the DOT dump above the byte cap | refuse |
| DOT node count differs from the reported distinct-state count | refuse |
| some observable action has no bounded reachable witness | refuse, naming the action |
| fewer than `--positive` distinct traces available | refuse; do not pad |
| some action has no absent-target counterexample | refuse, naming the action |
| a projected value string contains a model value that `trace_model_values` (`evaluator/traces.py:48`) would not declare | refuse |
| `traces.yaml` already exists with `machine_validated: true` | refuse unless `--check`; regenerating would silently invalidate audit digests |
| the observable interface declares an action that the golden spec does not define | refuse |

### 6.6 What it explicitly cannot generate

The command must refuse to touch, and the docs must say a curator authors:

1. **`golden/Solution.tla`.** Prerequisite. Producing it from the upstream
   module would destroy the blind-rebuild property the dataset is built on.
2. **`Check.tla` and any hidden module.** Hidden safety invariants, hidden
   liveness properties, `HiddenRequiredFairness`, reachability predicates, and
   alternative fairness specs are protocol semantics. Nothing in the task
   manifest determines them. Inventing one would violate the CLAUDE.md rule
   against invented invariants.
3. **`evaluator/*.cfg`.** Each names hidden operators from item 2.
4. **`checks.yaml`.** The nine-gate assignment (`validation.py:186–193`) is a
   semantic judgement. The command may later emit the numeric counters
   (`positive_trace_count`, `negative_trace_count`, `expected_action_coverage`)
   into an existing file, but must not create the file.
5. **`mutants.yaml` and `mutants/`.** `MutationKind`, `changed_assumption`, and
   `distinguishing_witness` are semantic. The token-mutation engine could
   return later as a separate `propose-mutants` command that emits
   *candidates* for a curator to name and accept — but only after the golden
   specs exist, and it needs a PlusCal translation region that hand-written
   golden specs do not have.
6. **`fairness-lassos.yaml`.** Each case names a hidden fairness variant.
7. **Any English `description`.** Both `TraceWitness.description` and
   `MutantRecord.description` are `min_length=1`. The command should emit a
   deterministic templated description ("shortest reachable witness for action
   X") and record in the docs that a curator may replace it; it must not claim
   the description is a semantic rationale.

---

## 7. Candidate ranking

Source: `dataset/metadata.yaml` — 20 tasks have
`properties.semantic_validation.state: satisfied`. The six with a complete
evaluator package all carry `semantic_validation: unknown` plus
`evaluator_validation: satisfied`, so the two sets are **disjoint**. All 20
semantic-satisfied tasks are candidates and **none has any `evaluator/`
directory**.

Signals actually available (three planned ones are not):
`analysis/bounded-execution.yaml` has **no depth field and no exhaustion
field** — depth is only recoverable by regex over the truncated
`tlc[].stdout_tail`. `finite-evaluation-dossier.yaml` **does not exist anywhere
in the repo**, so the `mechanical_exact_source_promotion_v1` marker cannot
discriminate. `config_model_value_substitutions` is not a contract key; the
real ones are `config_model_values` and `config_scope_substitutions`.
`metadata has_liveness` is `false` for all 20 and is **unreliable** — 12 of
them declare `WF_`/`SF_` or a `PROPERTY` line in their upstream `.cfg`.

### 7.1 Data

`E` = exhausted (zero states left, no timeout). `inv` = named upstream
`INVARIANT` operators.

| # | Task | distinct | generated | E | gates | actions/vars | exotic contract | inv | temporal | modules/LOC |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `synchronous-termination-abstraction` | 129 | 3 722 | yes | all pass | 3/2 | none | 2 | 2 | 1 / 66 |
| 2 | `kame-separate-counts-orphan-chain` | 1 944 | 7 300 | yes | all pass | 8/8 | none | 7 | 1 | 1 / 240 |
| 3 | `scalecube-static-lease-election` | 12 333 | 780 015 | yes | all pass | 3/3 | none | 3 | 0 | 1 / 123 |
| 4 | `asyncio-lock-cancel-holder-bug` | 295 | 1 291 | yes | `original_tlc` fails (exit 13, intended) | 5/3 | none | 2 | 1 | 1 / 110 |
| 5 | `cactus-double-buffer` | 4 904 | 9 026 | yes | all pass | 12/15 | none | **0** | 0 | 1 / 447 |
| 6 | `asyncio-lock-canceled-waiter-bug` | 116 | 208 | yes | `original_tlc` fails | no interface | none | 2 | 2 | 2 / 158 |
| 7 | `tlaplus-nano-blockchain-small` | 3 003 | 6 083 | yes | all pass | 1/4 | **scope operators, module overrides, parameterised arities** | 2 | 0 | 2 / 613 |
| 8 | `kame-chunk-recycle-microscopic` | 477 | 734 | **no, 189 left** | `original_tlc` fails | 6/14 | none | 3 | 0 | 1 / 464 |
| 9 | `ccf-single-node-consistency` | 63 449 | 88 557 | yes | `original_tlc` fails | 4/2 | none | **13** | 0 | 8 / 1 512 |
| 10 | `alexander-dual-writes-vector-clock` | 201 | 325 | yes | `original_tlc` fails | no interface | none | **0** | 1 | 2 / 365 |
| — | `poison-pill-blocking-queue` | 14 153 | 28 602 | **no, 7 893 left** | fails | no interface | `nullary_operator_overrides` | 3 | 1 | 2 / 289 |
| — | `phantom-read-copy-update-memory-safety` | **no record** | — | — | unknown | 14/5 | none | 1 | 0 | 2 / 421 |
| — | `byzantine-paxos-vote-proof` | 6 962 | 318 877 | yes | `required_action_reachability` fails | 1/2 | `nullary_operator_overrides` | 5 | 1 | 8 / 3 247 |
| — | `ubisoft-task-scheduler` | 258 660 | 1 240 626 | yes | all pass | no interface | none | 1 | 1 | 1 / 756 |
| — | `serverbox-task-scheduler` | 334 877 | 1 606 089 | yes | `required_action_reachability` fails | 8/11 | none | 1 | 1 | 1 / 751 |
| — | `minimalstdlib-lockfree-skiplist-reclamation` | up to 1 011 937 | up to 3.5 M | yes | all pass | **0 actions** / 13 | none | 2 | 3 | 1 / 642, 5 cfgs |
| — | `ccf-multi-node-consistency` | 1 546 226 | 3 896 264 | yes | all pass | no interface | none | 13 | 0 | 10 / 1 595 |
| — | `turso-sqlite-wal-transactions` | 1 750 336 | 16 473 921 | yes | all pass | 7/4 | `config_model_values: 6` | 5 | 0 | 1 / 202 |
| — | `cf1s-one-step-crash-consensus` | 2 057 174 | 22 438 432 | yes | all pass | no interface | none | 1 | 2 | 1 / 157 |
| — | `practical-smr-multipaxos` | **timeout** / 343 796 | — | **no** | 3 gates fail | 2/5 | scope operators, exported substitutions | 2 | 0 | 2 / 660 |

All 20 sit at `curator_status: prompt_ready`.

### 7.2 Recommended set

**Promote these 9, in this order.**

1. **`synchronous-termination-abstraction`** — 129 distinct states, 66 lines,
   3 actions, 2 variables, empty contract extras, all gates green, and it ships
   both named invariants (`TypeOK`, `TDCorrect`) and named liveness properties
   (`Quiescence`, `Liveness`) plus `WF_`. Both halves of the package seed from
   upstream. Watch one risk: a 129-state graph may be too small to distinguish
   12 mutants; screen the kill rate first.
2. **`kame-separate-counts-orphan-chain`** — the closest structural match to
   the six shipped packages. 1 944 distinct, exhausted, all gates green,
   240 lines in one module, 8 actions / 8 variables. Three upstream `.cfg`
   files already split safety from liveness, and it declares 7 named invariants,
   a `Liveness` property, 8 theorems, and 5 `WF_` conjuncts.
3. **`scalecube-static-lease-election`** — 12 333 distinct exhausted, 123 lines,
   the smallest interface in the set (3 actions / 3 variables), and **zero**
   `WF_`/`SF_`/`PROPERTY`. Pure safety means no `fairness-lassos.yaml` work at
   all. Three strong invariants including `AtMostOneLeader` and
   `AgreementPerEpoch`.
4. **`asyncio-lock-cancel-holder-bug`** — 295 distinct exhausted, 110 lines,
   5 actions / 3 variables, clean contract, `interface.yaml` present,
   `task_definition: satisfied`. `diagnostic_passed: false` only because
   upstream TLC exits 13 on a deliberate `Termination` violation, which is the
   point of the task and supplies a pre-certified counterexample. One decision
   needed: the expected-outcome convention for intentionally violating tasks.
5. **`cactus-double-buffer`** — 4 904 distinct exhausted, all gates green, all
   12 actions observed reachable, complete interface, clean contract. It is
   also the one candidate whose pipeline-A converter
   (`build_cactus_trace_corpus.py`) needed **no** value rewriting, so the
   general renderer in section 6.3 step 8 is known to work on it. Cost: the
   upstream `.cfg` declares no `INVARIANT` and no `PROPERTY`, so hidden checks
   start from nothing, and 15 state variables make mutant authoring heavier.
6. **`asyncio-lock-canceled-waiter-bug`** — 116 distinct, the smallest
   exhausted graph in the set, 158 lines, two invariants and two liveness
   properties. One extra step: no `interface.yaml` exists and
   `task_definition` is `unknown`, so the observable interface must be authored
   first.
7. **`tlaplus-nano-blockchain-small`** — 3 003 distinct exhausted, two clean
   invariants, no liveness. Would rank third on state space alone, but it
   carries the most exotic contract in the cheap tier
   (`config_scope_operators: 5`, `module_scoped_operator_overrides: 2`,
   `config_scope_operator_parameters`, `parameterized_constant_arities`) —
   exactly the features that blocked a general wrapper. Its interface also
   exposes a single monolithic action, which weakens per-action coverage.
8. **`kame-chunk-recycle-microscopic`** — 477 distinct, 6 actions / 14
   variables, clean contract, interface present, three good invariants.
   Demoted because the run is **not exhausted**: exit 12 with 189 states left
   on queue. A success config needs a shrunk constant set and a fresh
   exhaustive run before any trace basis can be extracted.
9. **`ccf-single-node-consistency`** — 63 449 distinct exhausted and **13 named
   invariants**, the richest seeding material relative to cost. The second
   config intentionally violates a debug invariant, which supplies a
   counterexample. Cost driver is the module stack: 8 `.tla` files / 1 512
   lines with `MCSingleNode` over `SingleNode` over `ExternalHistory`.

**Optional 10th: `alexander-dual-writes-vector-clock`** — 201 distinct
exhausted and tiny, but no `interface.yaml`, `task_definition: unknown`, and
**zero invariants**; the sole declared property is liveness and it is violated.
Nothing to lift into hidden safety checks.

**Defer.** `poison-pill-blocking-queue` (not exhausted, nullary overrides, no
interface — three blockers); `phantom-read-copy-update-memory-safety` (**no
`analysis/bounded-execution.yaml` at all** — run a bounded execution before
scoping it); `minimalstdlib-lockfree-skiplist-reclamation` (5 configs, largest
at 1.01 M distinct, 22 TLC actions but an **empty** `interface.actions` list,
3 liveness properties across 3 fair specs); `byzantine-paxos-vote-proof` (8
modules / 3 247 lines / 81 theorems — a proof artifact, and its only property
is a refinement, which is hard to mutate meaningfully);
`ubisoft-task-scheduler` and `serverbox-task-scheduler` (near-duplicates,
750+ lines, `SF_`, one invariant each — promote at most one, later);
`turso-sqlite-wal-transactions` (excellent invariants but 16.5 M generated
states and `config_model_values: 6`); `ccf-multi-node-consistency` (1.55 M
distinct, 10 modules, no interface); `cf1s-one-step-crash-consensus`
(157 lines but 22.4 M generated — the largest in the set);
`practical-smr-multipaxos` (one config **timed out** at the 600 s limit, three
gates fail, two exotic contract features — worst on every axis).

---

## 8. Recommendations

1. **Restore `project_graph` and `enumerate_positive_traces`** into
   `src/tla_agent_bench/tla/trace_basis.py` from
   `git show 9495fcc3^:src/tla_agent_bench/projected_trace_basis.py`
   (lines 111 and 148). Without them no general trace generator can exist. This
   is about 80 lines and is the highest-value single change.
2. **Build `tlacurator build-evaluator-records`** as specified in section 6,
   and prove it on `kame-separate-counts-orphan-chain` — the candidate whose
   shape most closely matches the six shipped packages.
3. **Close the two DATASET.md TODOs** at lines 819 and 833 by making
   `audit_trace_corpus` and `record_mutant_audit` merge under `traces:` and
   `mutants:` instead of overwriting `--output`. Fifteen lines; it removes a
   documented hand step from every future package.
4. **Do not rebuild the mutant generator yet.** The token-mutation engine needs
   a PlusCal translation region that hand-written golden specs do not have, and
   it cannot supply `MutationKind`, `changed_assumption`, or
   `distinguishing_witness`. Revisit only after several golden specs exist.
5. **Consider tightening the validator** on three unenforced points found here:
   `evaluator/mutants/*.tla` files that no `mutants.yaml` record references
   (3 of 6 packages); `fairness-lassos.yaml` shape when `has_liveness` is false
   (`transaction-commit` would fail its own model); and the DATASET.md numeric
   floors (20 / 20 / 12 / 4), which currently exist only in prose. Each is a
   small fail-closed addition, but each is a separate reviewable change.
