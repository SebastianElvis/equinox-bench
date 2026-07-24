# Chunk allocation and reuse

This artifact models concurrent chunk acquisition in KAME's long-lived pool allocator. It exercises allocation, ownership, and reuse interleavings in a real allocator rather than a benchmark-authored abstraction.

- Upstream root: [ChunkAlloc_microscopic.tla](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/ChunkAlloc_microscopic.tla)
- Immutable source revision: [0cd6abf](https://github.com/northriv/KAME/tree/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc)
- Artifact maturity: `provisional_recent`

The package is `prompt_ready`: its source-grounded prompt now states the
complete observable controls, domains, actions, and safety-property meanings
needed for bounded semantic reconstruction.
