# abstract-thread-barrier

## What it is

Specify an abstract thread barrier. Every process must reach the barrier before any process can leave it and begin the next phase.

## Why it is chosen

It provides the canonical synchronization abstraction and an explicit safety property that no process leaves while another remains outside.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/barriers/APBarrier.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/barriers/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
every copied file.

The semantic paragraph in `prompt.md` is derived from the linked upstream
prose and audited against the imported executable artifact. The two
observable control values and action signatures are stated explicitly because
the bounded evaluator compares the complete observable state and the task
requires the legacy API. The Observable Interface was mechanically extracted
after import:

- constants: `N`
- variables: `pc`
- required actions: `b0(self), b1`
- detected Init/Next/Spec-family definitions: `Init, Next, Spec`
- checker entry points: `SPECIFICATION Spec`

Package status: `semantic_contract`: the imported root has a validated bounded
bidirectional semantic sidecar and a source-action coverage check.
