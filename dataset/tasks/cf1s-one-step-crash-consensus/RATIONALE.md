# One-step crash consensus

## Summary

This task models the one-step part of a binary consensus algorithm. Processes
propose zero or one, collect abstract vote counts, and either decide a value or
fall back to the underlying consensus algorithm. A bounded number of processes
may fail before proposing.

## Why selected

The model combines a strict resilience threshold, failure accounting,
asynchronous receipt, weak fairness, and temporal one-step guarantees. The
official finite TLC configuration already checks its type invariant and both
temporal properties. This makes the artifact useful without inventing a new
transition system or checker configuration.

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
| `semantic_validation` | `satisfied` | the semantic contract passed exact bidirectional source identity. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `task_definition` is `unknown`: the observable interface is missing.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The breadth importer copied the executable root, the upstream TLC
configuration, the upstream documentation, and the MIT license byte-for-byte.
`task.yaml` records the immutable commit and SHA-256 digest of every
copied file. `PROMPT.md` describes the source model in natural language and
keeps the source operator and variable names needed by the observable API.
The pinned source has unusual `Faulty` counter behavior in its `V1` branch;
the prompt states that behavior instead of repairing it.

**References.**

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/cf1s-folklore/cf1s_folklore.tla)
- [Immutable upstream TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/cf1s-folklore/cf1s_folklore.cfg)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/cf1s-folklore/README.md)
- [Original DSN 2006 paper](https://doi.org/10.1109/DSN.2006.47)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
