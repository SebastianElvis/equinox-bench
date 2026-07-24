# Natural-language formalization task

## Model

Model a three-node intrusive orphan chain whose head and successor links carry
structural references. A live node optionally carries one additional self
reference. Individual threads are abstracted away: every transition is one
atomic memory operation, and arbitrary transition interleavings represent
concurrent free, sweep, reuse, insertion, and reclamation operations.

## State

The distinct node constants are `N1`, `N2`, and `N3`; `NIL` is not a node.
`SelfRef` enables the live-node self reference, `AllowReown` enables reuse,
and natural numbers `MaxGen` and `MaxPush` bound reuse and insertion.
`head` names the first node or `NIL`; `nxt` maps nodes to a successor or
`NIL`; `filled` maps nodes to zero or one live-slot indication; `released`
records reclamation; `gen` and `pushes` count reuse and insertion; and
`bad_release` is a sticky record of reclamation while nonempty.

Initially the chain is N1 followed by empty N2 followed by N3. N1 and N3 are
nonempty, no node is released, and all counters and the sticky flag are zero
or false.

## Shared-memory interaction

`ChainIn(n)` counts incoming successor links plus a possible head reference.
`StructRefs(n)` adds a self reference exactly when `SelfRef` is enabled and
the node is nonempty. A node is reclaimable only when this total is zero.
Sweepers may bypass dead successors, dead nodes may clear their own successor,
and owners may insert an off-chain live node at the head. Reuse is an atomic
promotion permitted only while a dead node still has a structural reference.

## Transitions

`Free(n)` changes a live node to empty. `Revive(n)` changes an eligible empty
node to live and increments `gen`. `SweepRelink(p)` makes a predecessor bypass
its dead successor. `SelfResetNext(c)` lets a dead node clear its own successor.
`HeadAdvance` bypasses a dead head. `Push(n)` inserts a live off-chain node at
the head and increments `pushes`. `Release(n)` reclaims a zero-reference node,
clears its successor, and records a bad release if it was nonempty. `Next`
chooses any enabled transition, and `Spec` permits stuttering.

## Faults

There are no crashes, weak-memory effects, allocation failures, or explicit
threads. Setting `SelfRef` false is an intentionally unsafe lifetime variant;
bounded reuse and head insertion are workload controls rather than faults.

## Fairness

`Fairness` requires weak fairness for `HeadAdvance`, every
`SweepRelink(n)`, and every `Release(n)`. It does not require insertion or
reuse. `SpecLive` combines the behavior with those assumptions.

## Properties

`TypeOK` checks all state domains. `Inv_NoBadRelease` and
`Inv_LiveNeverReleased` prevent reclaiming live content.
`Inv_NoDanglingNext`, `Inv_HeadAlive`, and `Inv_ReleasedNoIncoming` prevent
references to reclaimed nodes. `Hops(n, i)` follows up to a bounded number of
links, and `Inv_Acyclic` requires every such traversal to terminate at `NIL`.
`Liveness` requires every node that eventually stays empty forever to
eventually be released.

## Observable Interface

Expose exactly:

- Constants: `N1`, `N2`, `N3`, `NIL`, `SelfRef`, `AllowReown`, `MaxGen`,
  `MaxPush`
- Variables: `head`, `nxt`, `filled`, `released`, `gen`, `pushes`,
  `bad_release`
- Actions: `Free(n)`, `Revive(n)`, `SweepRelink(p)`, `SelfResetNext(c)`,
  `HeadAdvance`, `Push(n)`, `Release(n)`
- Operators: `Nodes`, `ChainIn(n)`, `StructRefs(n)`, `TypeOK`, `Init`, `Next`,
  `Spec`, `Fairness`, `SpecLive`, `Inv_NoBadRelease`,
  `Inv_LiveNeverReleased`, `Inv_NoDanglingNext`, `Inv_HeadAlive`,
  `Inv_ReleasedNoIncoming`, `Hops(n, i)`, `Inv_Acyclic`, `Liveness`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases KAME's pinned
[atomic-shared-pointer orphan-chain model](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/OrphanChain_atomicshared.tla),
[TLA+ suite README](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/README.md),
and [orphan-chain design note](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/design/ORPHAN_CHAIN_INTEGRATION.md).
