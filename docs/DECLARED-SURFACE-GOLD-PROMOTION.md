# Deterministic declared-surface gold promotion

## Purpose

`scripts/promote_declared_surface_gold_probe.py` converts passing records from
a frozen declared-surface gold-probe JSON report into permanent task-local
semantic sidecars. It automates the mechanical promotion step only; it does
not run TLC, Docker, an agent, or a model, and it never updates readiness,
scaffolding-audit, scored-slate, or planning registries.

Only records whose `classification` is exactly `pass` are eligible. Every
eligible record must also preserve:

- `semantic_pass: true`;
- `semantic_equivalence_assessed: true`;
- `official_pass: null`; and
- passing oracle-to-candidate and candidate-to-oracle evidence with positive
  generated and distinct state counts.

Non-passing records are ignored rather than converted into sidecars.

## Inputs and deterministic outputs

For each passing record, the utility plans:

- `<package>/semantic-contract.yaml`; and
- `<package>/semantic-small.cfg`.

With `--calibration-stubs`, it also plans
`docs/calibration/<task-id>-bounded-semantic-gold.md`. The stub records the
frozen report path and SHA-256, source and configuration hashes, exact state
counts and durations, `official_pass: null`, and the finite identity-control
limitations. It is an evidence stub, not a new evaluation.

Contract constants and variables preserve the frozen report order. The finite
configuration is the report's exact `constants_only` extraction followed by
one conventional final newline when nonempty; an empty extraction produces a
zero-byte file. Audited `nullary_operator_overrides`, when present, are
re-derived from the frozen source and configuration and preserved in the
contract.

The JSON summary printed by the command includes the frozen report digest,
probe version, ordered promoted task IDs, every planned path, and the SHA-256
of every planned file. It always records `official_pass: null`.

## Fail-closed validation

Before writing any file, the utility validates the entire batch:

1. The report is a regular, non-symlink file inside the selected workspace,
   uses schema version 1.0, is diagnostic-only, and has no official verdict.
2. Task, package, manifest, root, and configuration paths are normalized and
   remain inside the workspace and task package.
3. The exact source and imported configuration bytes match both the frozen
   report hashes and manifest-local provenance records.
4. The source is re-parsed with the deterministic scaffolding declaration
   parser. Its outer module, complete constants, and complete variables must
   exactly match the frozen record.
5. Recomputing the candidate by changing only the outer module header must
   reproduce the recorded byte offset, candidate SHA-256, and reversible
   rename evidence.
6. The report's finite scope SHA-256 and source-configuration metadata must
   agree, and extracting constants again from the imported configuration must
   reproduce the exact scope text.
7. Any nullary-operator override mapping and line-level evidence must exactly
   match a fresh conservative inference from the frozen source and imported
   configuration.
8. The semantic contract must pass its typed identifier, uniqueness,
   disjointness, and operator-override collision validation.
9. Every destination parent must remain inside the workspace, all destination
   paths must be unique, and no destination file or symlink may already
   exist.

The preflight covers every passing task before `execute_promotions` creates
anything. Writes use exclusive file creation, so a destination created by
another process after preflight also causes failure rather than overwrite.
The utility never edits, merges, or replaces an existing sidecar or
calibration document.

## Usage

Validate a frozen report and inspect the exact plan without writing:

```sh
uv run python scripts/promote_declared_surface_gold_probe.py \
  registry/frozen-probe.json \
  --dry-run
```

Promote all passing records:

```sh
uv run python scripts/promote_declared_surface_gold_probe.py \
  registry/frozen-probe.json
```

Promote and create per-task calibration evidence stubs:

```sh
uv run python scripts/promote_declared_surface_gold_probe.py \
  registry/frozen-probe.json \
  --calibration-stubs
```

An already-promoted batch is expected to fail because its task-local
destinations exist. This is intentional idempotency-by-refusal: the tool
cannot silently regenerate files against a changed report or working tree.

## Tests and limitations

