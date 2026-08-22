# parallel-misra-reachability

## Summary

Specify the multiprocess implementation of Misra's graph-reachability algorithm. Concurrent workers compute the nodes reachable from a starting node, and the implementation must refine the sequential safety behavior.

## Why selected

It combines parallel work, graph exploration, refinement, and machine-checked safety proofs in a mature source module.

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

The source importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `hidden-eval-data/manifest.yaml` records a SHA-256 digest for
every copied file.

The behavior paragraph in `task-input/prompt.md` is derived only from the linked source
prose. No TLA+ comments or executable expressions were used to author that
paragraph. The Observable Interface was mechanically extracted after import:

- constants: `Nodes, Succ, Root, Procs, VARIABLES, marked, vroot, pc, u, toVroot`
- variables: `marked, vroot, pc, u, toVroot`
- detected Init/Next/Spec-family definitions: `Init, Next, Spec`
- checker entry points: `INIT Init, NEXT Next`

Package status: `prompt_ready`: the local source documentation provides enough operational detail for this initial review draft. Hidden behavior tests are not attached.

**References.**

- [source protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MisraReachability/APParReach.tla)
- [source prose used for the behavior prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MisraReachability/README)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
