# Natural-language formalization task

## Model

Model the three-step adoption and synchronous disposal protocol of a
three-node intrusive orphan chain. Chain links, an adopter's temporary hold,
a scrubber's temporary pin, and optionally an owner-held self reference
contribute to lifetime. Nodes owned by a thread are off the shared chain.
Each transition is one atomic operation.

## State

The distinct nodes are `N1`, `N2`, and `N3`, with `NIL` outside that set.
`GateOnOwned` controls whether smart-pointer disposal refuses to reclaim an
owned node; `OwnerRef` controls whether ownership contributes a reference;
and natural number `MaxGen` bounds adoptions. `head` and `nxt` encode the
chain, `filled` records zero or one live-slot indication, `owned` records
ownership, and `released` records reclamation. `pop_ref` is the adopter's
temporary hold, `scrub_pin` is the scrubber's temporary reference, `gen`
counts adoptions, and `bad_release` and `bad_ownerfree` are sticky error
flags.

Initially the chain is N1 followed by empty N2 followed by N3. No node is
owned or released, no temporary reference exists, and all counters and error
flags are reset.

## Shared-memory interaction

`ChainIn(n)` counts incoming chain links. `OwnerRefTerm(n, ownd)` contributes
an owner reference only when `OwnerRef` is enabled. `Refcnt(n)` combines
chain, adoption-hold, scrub-pin, and optional owner references.
`RefcntAt(n, h, nx, pr, sp, ownd)` computes the corresponding count for a
hypothetical post-state and excludes a node's own outgoing link.

Dropping a smart-pointer reference synchronously reclaims an unreferenced
node when the ownership condition permits it. Reclamation clears the node's
successor. Adoption is deliberately split into pop, ownership claim, and
temporary-reference drop. Empty-owner exit either drops the owner reference
and follows normal disposal, or, when `OwnerRef` is disabled, directly
reclaims without consulting residual references.

## Transitions

`Free(n)` empties a node and `Alloc(n)` fills an empty owned node.
`ScrubPin(n)` acquires the one scrubber pin; `ScrubUnpin` drops it and performs
any synchronous disposal. `ScrubUnlink(p)` bypasses a dead, unowned successor
and disposes it if the last reference vanished. `HeadAdvance` similarly
bypasses a dead, unowned head.

`AdoptPop(n)` exchanges the head reference for `pop_ref`, clears the popped
node's successor, and increments `gen`. `AdoptClaim(n)` marks that held node
owned. `AdoptDropRef(n)` drops the temporary hold and applies gated
synchronous disposal. `OwnerExitEmpty(n)` releases an empty owned node using
the selected owner-reference design. `OwnerExitNonEmpty(n)` transfers a
nonempty owned node to the chain head. `Next` chooses any enabled transition,
and `Spec` permits stuttering.

## Faults

There are no crashes, weak-memory effects, allocation failures, or explicit
thread failures. Disabling `GateOnOwned` intentionally permits smart-pointer
disposal of owned nodes. Disabling `OwnerRef` models direct owner reclamation,
which can race with residual smart-pointer references.

## Fairness

No fairness or liveness assumption is imposed.

## Properties

`TypeOK` checks state domains. `Inv_NoBadRelease` prevents gated disposal of
nonempty or owned nodes, while `Inv_NoBadOwnerFree` prevents direct owner
reclamation with remaining references. `Inv_OwnedNotChained` states the
strong ownership-separation condition. `Inv_NoDanglingNext` and
`Inv_ReleasedNoRefs` express reference safety. `Hops(n, i)` follows a bounded
chain traversal and `Inv_Acyclic` requires it to terminate at `NIL`.

## Observable Interface

Expose exactly:

- Constants: `N1`, `N2`, `N3`, `NIL`, `GateOnOwned`, `OwnerRef`, `MaxGen`
- Variables: `head`, `nxt`, `filled`, `owned`, `released`, `pop_ref`,
  `scrub_pin`, `gen`, `bad_release`, `bad_ownerfree`
- Actions: `Free(n)`, `Alloc(n)`, `ScrubPin(n)`, `ScrubUnpin`,
  `ScrubUnlink(p)`, `HeadAdvance`, `AdoptPop(n)`, `AdoptClaim(n)`,
  `AdoptDropRef(n)`, `OwnerExitEmpty(n)`, `OwnerExitNonEmpty(n)`
- Operators: `Nodes`, `OwnerRefTerm(n, ownd)`, `ChainIn(n)`, `Refcnt(n)`,
  `RefcntAt(n, h, nx, pr, sp, ownd)`, `TypeOK`, `Init`, `Next`, `Spec`,
  `Inv_NoBadRelease`, `Inv_NoBadOwnerFree`, `Inv_OwnedNotChained`,
  `Inv_NoDanglingNext`, `Inv_ReleasedNoRefs`, `Hops(n, i)`, `Inv_Acyclic`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases KAME's pinned
[orphan-chain adoption model](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/OrphanChain_adopt.tla),
[TLA+ suite README](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/README.md),
and [orphan-chain design note](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/design/ORPHAN_CHAIN_INTEGRATION.md).