`tests/test_promote_declared_surface_gold_probe.py` exercises deterministic
planning, pass-only selection, exact contract and zero/nonzero scope output,
optional evidence stubs, dry-run behavior, batch-wide preflight, source and
configuration drift, scope drift, and declaration-surface drift.

The utility trusts the frozen report's semantic run as evidence only after
checking its recorded gates. It does not repeat that run, establish unbounded
equivalence, assess an agent submission, or create an official benchmark
verdict. Human review remains required before treating a generated
calibration stub as publication-ready prose.

## Sustainable probe batches after v3

`scripts/run_declared_surface_gold_probe.py` accepts repeatable
`--exclude-report` arguments for v4 and later batches. This avoids manually
constructing a derived exclusion report and ensures that every previously
probed task is excluded from the next deterministic smallest-root selection.

For example, a future v4 invocation can exclude the three frozen predecessor
batches in explicit chronological order:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --exclude-report registry/declared-surface-gold-probe-smallest10.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v2.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v3.json \
  --probe-version declared-surface-smallest10-v4 \
  --output registry/declared-surface-gold-probe-smallest10-v4.json
```

This command is illustrative; creating a new probe report still runs the
network-disabled Docker evaluator and should be done as a separately reviewed
calibration milestone.

When fewer than ten eligible declared-surface candidates remain, the final
batch must state its smaller size explicitly with `--probe-count N`, where
`N` is between one and ten. Reports record that count and validation requires
an exact unique-task match. The default remains ten, so an unexpectedly
depleted selector fails before producing a report rather than silently
changing batch size.

## Audited nullary self-assignment retry

The default probe remains fail-closed and does not infer operator overrides.
An explicit retry may be requested with:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --frozen-input registry/frozen-probe.json \
  --audited-nullary-self-override-retry \
  --probe-version declared-surface-nullary-retry-v1 \
  --output registry/declared-surface-nullary-retry-v1.json
```

This mode exists for imported TLC configurations that assign a model value to
a root-module nullary operator, such as `NoVal = NoVal`. It accepts an
assignment only when all of the following hold:

- the imported `CONSTANT` or `CONSTANTS` block contains exactly one simple
  `Name = Name` assignment;
- the name is verified at source line level as exactly one unindented,
  outer-module, nullary `Name == ...` definition;
- the name is not a declared constant or variable;
- the name does not collide with `Init`, `Next`, either module name, evaluator
  wrapper identifiers, or generated override-binding names; and
- the exact source/configuration hashes still match the frozen probe input.

Non-self assignments, `<-` substitutions, duplicate assignments, unknown or
parameterized definitions, declared constants, and collisions reject the
whole retry before Docker starts. The report records the inferred mapping and
an attestation containing the policy version, source and configuration hashes,
and exact source/configuration line numbers and text. Promotion never trusts
this attestation alone: it recomputes the mapping and evidence from the frozen
files and requires byte-for-byte structured equality.

The flag performs a real network-disabled diagnostic rerun. Documentation and
unit tests do not invoke it automatically, and it still cannot produce an
official benchmark verdict.

## Source-grounded SANY operator-export preflight

The default selector remains fail-closed: a root is eligible only when the
immutable root file textually defines both `Init` and `Next`. Small upstream
model-checking roots often inherit those operators through one or more
`EXTENDS` declarations or an unnamed top-level `INSTANCE`, so an explicit
selector mode can ask the pinned SANY semantic analyzer to resolve the public
operator surface instead of inferring it from text:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --sany-operator-export-preflight \
  --operator-export-rank-limit 18 \
  --probe-count 10 \
  --probe-version declared-surface-export-preflight-v1 \
  --output registry/declared-surface-export-preflight-v1.json
