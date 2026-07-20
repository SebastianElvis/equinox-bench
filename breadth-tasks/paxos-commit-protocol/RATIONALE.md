# Paxos Commit Protocol

## What it is

The upstream Paxos Commit specification from the Consensus on Transaction Commit artifact family.

## Why it is chosen

It combines per-resource-manager consensus instances into non-blocking transaction commitment and is a substantially richer counterpart to Two-Phase Commit.

## References

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit/PaxosCommit.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit/README)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt status

The repository's existing breadth importer copied the executable root, its
locally resolved TLA+ dependency closure, all selected upstream TLC
configurations, the cited upstream documentation, and the MIT license
byte-for-byte. `breadth-task.yaml` records the immutable commit and SHA-256
digest of every copied file.

The structured prompt is a faithful prose paraphrase of the safety
abstraction, message schema, initialization, leader, acceptor, resource-
manager, and decision actions documented in the immutable upstream
`PaxosCommit.tla` comments. It contains no copied TLA+ expressions; only the
separately declared observable API preserves exact names.

Package status: `prompt_ready`. The source commentary is sufficiently
operational to reconstruct each phase and its quorum guards without consulting
the executable expressions.
