# Wasp Bracha reliable broadcast

## Summary

This task models Bracha-style asynchronous reliable broadcast with a value
predicate. Correct nodes move through PROPOSE, ECHO, READY, and output steps.
Faulty nodes may fabricate any message at initialization.

## Why selected

It is a compact but behaviorally rich Byzantine task. It combines four quorum
thresholds, arbitrary faulty messages, monotone predicates, weak fairness,
agreement, validity, totality, and message-integrity checks. The source
finite configuration checks all of these properties with one Byzantine node.

The model comes from a production distributed-system repository, has an
Apache-2.0 license, and includes detailed protocol pseudocode and paper links.
No benchmark-authored protocol behavior or finite bound is needed.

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
| `bounded_execution` | `unknown` | the bounded execution record does not match the current package records. |
| `bounded_behavior_comparison` | `unknown` | the bounded behavior comparison record is stale. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: the bounded behavior comparison record is stale.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The source importer copied the executable model, exact TLC configuration, repository
documentation, and license byte-for-byte. `hidden-eval-data/manifest.yaml` records a hash
for every copied file. `task-input/prompt.md` preserves the source state, actions,
Byzantine abstraction, fairness, and configured properties.

**References.**

- [Immutable executable root](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/rbc/bracha/BrachaRBC.tla)
- [Immutable TLC configuration](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/rbc/bracha/BrachaRBC_N4F1.cfg)
- [Pinned repository](https://github.com/iotaledger/wasp-legacy/tree/856bf7f214ebd3d95c737cfdf45db9d16afd02f3)
- [Apache-2.0 license](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/LICENSE)
- [Bracha 1987 paper](https://doi.org/10.1016/0890-5401(87)90054-X)
- [Das, Xiang, and Ren 2021 paper](https://doi.org/10.1145/3460120.3484808)
