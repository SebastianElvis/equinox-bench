# Raft

## Summary

This public development task asks an agent to formalize bounded Raft with
elections, replicated logs, current-term commitment, crash/recovery, and
delayed or reordered RPCs.

## Why selected

Raft is familiar enough to diagnose model behavior yet semantically demanding:
an executable model must connect persistent voting and log state to election
safety, log matching, leader completeness, and state-machine safety. Superficial
models commonly count stale acknowledgements, commit an older-term entry
directly, grant votes to stale candidates, erase durable state on crash, or
assume FIFO RPC delivery.

## Key semantic discriminators

- persistent `currentTerm`, `votedFor`, and log across crash/recovery;
- one quorum of up-to-date voters per successful election;
- previous-index/previous-term validation and conflicting-suffix truncation;
- unordered, delayed old-term vote and append messages;
- ballot-local acknowledgement counting;
- the current-term restriction on advancing a leader's commit index;
- leader-completeness and log-matching history checks; and
- weak-fair progress only on the explicitly selected non-crashing path.

## Provenance

The task is independently authored from the primary USENIX ATC paper and the
pinned CC BY 4.0 `raft.tla` artifact indexed by the official TLA+ Examples
corpus. It does not copy artifact expressions or identifiers beyond standard
Raft terminology.

## References

- Diego Ongaro and John Ousterhout,
  [*In Search of an Understandable Consensus Algorithm*](https://www.usenix.org/conference/atc14/technical-sessions/presentation/ongaro),
  USENIX ATC 2014.
- [Author-hosted paper](https://raft.github.io/raft.pdf).
- [Pinned CC BY 4.0 TLA+ artifact](https://github.com/ongardie/raft.tla/blob/6ecbdbcf1bcde2910367cdfd67f31b0bae447ddd/raft.tla).
- [Pinned official TLA+ Examples Raft index](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/raft/README.md).

## Review status

Machine audit is complete: direct TLA+ and genuine PlusCal submissions pass all
ten gates locally and in the network-disabled evaluator at task digest
`sha256:340c0d6e80e7b50f9797b217ac6a4a071c16729f409349a407d50bf4d4b6bbf6`.
The evidence contains 53/53 validated projected traces, 13/13
machine-distinguished mutants, five fairness counterfactuals, and a
21-configuration candidate-API isolation audit. Independent source-to-oracle
review, blind reconstruction, and release signoff remain pending.
