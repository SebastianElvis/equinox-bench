# Natural-language formalization task

## Model

Model a bounded B-tree supporting get, insert, and update; deletion is outside
scope. Keys are consecutive integers through `MaxKey`, node ids are consecutive
integers through `MaxNode`, values come from `Vals`, and each node holds at most
`MaxOccupancy` keys. The named state constants are distinct control states.
`O17` and `O15` are absent sentinels.

## State

`V9` names the root. `V4` classifies nodes. `V5` gives each node's
key set; an empty leaf is a free node. `V2` maps an inner-node separator
key to its left child, `V6` gives its rightmost child, and `V12` stores
leaf values. `V3` is the leaf being changed, `V11` is the ordered
bottom-up split worklist, and `V7`, `V1`, `V8`, and `V10` describe the
single outstanding request.

Initially all nodes are empty leaves, one free node is chosen as root, all
links and values are absent, no operation is active, and state is `READY`.

## Shared-memory interaction

There is one operation at a time. Requests and internal tree steps are
separate atomic transitions. An inner node routes a key using the child under
the least separator strictly greater than it, or the rightmost child when no
such separator exists.

## Transitions

- `A3(key)` records a get and enters `GET_VALUE`. `A4` searches to a
  leaf and returns its value or `O15`.
- `A10(key, val)` records an update and its target leaf.
  `A9` changes an existing value and returns `"ok"`, or changes
  nothing and returns `"error"`.
- `A5(key, val)` begins insertion. `A2` finds the target; an
  underfull leaf proceeds to `ADD_TO_LEAF`, while a full leaf starts a split
  worklist.
- `A11` walks from the full leaf toward the root while parents are
  full, then selects leaf, inner, root-leaf, or root-inner splitting.
- `A8` makes a new inner root and two leaves. Leaf keys at or above
  the lower-biased median pivot move right.
- `A7` makes a new root, promotes the pivot, and divides inner
  keys strictly below and above it while preserving their children.
- `A6` creates a right sibling, adds the pivot separator to the parent,
  redistributes values, updates a rightmost-parent link when necessary, and
  redirects `V3` according to the inserted key.
- `A1` inserts only if absent and returns `"ok"`; duplicates return
  `"error"` without changing the tree.

The pinned module declares the `SPLIT_INNER` control state but intentionally
contains no `SplitInner` transition. Preserve that boundary; do not invent an
ordinary-inner-node split action.

## Faults

There are no crashes, allocation failures, concurrent operations, or deletes.
The finite node pool must retain at least one free node.

## Fairness

Require weak fairness of the operation variable for the existentially
quantified get-request action, as described above.

## Properties

`O23` checks domains. `O22` projects leaf contents to the abstract
key-value-store behavior. Inner nodes have a rightmost child, leaves do not,
child key ordering is preserved, leaf keys are unique across nodes, and some
free node remains.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `ADD_TO_LEAF`, `FIND_LEAF_TO_ADD`, `GET_VALUE`, `MaxKey`, `MaxNode`, `MaxOccupancy`, `READY`, `SPLIT_INNER`, `SPLIT_LEAF`, `SPLIT_ROOT_INNER`, `SPLIT_ROOT_LEAF`, `UPDATE_LEAF`, `Vals`, `WHICH_TO_SPLIT`
- Variables: `V1`, `V10`, `V11`, `V12`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1`, `A10(key, val)`, `A11`, `A2`, `A3(key)`, `A4`, `A5(key, val)`, `A6`, `A7`, `A8`, `A9`
- Operators: `Init`, `Next`, `O1(node)`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O16(xs)`, `O17`, `O18`, `O19(node)`, `O2(node, key)`, `O20(n)`, `O21(keys)`, `O22`, `O23`, `O3`, `O4(node, key)`, `O5`, `O6`, `O7`, `O8(node)`, `O9(node)`, `Spec`, `missing`, `nil`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