```

Before SANY runs, the preflight reconstructs the exact manifest-declared
`root`, `dependency`, and `external_dependency` TLA+ closure, verifies every
file hash, rejects flattened module-name collisions, and writes a fixed query
module. That query `EXTENDS` the root and defines `ExportedInit` and
`ExportedNext` by referencing the unqualified exported operators `Init` and
`Next`. This accepts transitive `EXTENDS` and unnamed top-level `INSTANCE`
exports. A named instance such as `Nested == INSTANCE Base` does not export
unqualified names and therefore fails.

The first application is deliberately bounded to the 18 smallest
high-confidence, contract-free roots by the preexisting deterministic
`(source_bytes, task_id)` order. The report records each raw candidate rank,
the exact `Init`/`Next` references, root and manifest hashes, a sorted
path/hash/size inventory of the imported module closure, fixed query-module
hash, pinned TLA+ Tools JAR hash, SANY class, exit/timeout status, and hashes
of SANY stdout and stderr. Report validation recomputes every source-side and
toolchain hash without rerunning SANY.

The same preflight now reconstructs the root's complete exported state vector
instead of assuming that an empty outer `VARIABLES` declaration means a
stateless protocol. It follows the manifest-attested transitive `EXTENDS`
closure in deterministic source order and records, for every variable, its
name, declaration module, repository path, file SHA-256, source line and text,
and the exact sequence of `EXTENDS` edges from the selected root. Duplicate
exported declarations, substituted unnamed instances, malformed imports, or
hash drift fail closed. An unnamed `INSTANCE` may export `Init` and `Next`, but
its module variables are parameters to instantiated definitions and therefore
are not added as declarations in the root state vector.

Fresh preflight reports carry this evidence beside the SANY operator
attestation and use the recovered names in the temporary semantic contract,
so the bidirectional wrapper compares the inherited state rather than failing
contract validation on an empty vector. A frozen preflight report created
before this evidence existed remains independently valid; when selected for a
targeted retry, the runner rederives and attaches the state declaration
evidence from the same immutable manifest closure before Docker starts.
Promotion recomputes the evidence again and permits the contract variables to
differ from the root file's textual declaration only by that exact attested
exported vector.

This is a selector preflight, not a semantic probe or an official score. It
cannot be combined with `--frozen-input`, does not create a TLA+ transition
system, and does not weaken later header-rename, imported-configuration,
bidirectional TLC, or promotion checks. Without the explicit flag, no SANY
operator lookup occurs and inherited-only roots retain the reason
`init_next_not_verified`.

For a targeted retry, pass the original frozen report with `--frozen-input`
and repeat `--frozen-task-id TASK` for the exact subset. The runner verifies
the frozen report hash, requires every requested ID to occur exactly once,
preserves the original deterministic task order, records the selected IDs,
and requires `--probe-count` to match. This avoids copying or rewriting large
frozen task records merely to retry a documented infrastructure subset.

## Audited imported-config binding retry

Some upstream TLC configurations contain bindings that are neither constants
declared in the root module nor root nullary-operator overrides. The diagnostic
probe keeps rejecting these by default. A frozen batch may opt into the
separate `--audited-config-binding-retry` mode.

This mode recognizes only four source-grounded cases:

- a constant declared exactly once by a directly `EXTENDS`-imported local
  module, which is added to the semantic contract's shared constant surface;
- a variable declared exactly once by a directly `EXTENDS`-imported local
  module, which is added to the complete shared state vector;
- a configuration-only model-value declaration `Name = Value`, where both
  sides are simple identifiers and `Name` is absent from root declarations,
  root operators, and task-local declarations; or
- a finite operator scope in the pinned `Model.tla` companion of `Model.cfg`.
  The companion must directly extend the oracle, declare no variables, declare
  exactly the configuration model values, and define every otherwise missing
  `RootConstant <- Operator` target as one single-line nullary expression over
  only those model values. The evaluator declares those values and reproduces
  those exact audited expressions in its wrapper; it does not copy actions or
  protocol transitions.

The inference records exact configuration lines, root/configuration hashes,
and both a deterministic path/hash inventory and the narrower transitive
`EXTENDS` closure reachable from the selected root. Only that reachable closure
is parsed for inherited protocol constants, variables, and operators; unrelated
proof-library or alternate-model modules cannot create spurious ambiguity or
parser failures. The exact finite-model companion matching the selected `.cfg`
is audited separately when present. Every configuration-only model-value name
must still be absent from the reachable closure and its audited companion.
Ambiguous module resolution, duplicate assignments or source declarations,
stateful finite scopes, multiline or dependency-bearing scope expressions,
compound model-value right-hand sides, and names found in an unaudited local
module all reject the retry before Docker starts. Root operator self-bindings
remain the responsibility of the distinct nullary self-assignment retry; the
two explicit modes remain mutually exclusive.

The same source audit preserves operator-valued constant signatures. A root
declaration such as `CONSTANT Lookup(_)` is recorded in the contract as the
exact positive arity for `Lookup`; the wrapper then declares `Lookup(_)`, not
a nullary `Lookup`. The finite configuration must bind that constant exactly
once with TLC's `<-` operator-binding syntax. For this conservative retry, the
right-hand side must be one simple root operator whose audited definition has
the same arity. Because the generated wrapper does not inherit unqualified
root helpers, the audit also copies that one single-line helper expression and
its exact formal-parameter list into the wrapper environment. The expression
may reference only its formals, declared root constants, Boolean literals,
and record-field labels. Both oracle and candidate instances receive the same
wrapper constant, and TLC binds that constant to this shared helper. The
report records the pinned root path/hash, signature, and expression; promotion
recomputes all of them. Missing bindings, compound or qualified expressions,
unsupported declaration syntax, duplicate declarations, and arity mismatches
fail before Docker starts. Nullary contracts remain unchanged because the
arity map is optional and contains only parameterized constants.

The retry also handles source-grounded operator bindings exported through the
same closure. For `Name <- FiniteName`, `FiniteName` must have one reachable,
single-line, nullary definition whose expression depends only on audited
constants, Boolean literals, and record labels. The wrapper reproduces that
exact helper expression and preserves the upstream TLC substitution. A locally
declared left-hand operator records its declaration path and line; a standard
library operator such as `Nat` records the unresolved external `EXTENDS`
modules that SANY/TLC must resolve later. Self assignments of reachable
nullary operators, such as `NoNode = NoNode`, are recorded as exported
operator overrides and use the existing module-qualified wrapper override
mechanism. Thus inherited constants, state, finite operator substitutions, and
nullary overrides can be composed in one config-binding retry without copying
any protocol transition.

The resulting semantic sidecar records configuration-only model values
explicitly. The evaluator permits only those exact name/value assignments and
continues to reject every undeclared `=` binding. Promotion recomputes all
binding classifications and evidence from pinned files rather than trusting
the report. This is evaluator plumbing for upstream TLC configuration
semantics; it does not add or reconstruct protocol transitions.

For two or more reports, the generated selection metadata contains an ordered
`exclude_reports` list of objects with exact repository-relative `path` and
`sha256` fields. The legacy `exclude_report` and
`exclude_report_sha256` fields are null, while `excluded_task_ids` contains
the sorted union used by selection.

The report list preserves command-line order. Task IDs are unioned and sorted
for deterministic selection; an ID appearing in more than one valid
predecessor report is excluded once. Duplicate report paths, duplicate task
IDs within one report, paths outside the repository, symlinks, missing files,
path/hash drift, malformed task lists, or combining any exclusion report with
`--frozen-input` fail closed.

A single `--exclude-report` intentionally retains the historical
`exclude_report` and `exclude_report_sha256` fields and does not add
`exclude_reports`. The programmatic
`build_report(exclude_report=...)` interface has the same legacy behavior, so
the frozen v1, v2, and v3 reports continue to validate. New programmatic
callers may pass `exclude_reports=[...]`; they must not combine that argument
with `exclude_report` or `frozen_input`.
