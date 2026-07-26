# Identity record scope for the six scored tasks

This note reports what a `semantic_validation` record needs, and whether the six
scored tasks can get one. It contains no hidden check formulas, no trace data,
no mutant text, and no golden spec source.

Date of the survey: 2026-07-25. Branch: `fix-dataset`.
No TLC run, no Docker run, and no agent run was made. All results below come
from reading files and from pure Python calls (model validation, wrapper
rendering, and the module-closure resolver).

## 1. What a semantic-validation record requires

### 1.1 The three files

`_semantic_validation()` in `src/tla_dataset_curator/build_metadata.py`
(lines 210 to 241) looks at exactly three paths under the task package:

- `analysis/semantic-validation/contract.yaml`
- `analysis/semantic-validation/config.cfg`
- `analysis/semantic-validation/identity.yaml`

The state rules are:

- no file present: `unknown` ("a semantic validation record is not present");
- one or two files present: `unknown` ("the semantic validation record is
  incomplete");
- all three present but the identity check fails: `not_satisfied`;
- all three present and the identity check passes: `satisfied`.

### 1.2 What `_identity_passed` demands

`_identity_passed(path, task_id)` in the same file (lines 182 to 207) reads
`identity.yaml` and returns true only when every one of these holds:

1. The file parses as YAML. A `yaml.YAMLError` returns false.
2. `execution.audited_exact_config_semantics` is the boolean `True`.
   Any other value, including a missing key, returns false.
3. `tasks` is a list, and exactly one element is a mapping whose `task_id`
   equals the task identifier. Zero matches or two matches return false.
4. That element has `classification` equal to the string `"pass"`.
5. That element has `semantic_pass` equal to the boolean `True`.
6. That element has a `directions` mapping whose key set is exactly
   `{"upstream_behavior_in_wrapper", "wrapper_behavior_in_upstream"}`.
7. Each of the two direction values is a mapping with `verdict` equal to the
   string `"pass"`.

The function reads nothing else. Every other field in the committed
`identity.yaml` files is provenance for humans, not a gate.

### 1.3 The contract model

The pydantic model is `ObservableSemanticContract` in
`src/tla_agent_bench/tla/semantics.py` (line 93). There is no class named
`SemanticContract`. `evaluate_task_semantics()` loads `contract.yaml` with
`load_model(contract_file, ObservableSemanticContract)`.

Two mechanical facts control everything in section 4 below.

**Fact A. One shared name space for constants and projected variables.**
`_instance()` (line 1070) renders the substitution list for both the upstream
`INSTANCE` and the wrapper `INSTANCE` from the same contract lists:
`name <- name` for every entry of `constants` and every projected variable,
plus the entries of `exported_constant_substitutions`. Both instances get the
same list. The contract has no per-module rename field. So the upstream root
module and `Solution` must declare the same constant names, and both closures
must declare the projected variable names.

**Fact B. Auxiliary state is supported.** `evaluate_task_semantics()` compares
each module's resolved variable closure with `contract.variables`. When they
differ, it sets `auxiliary_projection` and switches from
`render_refinement_wrapper` (a shared complete-state monitor) to
`render_graph_wrapper` plus `observable_trace_inclusion` (finite full-graph
exhaustion and exact trace-language inclusion over the declared projection).
An extra golden-only variable is therefore not a blocker by itself.

**Fact C, the blocking resolver rule.** `_module_state_variables()` (line 1299)
walks the module closure from the root through EXTENDS and INSTANCE
references. It collects every declared variable with its owning module. It then
raises `ambiguous reachable state-variable declarations: <names>` when one
variable name is declared in more than one reachable module. This is a
fail-closed rule. It fires before any SANY or TLC work.

## 2. The complete example

`dataset/tasks/cactus-double-buffer/analysis/semantic-validation/` holds all
three files. `minimalstdlib-lockfree-skiplist-reclamation` has the same shape.

### 2.1 `contract.yaml`

| Field | Value in the example | Where the value comes from |
|---|---|---|
| `schema_version` | `'1.0'` | fixed literal in the model |
| `upstream_module` | `double_buffer` | the module name of the pinned root `.tla` file named in `source_record.root` |
| `wrapper_module` | `Solution` | model default; the file name that `evaluate_task_semantics` looks for in the wrapper directory |
| `constants` | the three names declared by the upstream root | the `CONSTANT` declarations of the root module closure |
| `variables` | the fifteen names of the PlusCal translation | the `VARIABLES` declarations of the root module closure |
| `init_operator` / `next_operator` | `Init` / `Next` | the wrapper-side operator names |
| `upstream_init_operator_path` / `upstream_next_operator_path` | `[Init]` / `[Next]` | the `!`-separated path to the upstream behavior operators, recorded in the identity record as `configured_spec_alias_evidence.operators` |
| `allow_stuttering` | `true` | policy choice; it adds `\/ UNCHANGED observableVars` to both sides |

Every other model field defaults to empty. The example needs none of them.

### 2.2 `config.cfg`

The file holds only the TLC `CONSTANT` block, copied from the imported upstream
config. `extract_constant_config()` keeps only `CONSTANT` and `CONSTANTS`
blocks, and `render_semantic_config()` appends `SPECIFICATION Spec` and
`INVARIANT SemanticAgreement` itself. The example's four lines match the
`scope.constants_only` string recorded in `identity.yaml`, and the record also
pins `scope.source_config_local_path` and `scope.source_config_sha256`. So the
finite scope is source-grounded, not invented.

### 2.3 `identity.yaml`

The file is JSON in a `.yaml` name. Beyond the seven gate fields of section
1.2, it records the probe version, the generation date, the pinned toolchain
hash and version, the Docker image, `network: none`, the per-direction timeout,
the module closure with per-file sha256 values, the resolved Init and Next
source lines, the header rename evidence, and per-direction TLC statistics
(depth, distinct states, states generated, duration).

**Important caveat about the precedent.** The `selection` block of both example
records sets `requires_verified_header_only_rename: true` and
`requires_semantic_contract_absent: true`, and the `header_rename` block shows
`from: double_buffer`, `to: Solution`, `reversible_header_only: true`. The
"wrapper" in those runs was the pinned upstream file with only its module
header renamed. All 20 tasks that currently record
`semantic_validation: satisfied` have no `evaluator/` directory and no golden
spec. So no committed record proves that a hand-written golden spec preserves
the pinned upstream transition system. Gate 1 as scoped here is new work, not a
repeat of a completed procedure.

### 2.4 Dataset-wide counts

- 207 task packages have a `task.yaml`; 20 record `semantic_validation:
  satisfied` and 187 record `unknown`.
- 109 packages have an `analysis/semantic-validation/` directory: 20 hold all
  three files, 86 hold two (contract and config, no identity), and 3 hold one.
  A drafted contract plus config without an identity record is therefore an
  established, accepted intermediate state.
- 5 packages hold `evaluator/golden/Solution.tla`:
  `aiorwlock-current-production`, `chang-roberts-election`,
  `priority-message-resource-pool`, `sequence-ring-multicast`, and
  `transaction-commit`.

### 2.5 No committed producer for `identity.yaml`

`uv run tlabench evaluate-task-semantics` returns a single-task JSON object
with the keys `schema_version`, `kind`, `diagnostic_only`, `official_pass`,
`semantic_pass`, `semantic_equivalence_assessed`, `task_id`, `contract`,
`toolchain`, `finite_config`, `comparison_method`, `state_variables`, `gates`,
and `limitations`. The two per-direction results live under `gates`, not under
`directions`, and there is no `execution` block and no `tasks` list.

`_identity_passed` needs the `execution` and `tasks[].directions` envelope. No
committed script writes that envelope; a grep for
`audited_exact_config_semantics` matches only `build_metadata.py` and the
committed records. The frozen input that the cactus record names
(`dataset/tasks/cactus-double-buffer/exact-source-identity.json`) is not in the
tree. A curator therefore needs a small, reviewable envelope writer before any
new identity record can move a property to `satisfied`.

## 3. Golden spec presence for the six scored tasks

| Task | `evaluator/golden/Solution.tla` |
|---|---|
| chang-roberts-election | present |
| priority-message-resource-pool | present |
| readers-writers-fifo | **absent** |
| ring-credit-termination | **absent** |
| sequence-ring-multicast | present |
| transaction-commit | present |

The observation in the request is confirmed. Across the whole dataset, only
`readers-writers-fifo` and `ring-credit-termination` have an `evaluator/`
directory without a golden spec.

### 3.1 What those two evaluators use instead

Both evaluator packages hold `checks.yaml`, `Check.tla`, per-check `.cfg`
files, `traces.yaml`, `mutants.yaml`, `mutants/`, `fairness-lassos.yaml`, and
`audit.yaml`. The mechanism is:

- `Check.tla` extends the candidate's `Solution` module. It does not define a
  second protocol. It defines an observable tuple over the declared task
  variables, a small set of hidden state and temporal predicates, a few
  reachability witnesses, and several weakened specification variants used as
  fairness counterfactuals.
- `checks.yaml` lists one row per check. Each row names `Check.tla`, one
  config, one gate, and one expected TLC outcome. The gates used are
  `execution`, `non_vacuity`, `positive_inclusion`, `negative_exclusion`,
  `under_specification`, `over_specification`, `safety`, `liveness`, and
  `robustness`.
- `traces.yaml`, `mutants/`, and `fairness-lassos.yaml` supply the positive and
  negative behavior corpora and the fairness lassos.

So the reference behavior for these two tasks is a set of hidden predicates and
behavior corpora, not a second transition system.

**A bidirectional identity record is not well defined for these two tasks.**
The relation that `evaluate_task_semantics` computes is between two executable
TLA+ modules. Without a committed reference module there is no second side.

### 3.2 A record gap worth flagging

Both `readers-writers-fifo/evaluator/checks.yaml` and
`ring-credit-termination/evaluator/checks.yaml` carry a `golden_digest` field
whose subject file is not committed. `golden_digest` is declared optional in
`src/tla_agent_bench/models.py` (line 607) and nothing in the harness reads it,
so the value is currently an unverifiable claim. This is a dataset defect to
investigate, not something to delete quietly.

### 3.3 A different, existing golden relation

`src/tla_agent_bench/evaluator/scoring.py` (from line 347) already runs a
bounded bidirectional refinement between the **candidate** and the golden spec
when a golden exists, and records `skipped: golden_auxiliary_state` when the
golden declares variables outside the observable set. That relation is
candidate-versus-golden. Gate 1 is golden-versus-upstream. Keep the two
distinct.

## 4. Extracted facts per task

None of the six packages has an `interface.yaml`; each carries the full
`observable` mapping in `task.yaml` instead. All variable and constant lists
below were read from the imported `upstream/` files and from the committed
golden specs, and the upstream closures were resolved with
`_module_state_variables`.

### chang-roberts-election

- Upstream root: `upstream/specifications/chang_roberts/MCChangRoberts.tla`,
  module `MCChangRoberts`. Imported closure: `MCChangRoberts.tla`,
  `ChangRoberts.tla`.
- Upstream root declares `CONSTANT N` and
  `VARIABLES initiator, msgs, pc, state`. It defines the identifier function
  over `1..N` and instantiates `ChangRoberts` without a name, so `Init`, `Next`,
  and `Spec` are exported. Behavior paths: `[Init]` and `[Next]`.
- Imported config `MCChangRoberts.cfg` assigns `CONSTANT N = 3`.
- Golden declares `CONSTANTS N, Id1, Id2, Id3, Id4` and
  `VARIABLES initiator, msgs, pc, state, privateOracleTag`. Its behavior
  operators are `Init` and `Next`.
- Upstream closure resolution: **fails** with
  `ambiguous reachable state-variable declarations: initiator, msgs, pc, state`.
  `MCChangRoberts` and `ChangRoberts` both declare all four.

### priority-message-resource-pool

- Upstream root:
  `upstream/specifications/allocator/AllocatorImplementation.tla`, module
  `AllocatorImplementation`. Imported closure: `AllocatorImplementation.tla`,
  `SchedulingAllocator.tla`.
- Upstream root declares `CONSTANTS Clients, Resources` and
  `VARIABLES alloc, holding, network, requests, sched, unsat`. Behavior
  operators are `Init` and `Next`.
- Imported config assigns `Clients = {c1,c2,c3}` and `Resources = {r1,r2}`.
- Golden declares `CONSTANTS Client, Resource` and
  `VARIABLES granted, mail, order, owned, pending, wanted`. Its behavior
  operators are `Init` and `Next`.
- Upstream closure resolution: **fails** with
  `ambiguous reachable state-variable declarations: alloc, sched, unsat`.

### readers-writers-fifo

- Upstream root: `upstream/specifications/ReadersWriters/MC.tla`, module `MC`.
  Imported closure: `MC.tla`, `ReadersWriters.tla`.
- `MC` itself declares no constant and no variable. The closure resolves
  `readers`, `waiting`, `writers` from `ReadersWriters`, which declares
  `CONSTANT NumActors`. `MC.cfg` binds `NumActors <- n`, where `n` is a nullary
  operator defined in `MC`. Behavior operators are `Init` and `Next`.
- Upstream closure resolution: **succeeds**, returning
  `['readers', 'waiting', 'writers']`. This is the only one of the six that
  resolves.
- No golden spec. The task's declared constant is `Actor`, a finite set, while
  the upstream constant is `NumActors`, a positive integer. The two differ in
  kind, not only in name.

### ring-credit-termination

- Upstream root: `upstream/specifications/ewd998/EWD998.tla`, module `EWD998`.
  Imported closure: `EWD998.tla`, `AsyncTerminationDetection.tla`, `Folds.tla`,
  `Functions.tla`.
- Upstream root declares `CONSTANT N` and
  `VARIABLES active, color, counter, pending, token`. Behavior operators are
  `Init` and `Next`. Imported configs assign `N = 4` and `N = 3` and both apply
  the upstream state constraint.
- No golden spec. The task's declared observable splits the upstream `token`
  record into `tokenPos`, `tokenSum`, and `tokenColor`.
- Upstream closure resolution: **fails** with
  `ambiguous reachable state-variable declarations: active, pending`.

### sequence-ring-multicast

- Upstream root: `upstream/specifications/Disruptor/Disruptor_MPMC.tla`, module
  `Disruptor_MPMC`. Imported closure: `Disruptor_MPMC.tla`, `RingBuffer.tla`.
- Upstream root declares `CONSTANTS MaxPublished, NULL, Readers, Size, Writers`
  and `VARIABLES claimed_sequence, consumed, next_sequence, pc, published,
  read, ringbuffer`. Behavior operators are `Init` and `Next`.
- Imported config assigns `MaxPublished = 10`, `Writers = {w1,w2}`,
  `Readers = {r1,r2,r3}`, `Size = 4`, `NULL = NULL`.
- Golden declares `CONSTANTS Consumers, MaxSeq, Producers, Size` and
  `VARIABLES claimed, consumed, cursor, nextSeq, phase, publishedParity,
  publishedSeq, slotReaders, slotWriters, slots`. Its behavior operators are
  `Init` and `Next`.
- Upstream closure resolution: **fails** with
  `ambiguous reachable state-variable declarations: ringbuffer`.

### transaction-commit

- Upstream root: `upstream/specifications/transaction_commit/TwoPhase.tla`,
  module `TwoPhase`. Imported closure: `TwoPhase.tla`, `TCommit.tla`.
- Upstream root declares `CONSTANT RM` and
  `VARIABLES msgs, rmState, tmPrepared, tmState`. Its behavior operators are
  named `TPInit` and `TPNext`.
- Imported config `TwoPhase.cfg` assigns `CONSTANT RM = {r1, r2, r3}`.
- Golden declares `CONSTANT RM` and
  `VARIABLES msgs, rmState, tmPrepared, tmState, privateOracleTag`. Its
  behavior operators are `Init` and `Next`.
- Upstream closure resolution: **fails** with
  `ambiguous reachable state-variable declarations: rmState`, because
  `TwoPhase` instantiates `TCommit` and `TCommit` re-declares `rmState`.

## 5. Drafts

One draft was written, at
`.context/identity-drafts/transaction-commit/`. It holds `contract.yaml` and
`config.cfg`. Nothing under `dataset/` was changed.

`contract.yaml` uses `upstream_module: TwoPhase`, `wrapper_module: Solution`,
`constants: [RM]`, the four shared observable variables,
`init_operator: Init`, `next_operator: Next`,
`upstream_init_operator_path: [TPInit]`,
`upstream_next_operator_path: [TPNext]`, and `allow_stuttering: true`.
`config.cfg` holds the single line `CONSTANT RM = {r1, r2, r3}`, copied from
the imported upstream config.

Validation performed (model level only, no TLC):

```
uv run python -c "
from pathlib import Path
from tla_agent_bench.io import load_model
from tla_agent_bench.tla.semantics import (
    ObservableSemanticContract, render_refinement_wrapper,
    render_graph_wrapper, render_semantic_config, extract_constant_config)
d = Path('.context/identity-drafts/transaction-commit')
c = load_model(d / 'contract.yaml', ObservableSemanticContract)
print(extract_constant_config((d / 'config.cfg').read_text()))
print(render_semantic_config((d / 'config.cfg').read_text(),
                             declared_constants=c.constants))
render_refinement_wrapper(module_name='SemanticUpstreamToWrapper',
                          source_module=c.upstream_module,
                          target_module=c.wrapper_module, contract=c)
render_graph_wrapper(module_name='SemanticUpstreamGraph',
                     protocol_module=c.upstream_module,
                     state_variables=c.variables, contract=c,
                     state_constraint=None)
"
```

Result: the contract validates against `ObservableSemanticContract`, the
constant block extracts to `CONSTANT RM = {r1, r2, r3}`, the rendered semantic
config adds `SPECIFICATION Spec` and `INVARIANT SemanticAgreement`, and both
wrapper renderers produce output without error.

A draft for `chang-roberts-election` was attempted and then removed. The
attempt put the four extra golden constants in `config_scope_constants`, which
is the only wrapper-only constant field. The model rejected it with
`config scope constants must exactly match audited config model-value
declarations` (validator at line 343). That field accepts only TLC model
values, and the two specs need natural numbers, because the election algorithm
orders identifiers with `<`. So the contract is not expressible today.

## 6. Per-task result and the command a curator would run

| Task | Golden | Contract drafted | What blocks it |
|---|---|---|---|
| chang-roberts-election | yes | no | golden declares four constants that the upstream root does not declare, and the schema has no wrapper-only numeric constant field; plus the closure ambiguity |
| priority-message-resource-pool | yes | no | all constants and all variables are renamed between upstream and golden; plus the closure ambiguity |
| readers-writers-fifo | no | no | no reference transition system; the constant also changes kind (set versus integer) |
| ring-credit-termination | no | no | no reference transition system; the task also splits the upstream token record into three variables |
| sequence-ring-multicast | yes | no | constants and variables renamed, the upstream ring-buffer record is split into three golden variables, and the golden adds a history variable; plus the closure ambiguity |
| transaction-commit | yes | **yes** | only the closure ambiguity on `rmState`, caused by the upstream refinement instance |

### The command for transaction-commit

`_safe_package_file()` requires the contract and the config to resolve inside
the task package, so a curator must first copy the draft:

```sh
mkdir -p dataset/tasks/transaction-commit/analysis/semantic-validation
cp .context/identity-drafts/transaction-commit/contract.yaml \
   .context/identity-drafts/transaction-commit/config.cfg \
   dataset/tasks/transaction-commit/analysis/semantic-validation/
```

Then run the comparison. The pinned jar is already at `tools/tla2tools.jar`,
so `--jar` is optional:

```sh
uv run tlabench evaluate-task-semantics \
  dataset/tasks/transaction-commit/task.yaml \
  dataset/tasks/transaction-commit/evaluator/golden \
  analysis/semantic-validation/contract.yaml \
  analysis/semantic-validation/config.cfg \
  --root dataset/tasks/transaction-commit \
  --timeout-seconds 60 \
  --output reaper-workspace/logs/transaction-commit-semantics.json
```

Two more steps are needed before the property can move:

1. Convert that JSON into the `identity.yaml` envelope that `_identity_passed`
   reads (`execution.audited_exact_config_semantics: true`, one `tasks` entry
   with `classification: pass`, `semantic_pass: true`, and the two `directions`
   with `verdict: pass`). No committed tool does this today.
2. Run `uv run tlacurator sync` to update `task.yaml`, `RATIONALE.md`, and
   `dataset/metadata.yaml`.

Until step 3 of section 7 lands, the command above will stop with
`ambiguous reachable state-variable declarations: rmState` before it reaches
SANY or TLC.

## 7. What gate 1 actually needs

1. **A closure resolver that keeps refinement instances.** Five of the six
   upstream roots re-declare variables through an `INSTANCE` of an abstract
   module. This is the normal shape of a refinement spec in
   `tlaplus/Examples`. The current rule rejects it fail-closed. A correct fix
   must keep the fail-closed default and add a narrow, audited rule, for
   example: attribute a variable to the root module when the root declares it,
   and treat a re-declaration in an instantiated module as the same variable.
   Do not relax the rule to "pick any owner".
2. **An `identity.yaml` envelope writer.** See section 2.5.
3. **A decision on renamed surfaces.** Four of the six goldens rename
   constants, rename variables, or restructure upstream records, because the
   scored prompts must not leak upstream identifiers. Exact bidirectional
   identity over a shared name space cannot express this. Either the contract
   gains an audited per-module substitution map, or gate 1 is redefined for
   these tasks as observable-projection trace equality under a recorded
   renaming, which is a weaker and differently named property. Do not label a
   renaming-tolerant relation `semantic_validation: satisfied` without changing
   the documented meaning in `docs/DATASET.md`.
4. **A source decision for the two tasks with no golden.** `readers-writers-fifo`
   and `ring-credit-termination` need a committed reference module before gate
   1 means anything for them. Their `golden_digest` entries should be resolved
   at the same time.

Realistic scope: at most one of the six (`transaction-commit`) is one
resolver change away from a real record. The other five need a policy decision
or new source artifacts.
