# one-communication-step-consensus

## What it is

Specify a consensus protocol designed to decide in one communication step under a clean-crash computation model. Preserve validity, agreement, weak agreement, and termination.

## Why it is chosen

It adds a non-Paxos consensus lineage whose fast decision goal, crash model, and four stated properties make a compact but strongly distinguishing task.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/c1cs/APc1cs.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/c1cs/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
every copied file.

The structured prompt is a faithful prose paraphrase of the state machine,
threshold branches, message actions, fairness, and properties documented in
the immutable upstream `c1cs.tla` comments and linked README. It contains no
copied TLA+ expressions; only the separately declared observable API preserves
exact names. The prompt explicitly preserves the pinned artifact's unusual
crash guard rather than silently correcting it.

Package status: `prompt_ready`. The detailed source comments and guarded
branches give a complete operational account of the modeled fast path.
