# Orphan-chain adoption

This artifact models ownership transfer when an allocator thread adopts an orphaned chunk chain. It tests reclamation across ownership handoff rather than only local allocation and freeing.

- Upstream root: [OrphanChain_adopt.tla](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/OrphanChain_adopt.tla)
- Immutable source revision: [0cd6abf](https://github.com/northriv/KAME/tree/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc)
- Artifact maturity: `provisional_recent`

The package remains `imported`: its prose has not yet passed the independent NL reconstruction sufficiency audit.
