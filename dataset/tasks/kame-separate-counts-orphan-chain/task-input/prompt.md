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
and insertion. `V4` and `V5` encode the chain; `V2` maps each node to
zero or one; `V6` records an owner reference; `V8` records
reclamation; `V3` and `V7` count adoption and insertion; and
`V1` is a sticky indication that a nonempty node was reclaimed.

Initially the chain is empty, all nodes are owned, N1 and N2 are nonempty,
N3 is empty, no node is released, and the counters and sticky flag are reset.

## Shared-memory interaction

`O1(n)` counts incoming successor links plus the head link.
`O12(n)` is that count plus one when the node is owned. Allocation and
freeing change only occupancy. Owner exit either drops an empty node's owner
reference or atomically transfers a nonempty node from ownership to a new
head link. The normal sweep rule removes only empty nodes while preserving
their successor. Adoption atomically exchanges the head link for an owner
reference.

## Transitions

`A2(n)` fills an empty owned node. `A3(n)` empties a live node.
`A5(n)` drops ownership of an empty node.
`A6(n)` transfers a nonempty owned node to the chain head and
increments `V7`. `A8(p)` bypasses an eligible successor.
`A4` removes an eligible head. `A1(n)` pops the named head into
ownership and increments `V3`. `A7(n)` reclaims a zero-reference node,
clears its successor, and records reclamation while nonempty. `Next` chooses
any enabled operation, and `Spec` permits stuttering.

## Faults

There are no crashes, weak-memory effects, explicit thread failures, or
allocation failures. `AllowLiveRemoval` false is the intended dead-only
sweeping design; true deliberately admits removal of nonempty nodes to expose
the lifetime rule.

## Fairness

`O2` applies weak fairness to `A4` and, for every node, to
`A8(n)`, `A7(n)`, `A5(n)`, and
`A6(n)`. `O13` adds these assumptions to the behavior.

## Properties

`O14` checks state domains. `O6` and
`O8` require every unreleased nonempty node to retain a
reference. `O7`, `O5`, and `O9`
protect link lifetime. `O3(n, i)` follows a bounded chain traversal and
`O4` requires it to reach `NIL`. `O10` requires a node that
eventually remains both empty and unreferenced to eventually be released.

## Observable Interface

Expose exactly:

- Constants: `N1`, `N2`, `N3`, `NIL`, `AllowReown`, `AllowLiveRemoval`,
  `MaxGen`, `MaxPush`
- Variables: `V4`, `V5`, `V2`, `V6`, `V8`, `V3`, `V7`,
  `V1`
- Actions: `A2(n)`, `A3(n)`, `A5(n)`,
  `A6(n)`, `A8(p)`, `A4`, `A1(n)`,
  `A7(n)`
- Operators: `O11`, `O1(n)`, `O12(n)`, `O14`, `Init`, `Next`,
  `Spec`, `O2`, `O13`, `O6`,
  `O8`, `O7`, `O5`,
  `O9`, `O3(n, i)`, `O4`, `O10`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
