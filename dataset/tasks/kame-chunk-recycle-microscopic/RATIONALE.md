# Microscopic chunk recycling

This artifact models concurrent recycling and stale-read behavior at the allocator chunk boundary. It contributes a machine-checkable reclamation failure mode whose upstream configuration exposes a stale-read witness.

- Upstream root: [ChunkRecycle_microscopic.tla](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/ChunkRecycle_microscopic.tla)
- Immutable source revision: [0cd6abf](https://github.com/northriv/KAME/tree/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc)
- Artifact maturity: `provisional_recent`

The package remains `imported`: its prose has not yet passed the independent NL reconstruction sufficiency audit.
