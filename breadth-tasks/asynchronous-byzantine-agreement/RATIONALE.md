# asynchronous-byzantine-agreement

## What it is

Specify asynchronous agreement in a Byzantine computation model, following the Bracha-Toueg consensus and broadcast lineage. Preserve correctness, agreement, and unforgeability.

## Why it is chosen

It contributes a paper-backed asynchronous Byzantine task with adversarial behavior and three explicit safety obligations.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/aba-asyn-byz/aba_asyn_byz.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/aba-asyn-byz/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
every copied file.

The semantic paragraph in `prompt.md` is derived only from the linked upstream
prose. No TLA+ comments or executable expressions were used to author that
paragraph. The Observable Interface was mechanically extracted after import:

- constants: `N, T, F`
- variables: `nSntE, nSntR, nRcvdE, nRcvdR, nByz, pc`
- detected Init/Next/Spec-family definitions: `Init, Init0, Init1, Next, Spec, Spec0`
- checker entry points: `SPECIFICATION Spec`

Package status: `imported`: the byte-preserving artifact is validated, but the local upstream prose is too terse for a complete operational NL task. `prompt.md` is only a source-grounded draft and must be enriched from the linked paper or project documentation before promotion.
