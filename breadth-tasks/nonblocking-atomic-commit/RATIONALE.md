# nonblocking-atomic-commit

## What it is

Specify the non-blocking atomic-commit protocol described by the Babaoğlu-Özalp-Toueg lineage, including its distributed decision behavior under the source model.

## Why it is chosen

It adds a classic transaction-commit family distinct from consensus and comes with an upstream executable TLC instantiation.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/acp/ACP_NB_TLC.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/acp/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
every copied file.

The semantic paragraph in `prompt.md` is derived only from the linked upstream
prose. No TLA+ comments or executable expressions were used to author that
paragraph. The Observable Interface was mechanically extracted after import:

- constants: `participants, yes, no, undecided, commit, abort, waiting, notsent, VARIABLES, participant, coordinator`
- variables: `participant, coordinator`
- detected Init/Next/Spec-family definitions: `Init, InitCoordinator, InitNB, InitParticipant, InitParticipantNB, Spec, SpecNB`
- checker entry points: `SPECIFICATION SpecNB`

Package status: `imported`: the byte-preserving artifact is validated, but the local upstream prose is too terse for a complete operational NL task. `prompt.md` is only a source-grounded draft and must be enriched from the linked paper or project documentation before promotion.
