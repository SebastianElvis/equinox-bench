# Natural-language formalization task

## Model

Model a three-node intrusive orphan chain with separate occupancy and
structural-reference counts. An owner reference or an incoming chain link
keeps a node alive; changing the occupied-slot count does not directly change
the structural reference count. Each transition is one atomic operation, so
arbitrary interleavings represent concurrent owners, sweepers, adopters, and
freers without explicit thread state.

## State

The distinct nodes are `N1`, `N2`, and `N3`, and `NIL` is outside that set.
`AllowReown` enables adoption, `AllowLiveRemoval` enables an intentionally
unsafe sweep rule, and natural numbers `MaxGen` and `MaxPush` bound adoption
and insertion. `head` and `nxt` encode the chain; `filled` maps each node to
zero or one; `owned` records an owner reference; `released` records
reclamation; `gen` and `pushes` count adoption and insertion; and
`bad_release` is a sticky indication that a nonempty node was reclaimed.

Initially the chain is empty, all nodes are owned, N1 and N2 are nonempty,
N3 is empty, no node is released, and the counters and sticky flag are reset.

## Shared-memory interaction

`ChainIn(n)` counts incoming successor links plus the head link.
`Refcnt(n)` is that count plus one when the node is owned. Allocation and
freeing change only occupancy. Owner exit either drops an empty node's owner
reference or atomically transfers a nonempty node from ownership to a new
head link. The normal sweep rule removes only empty nodes while preserving
their successor. Adoption atomically exchanges the head link for an owner
reference.

## Transitions

`Alloc(n)` fills an empty owned node. `Free(n)` empties a live node.
`OwnerExitEmpty(n)` drops ownership of an empty node.
`OwnerExitNonEmpty(n)` transfers a nonempty owned node to the chain head and
increments `pushes`. `SweepRelink(p)` bypasses an eligible successor.
`HeadAdvance` removes an eligible head. `Adopt(n)` pops the named head into
ownership and increments `gen`. `Release(n)` reclaims a zero-reference node,
clears its successor, and records reclamation while nonempty. `Next` chooses
any enabled operation, and `Spec` permits stuttering.

## Faults

There are no crashes, weak-memory effects, explicit thread failures, or
allocation failures. `AllowLiveRemoval` false is the intended dead-only
sweeping design; true deliberately admits removal of nonempty nodes to expose
the lifetime rule.

## Fairness

`Fairness` applies weak fairness to `HeadAdvance` and, for every node, to
`SweepRelink(n)`, `Release(n)`, `OwnerExitEmpty(n)`, and
`OwnerExitNonEmpty(n)`. `SpecLive` adds these assumptions to the behavior.

## Properties

`TypeOK` checks state domains. `Inv_NoBadRelease` and
`Inv_NonEmptyHasRef` require every unreleased nonempty node to retain a
reference. `Inv_NoDanglingNext`, `Inv_HeadAlive`, and `Inv_ReleasedNoRefs`
protect link lifetime. `Hops(n, i)` follows a bounded chain traversal and
`Inv_Acyclic` requires it to reach `NIL`. `Liveness` requires a node that
eventually remains both empty and unreferenced to eventually be released.

## Observable Interface

Expose exactly:

- Constants: `N1`, `N2`, `N3`, `NIL`, `AllowReown`, `AllowLiveRemoval`,
  `MaxGen`, `MaxPush`
- Variables: `head`, `nxt`, `filled`, `owned`, `released`, `gen`, `pushes`,
  `bad_release`
- Actions: `Alloc(n)`, `Free(n)`, `OwnerExitEmpty(n)`,
  `OwnerExitNonEmpty(n)`, `SweepRelink(p)`, `HeadAdvance`, `Adopt(n)`,
  `Release(n)`
- Operators: `Nodes`, `ChainIn(n)`, `Refcnt(n)`, `TypeOK`, `Init`, `Next`,
  `Spec`, `Fairness`, `SpecLive`, `Inv_NoBadRelease`,
  `Inv_NonEmptyHasRef`, `Inv_NoDanglingNext`, `Inv_HeadAlive`,
  `Inv_ReleasedNoRefs`, `Hops(n, i)`, `Inv_Acyclic`, `Liveness`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases KAME's pinned
[separate-counts orphan-chain model](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/OrphanChain_pathB.tla),
[TLA+ suite README](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/README.md),
and [orphan-chain design note](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/design/ORPHAN_CHAIN_INTEGRATION.md).
