# Two Phase Commit Protocol

## What it is

The upstream Two-Phase Commit protocol specification from the Consensus on Transaction Commit artifact family.

## Why it is chosen

It is the canonical coordinator-based commit baseline and enables direct comparison with non-blocking and Paxos-based commit protocols.

## References

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit/TwoPhase.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit/README)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt status

The repository's existing breadth importer copied the executable root, its
locally resolved TLA+ dependency closure, all selected upstream TLC
configurations, the cited upstream documentation, and the MIT license
byte-for-byte. `breadth-task.yaml` records the immutable commit and SHA-256
digest of every copied file.

The structured prompt is a faithful prose paraphrase of the safety
abstraction, state, message model, initialization, and every action documented
in the immutable upstream `TwoPhase.tla` comments. It contains no copied TLA+
expressions; only the separately declared observable API preserves exact
names.

Package status: `prompt_ready`. The unusually detailed source commentary is a
complete operational description and explicitly identifies omitted liveness
and message-receipt behavior.
