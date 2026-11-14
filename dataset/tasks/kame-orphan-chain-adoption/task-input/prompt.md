# Natural-language formalization task

## Model

Model the three-step adoption and synchronous disposal protocol of a
three-node intrusive orphan chain. Chain links, an adopter's temporary hold,
a scrubber's temporary pin, and optionally an owner-held self reference
contribute to lifetime. Each transition is one atomic operation.

## State

The distinct nodes are `N1`, `N2`, and `N3`, with `NIL` outside that set.
`O9` is the set of the three nodes. `GateOnOwned` controls whether
smart-pointer disposal refuses to reclaim an owned node; `OwnerRef` controls
whether ownership contributes a reference; and natural number `MaxGen` bounds
adoptions. `V5` is the chain head, a node or `NIL`. `V6` maps each node to
its successor, a node or `NIL`. `V3` maps each node to 0 (empty) or 1
(nonempty). `V7` maps each node to its ownership flag, and `V9` maps each node
to its reclamation flag. `V8` is the adopter's temporary hold, and `V10` is
the scrubber's temporary pin. Each of them is a node or `NIL`, and `NIL`
means that no such reference exists. `V4` counts adoptions, and `V2` and `V1`
are sticky error flags.

Initially `V5` is N1, N1's successor is N2, N2's successor is N3, and N3's
successor is `NIL`. N2 is empty, and N1 and N3 are nonempty. No node is owned
or reclaimed. `V8` and `V10` are `NIL`, `V4` is 0, and both error flags are
false.

## Shared-memory interaction

`O1(n)` counts the nodes whose successor is `n`, plus one when the head is
`n`. `O10(n, ownd)` is 1 when `OwnerRef` is enabled and the ownership map
`ownd` marks `n` owned; otherwise it is 0. `O11(n)` adds to `O1(n)` one for
an adopter hold on `n`, one for a scrubber pin on `n`, and `O10(n, V7)`.
`O12(n, h, nx, pr, sp, ownd)` computes the same count for head `h`,
successor map `nx`, hold `pr`, pin `sp`, and ownership map `ownd`.
`O12` does not count a successor link from `n` to itself.

Dropping a smart-pointer reference synchronously reclaims an unreferenced
node when the ownership condition permits it. Each disposal uses `O12` on the
post-state of the transition. A gated disposal reclaims the node when that
count is 0 and, if `GateOnOwned` is enabled, the node is unowned. A gated
disposal sets `V2` when it reclaims a node that is nonempty or owned.
Reclamation marks the node reclaimed and sets its successor to `NIL`, except
for the direct owner reclamation in `A7`. Adoption is deliberately split into
pop, ownership claim, and temporary-reference drop.

## Transitions

`A5(n)` is enabled when `n` is nonempty and not reclaimed. It makes `n`
empty. `A4(n)` is enabled when `n` is owned, empty, and not reclaimed. It
makes `n` nonempty.

`A9(n)` is enabled when no scrubber pin exists, `n` is not reclaimed, and
`O1(n)` is positive. It pins `n`. `A11` is enabled when a scrubber pin
exists. It clears the pin and applies gated disposal to the pinned node.

`A10(p)` is enabled when the successor `c` of `p` is a node, `c` is empty and
unowned, and neither `p` nor `c` is reclaimed. `A10` does not require `p` to
be on the chain. It sets the successor of `p` to the successor of `c`. When
the post-state count of `c` is 0, it also reclaims `c`. `A10` does not change
`V2`.

`A6` is enabled when the head is a node that is empty, unowned, and not
reclaimed. It moves the head to the successor of the old head. When the
post-state count of the old head is 0, it also reclaims the old head.
Otherwise the old head keeps its successor link. `A6` does not change `V2`.

`A3(n)` is enabled when `V4` is less than `MaxGen`, the head is `n`, `n` is
a node that is neither reclaimed nor owned, and no adopter hold exists. It
sets the head to the successor of `n`, sets the successor of `n` to `NIL`,
sets `V8` to `n`, and increments `V4`. `A1(n)` is enabled when `V8` is `n`
and `n` is neither owned nor reclaimed. It marks `n` owned. `A2(n)` is
enabled only when `V8` is `n` and `n` is owned, so it follows the claim by
`A1(n)`. It sets `V8` to `NIL` and applies gated disposal to `n`.

`A7(n)` is enabled when `n` is owned, empty, and not reclaimed, and `V8` does
not refer to `n`. It clears the ownership of `n` and does not change `V2`.
When `OwnerRef` is enabled, `A7` reclaims `n` only if the post-state count of
`n` is 0, and it leaves `V1` unchanged. When `OwnerRef` is disabled, `A7`
always marks `n` reclaimed and keeps the successor of `n`. In that case it
sets `V1` when `O11(n)` is positive in the pre-state.

`A8(n)` is enabled when `n` is owned, nonempty, and not reclaimed, `V8` does
not refer to `n`, and `O1(n)` is 0. It clears the ownership of `n`, sets the
successor of `n` to the old head, and makes `n` the head. `Next` chooses any
enabled transition, and `Spec` permits stuttering.

## Faults

There are no crashes, weak-memory effects, allocation failures, or explicit
thread failures. Disabling `GateOnOwned` intentionally permits smart-pointer
disposal of owned nodes. Disabling `OwnerRef` models direct owner reclamation,
which can race with residual smart-pointer references.

## Fairness

No fairness or liveness assumption is imposed.

## Properties

`O13` checks the state domains above, with `V4` in `0..MaxGen`. `O5` states
that `V2` is false, and `O4` states that `V1` is false. `O7` states that
every owned node `n` has `O1(n)` equal to 0. `O6` states that the successor of
every unreclaimed node is `NIL` or an unreclaimed node. `O8` states that
every reclaimed node `n` has `O11(n)` equal to 0. `O2(n, i)` returns `n` when
`i` is 0 or `n` is `NIL`; otherwise it returns `O2` of the successor of `n`
and `i - 1`. `O3` states that `O2(n, 3)` is `NIL` for every node `n`.

## Observable Interface

Expose exactly:

- Constants: `N1`, `N2`, `N3`, `NIL`, `GateOnOwned`, `OwnerRef`, `MaxGen`
- Variables: `V5`, `V6`, `V3`, `V7`, `V9`, `V8`,
  `V10`, `V4`, `V2`, `V1`
- Actions: `A5(n)`, `A4(n)`, `A9(n)`, `A11`,
  `A10(p)`, `A6`, `A3(n)`, `A1(n)`,
  `A2(n)`, `A7(n)`, `A8(n)`
- Operators: `O9`, `O10(n, ownd)`, `O1(n)`, `O11(n)`,
  `O12(n, h, nx, pr, sp, ownd)`, `O13`, `Init`, `Next`, `Spec`,
  `O5`, `O4`, `O7`,
  `O6`, `O8`, `O2(n, i)`, `O3`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
