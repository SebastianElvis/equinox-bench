# Zcash peer block synchronization

## What it is

This task models a message-level peer protocol that connects nodes and copies
missing blocks. Listener and synchronizer processes perform address discovery,
the version handshake, inventory requests, data requests, block transfer, and
parallel download from available peers.

## Why it is chosen

This is a real distributed synchronization model rather than a teaching
example. It has explicit messages, multiple processes, connection state,
batched inventory, and repeated synchronization phases. It tests whether an
agent can preserve the difference between peer indexes, peer-set indexes,
block heights, hashes, channel messages, and process control state.

The exact upstream config checks two source properties over a finite two-peer
network. The unchanged run explores 727 distinct states and terminates quickly,
so it is suitable for repeated early evaluation. It is classified as storage
and replication consistency, not as consensus.

## References

- [Pinned pre-AI repository](https://github.com/oxarbitrage/zcash-p2p-spec/tree/c0bc981c64af39a978d0b4d709d27c5c3cca8172)
- [Pinned PlusCal and TLA+ root](https://github.com/oxarbitrage/zcash-p2p-spec/blob/c0bc981c64af39a978d0b4d709d27c5c3cca8172/p2p.tla)
- [Pinned finite TLC config](https://github.com/oxarbitrage/zcash-p2p-spec/blob/c0bc981c64af39a978d0b4d709d27c5c3cca8172/p2p.cfg)
- [Pinned blockchain states](https://github.com/oxarbitrage/zcash-p2p-spec/blob/c0bc981c64af39a978d0b4d709d27c5c3cca8172/Blockchain.tla)
- [Upstream protocol documentation](https://github.com/oxarbitrage/zcash-p2p-spec/blob/c0bc981c64af39a978d0b4d709d27c5c3cca8172/README.md)
- [MIT license](https://github.com/oxarbitrage/zcash-p2p-spec/blob/c0bc981c64af39a978d0b4d709d27c5c3cca8172/LICENSE)

## Source status

The root, config, three dependency modules, documentation, and license are
copied byte-for-byte from commit
`c0bc981c64af39a978d0b4d709d27c5c3cca8172`. This pin predates later commits
that name evaluated AI models. No transition, property, constant, finite
scope, or checker option is changed. Semantic calibration is still required
before official scoring.
