# parallel-misra-reachability

## What it is

Specify the multiprocess implementation of Misra's graph-reachability algorithm. Concurrent workers compute the nodes reachable from a starting node, and the implementation must refine the sequential safety behavior.

## Why it is chosen

It combines parallel work, graph exploration, refinement, and machine-checked safety proofs in a mature upstream artifact.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MisraReachability/APParReach.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MisraReachability/README)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
every copied file.

The semantic paragraph in `prompt.md` is derived only from the linked upstream
prose. No TLA+ comments or executable expressions were used to author that
paragraph. The Observable Interface was mechanically extracted after import:

- constants: `Nodes, Succ, Root, Procs, VARIABLES, marked, vroot, pc, u, toVroot`
- variables: `marked, vroot, pc, u, toVroot`
- detected Init/Next/Spec-family definitions: `Init, Next, Spec`
- checker entry points: `INIT Init, NEXT Next`

Package status: `prompt_ready`: the local upstream prose provides enough operational detail for this breadth-pass draft. Hidden semantic tests are not attached.
