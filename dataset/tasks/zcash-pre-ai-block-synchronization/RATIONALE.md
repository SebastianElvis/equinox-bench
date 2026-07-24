# Zcash peer block synchronization

## Summary

This task models a message-level peer protocol that connects nodes and copies
missing blocks. Listener and synchronizer processes perform address discovery,
the version handshake, inventory requests, data requests, block transfer, and
parallel download from available peers.

## Why selected

This is a real distributed synchronization model rather than a teaching
example. It has explicit messages, multiple processes, connection state,
batched inventory, and repeated synchronization phases. It tests whether an
agent can preserve the difference between peer indexes, peer-set indexes,
block heights, hashes, channel messages, and process control state.

The exact upstream config checks two source properties over a finite two-peer
network. The unchanged run explores 727 distinct states and terminates quickly,
so it is suitable for repeated early evaluation. It is classified as storage
and replication consistency, not as consensus.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement `interface.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `not_satisfied` | the recorded bounded execution did not pass. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The root, config, three dependency modules, documentation, and license are
copied byte-for-byte from commit
`c0bc981c64af39a978d0b4d709d27c5c3cca8172`. This pin predates later commits
that name evaluated AI models. No transition, property, constant, finite
scope, or checker option is changed. The `semantic_validation` property
remains `unknown`.

**References.**

- [Pinned pre-AI repository](https://github.com/oxarbitrage/zcash-p2p-spec/tree/c0bc981c64af39a978d0b4d709d27c5c3cca8172)
- [Pinned PlusCal and TLA+ root](https://github.com/oxarbitrage/zcash-p2p-spec/blob/c0bc981c64af39a978d0b4d709d27c5c3cca8172/p2p.tla)
- [Pinned finite TLC config](https://github.com/oxarbitrage/zcash-p2p-spec/blob/c0bc981c64af39a978d0b4d709d27c5c3cca8172/p2p.cfg)
- [Pinned blockchain states](https://github.com/oxarbitrage/zcash-p2p-spec/blob/c0bc981c64af39a978d0b4d709d27c5c3cca8172/Blockchain.tla)
- [Upstream protocol documentation](https://github.com/oxarbitrage/zcash-p2p-spec/blob/c0bc981c64af39a978d0b4d709d27c5c3cca8172/README.md)
- [MIT license](https://github.com/oxarbitrage/zcash-p2p-spec/blob/c0bc981c64af39a978d0b4d709d27c5c3cca8172/LICENSE)
