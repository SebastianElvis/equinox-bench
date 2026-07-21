# Observable-interface generation audit

This audit constructs `observable-interface.yaml` only when four syntactic
facts are exact in committed repository bytes:

1. constants and variables come verbatim from the task's committed semantic
   contract;
2. the prompt's `Observable Interface` section explicitly classifies each
   required name as an action or operator;
3. every action and operator has an explicit signature; and
4. name and arity identify exactly one definition in the pinned upstream TLA+
   module closure.

The generator reads `HEAD` blobs. It does not inspect transition bodies to
infer protocol semantics, reinterpret combined labels such as
`Operators/actions`, or guess whether a helper should be an action. It also
requires the prompt to expose the semantic contract's `Init` and `Next`
entrypoints. Any uncertainty produces an unresolved audit record with a
machine-readable reason.

## Audited result

The current committed set contains 63 tasks with semantic contracts:

- 42 are automatically exact and have deterministic prospective interface
  hashes;
- three already have observable interfaces and are preserved for a separate
  provenance audit; and
- 18 remain unresolved.

The first source-grounded clarification batch converted ten formerly
ambiguous prompts without changing protocol semantics. Each edit only
separated action and operator labels or replaced an open-ended surface
description with exact names and arities already present uniquely in the
pinned source closure.

The second batch resolved three more flat interfaces: the annotated
Chang–Roberts instance and two VSR view-change variants. The remaining tasks
were not relabeled because their pinned closures contain duplicate required
definitions, omit a required definition, or disagree with the semantic
contract entrypoint.

The unresolved set is intentional. Common reasons include unclassified flat
prose, combined action/operator labels, missing exported helper definitions,
and duplicate definitions in a module closure. These are curator work items,
not candidates for heuristic generation.

Each generated interface pins hashes for the manifest, prompt, exact prompt
section, semantic contract, and every inspected upstream module. Symbol-level
evidence records the matching module, line, arity, immutable source URL, and
file digest.

## Reproduction

```sh
uv run python scripts/build_observable_interface_audit.py
uv run python scripts/build_observable_interface_audit.py --check
uv run pytest -q tests/test_observable_interface_generation_audit.py
```

After the audit is reviewed, generate and verify the exact subset with:

```sh
uv run python scripts/build_observable_interface_audit.py --write-interfaces
uv run python scripts/build_observable_interface_audit.py \
  --check --check-interfaces
```
