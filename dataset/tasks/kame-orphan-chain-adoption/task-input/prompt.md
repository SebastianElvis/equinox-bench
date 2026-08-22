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
and natural number `MaxGen` bounds adoptions. `V5` and `V6` encode the
chain, `V3` records zero or one live-slot indication, `V7` records
ownership, and `V9` records reclamation. `V8` is the adopter's
temporary hold, `V10` is the scrubber's temporary reference, `V4`
counts adoptions, and `V2` and `V1` are sticky error
flags.

Initially the chain is N1 followed by empty N2 followed by N3. No node is
owned or released, no temporary reference exists, and all counters and error
flags are reset.

## Shared-memory interaction

`O1(n)` counts incoming chain links. `O10(n, ownd)` contributes
an owner reference only when `OwnerRef` is enabled. `O11(n)` combines
chain, adoption-hold, scrub-pin, and optional owner references.
`O12(n, h, nx, pr, sp, ownd)` computes the corresponding count for a
hypothetical post-state and excludes a node's own outgoing link.

Dropping a smart-pointer reference synchronously reclaims an unreferenced
node when the ownership condition permits it. Reclamation clears the node's
successor. Adoption is deliberately split into pop, ownership claim, and
temporary-reference drop. Empty-owner exit either drops the owner reference
and follows normal disposal, or, when `OwnerRef` is disabled, directly
reclaims without consulting residual references.

## Transitions

`A5(n)` empties a node and `A4(n)` fills an empty owned node.
`A9(n)` acquires the one scrubber pin; `A11` drops it and performs
any synchronous disposal. `A10(p)` bypasses a dead, unowned successor
and disposes it if the last reference vanished. `A6` similarly
bypasses a dead, unowned head.

`A3(n)` exchanges the head reference for `V8`, clears the popped
node's successor, and increments `V4`. `A1(n)` marks that held node
owned. `A2(n)` drops the temporary hold and applies gated
synchronous disposal. `A7(n)` releases an empty owned node using
the selected owner-reference design. `A8(n)` transfers a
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

`O13` checks state domains. `O5` prevents gated disposal of
nonempty or owned nodes, while `O4` prevents direct owner
reclamation with remaining references. `O7` states the
strong ownership-separation condition. `O6` and
`O8` express reference safety. `O2(n, i)` follows a bounded
chain traversal and `O3` requires it to terminate at `NIL`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `GateOnOwned`, `MaxGen`, `N1`, `N2`, `N3`, `NIL`, `OwnerRef`
- Variables: `V1`, `V10`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1(n)`, `A10(p)`, `A11`, `A2(n)`, `A3(n)`, `A4(n)`, `A5(n)`, `A6`, `A7(n)`, `A8(n)`, `A9(n)`
- Operators: `Init`, `Next`, `O1(n)`, `O10(n, ownd)`, `O11(n)`, `O12(n, h, nx, pr, sp, ownd)`, `O13`, `O2(n, i)`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
