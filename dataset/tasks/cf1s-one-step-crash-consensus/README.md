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
temporal properties. This makes the module useful without inventing a new
transition system or checker configuration.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The breadth importer copied the executable root, the source TLC
configuration, the source documentation, and the MIT license byte-for-byte.
`hidden-eval-data/manifest.yaml` records the immutable commit and SHA-256 digest of every
copied file. `task-input/prompt.md` describes the source model in natural language and
keeps the source operator and variable names needed by the observable API.
The pinned source has unusual `Faulty` counter behavior in its `V1` branch;
the prompt states that behavior instead of repairing it.

**References.**

- [Immutable source executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/cf1s-folklore/cf1s_folklore.tla)
- [Immutable source TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/cf1s-folklore/cf1s_folklore.cfg)
- [Immutable source documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/cf1s-folklore/README.md)
- [Original DSN 2006 paper](https://doi.org/10.1109/DSN.2006.47)
- [Pinned source repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
