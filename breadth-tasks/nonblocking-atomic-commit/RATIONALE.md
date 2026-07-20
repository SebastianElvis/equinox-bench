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

The structured prompt is a faithful prose paraphrase of the participant and
coordinator state, all base and nonblocking transitions, reliable-forwarding
discipline, crash model, fairness, and atomic-commit properties documented in
the immutable upstream `ACP_SB.tla` and `ACP_NB.tla` comments. It contains no
copied TLA+ expressions; only the separately declared observable API preserves
exact names.

Package status: `prompt_ready`. The source modules provide line-by-line
operational commentary for every transition and all scored safety/liveness
properties.
