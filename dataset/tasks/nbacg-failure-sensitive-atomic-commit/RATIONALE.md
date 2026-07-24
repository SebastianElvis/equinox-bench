# Failure-sensitive non-blocking atomic commit

## Summary

This task models asynchronous non-blocking atomic commitment with binary
votes, clean crashes, and local failure-detector values. Processes send their
votes, receive abstract vote counts, and decide commit or abort.

## Why selected

The task combines atomic-commit safety, validity, termination, failures, a
failure detector, asynchronous messages, and weak fairness. The official
finite TLC configuration checks a type invariant and four temporal properties
over almost 25,000 distinct states. It is therefore a ready upstream semantic
contract rather than a hand-written benchmark model.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The breadth importer copied the executable root, the upstream TLC
configuration, the upstream documentation, and the MIT license byte-for-byte.
`task.yaml` records the immutable commit and SHA-256 digest of every
copied file. `PROMPT.md` describes the source model in natural language and
keeps the source operator and variable names needed by the observable API.

**References.**

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/nbacg_guer01/nbacg_guer01.tla)
- [Immutable upstream TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/nbacg_guer01/nbacg_guer01.cfg)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/nbacg_guer01/README.md)
- [Original Information Processing Letters paper](https://doi.org/10.1016/S0020-0190(00)00204-1)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
