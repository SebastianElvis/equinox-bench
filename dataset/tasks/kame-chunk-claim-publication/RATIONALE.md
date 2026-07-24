# Chunk claim publication

This artifact models the publication protocol used when threads claim shared allocator chunks. It isolates a compact but semantically distinct publication race with an upstream finite TLC configuration.

- Upstream root: [ChunkClaim.tla](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/ChunkClaim.tla)
- Immutable source revision: [0cd6abf](https://github.com/northriv/KAME/tree/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc)
- Artifact maturity: `provisional_recent`

The package remains `imported`: its prose has not yet passed the independent NL reconstruction sufficiency audit.
