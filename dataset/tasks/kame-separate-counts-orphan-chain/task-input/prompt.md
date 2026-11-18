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
`O11` is the set of the three nodes. `AllowReown` enables adoption,
`AllowLiveRemoval` enables an intentionally unsafe sweep rule, and natural
numbers `MaxGen` and `MaxPush` bound adoption and insertion. `V4` is the chain
head, a node or `NIL`. `V5` maps each node to its successor link, a node or
`NIL`. `V2` maps each node to 0 (empty) or 1 (nonempty). `V6` maps each node
to its owner-reference flag, and `V8` maps each node to its reclamation flag.
`V3` and `V7` count adoption and insertion, and `V1` is a sticky indication
that a nonempty node was reclaimed.

Initially `V4` is `NIL` and every successor link is `NIL`. All nodes are
owned, N1 and N2 are nonempty, N3 is empty, and no node is reclaimed. Both
counters are 0, and the sticky flag is false.

## Shared-memory interaction

`O1(n)` counts the nodes whose successor link is `n`, plus one when the head
is `n`. `O1` counts every such link, including a stale link from an
off-chain node and a link from `n` to itself. `O12(n)` is that count plus one
when the node is owned. Allocation and freeing change only occupancy.

A node that leaves the chain by head advance, sweep, or adoption keeps its
own successor link. Only reclamation sets a successor link to `NIL`. So an
off-chain node can keep a stale link to another node.

## Transitions

`A2(n)` is enabled when `n` is owned, empty, and not reclaimed. It makes `n`
nonempty. `A3(n)` is enabled when `n` is nonempty and not reclaimed. It makes
`n` empty.

`A5(n)` is enabled when `n` is owned, empty, and not reclaimed. It clears the
owner reference of `n`. `A6(n)` is enabled when `n` is owned, nonempty, and
not reclaimed, `O1(n)` is 0, and `V7` is less than `MaxPush`. Thus no head
link or successor link, including a stale link, may refer to `n`. `A6` clears
the owner reference of `n`, sets the successor link of `n` to the old head,
makes `n` the head, and increments `V7`.

`A8(p)` is enabled when the successor `c` of `p` is a node, neither `p` nor
`c` is reclaimed, and `c` is empty or `AllowLiveRemoval` is true. `A8` does
not require `p` to be on the chain, and it does not check the ownership of
`c`. It sets the successor link of `p` to the successor link of `c`. `A4` is
enabled when the head is a node that is not reclaimed, and that node is empty
or `AllowLiveRemoval` is true. It sets the head to the successor link of the
old head. It does not check ownership.

`A1(n)` is enabled when `AllowReown` is true, `V3` is less than `MaxGen`, the
head is `n`, `n` is a node, and `n` is neither reclaimed nor owned. It makes
`n` owned, sets the head to the successor link of `n`, and increments `V3`.

`A7(n)` is enabled when `n` is not reclaimed and `O12(n)` is 0. It marks `n`
reclaimed and sets the successor link of `n` to `NIL`. It sets `V1` when `n`
is nonempty and otherwise keeps `V1`. `Next` chooses any enabled operation,
and `Spec` permits stuttering.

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

`O14` checks the state domains above, with `V3` in `0..MaxGen` and `V7` in
`0..MaxPush`. `O6` states that `V1` is false. `O8` requires every
unreclaimed nonempty node `n` to have `O12(n)` of at least 1. `O7` states
that the successor link of every unreclaimed node is `NIL` or an unreclaimed
node. `O5` states that a head node is not reclaimed. `O9` states that every
reclaimed node `n` has `O12(n)` equal to 0. `O3(n, i)` returns `n` when `i`
is 0 or `n` is `NIL`; otherwise it returns `O3` of the successor of `n` and
`i - 1`. `O4` states that `O3(n, 3)` is `NIL` for every node `n`. `O10`
requires a node that eventually remains both empty and with `O12` equal to 0
to eventually be reclaimed.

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
