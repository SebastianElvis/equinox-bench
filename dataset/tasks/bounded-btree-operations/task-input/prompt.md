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
leaf values. `V3` is the leaf being changed, and `V11` is the ordered
bottom-up split worklist. `V7` is the operation name, `V1` is its argument
sequence, `V8` is its return value, and `V10` is its control state.
The operation name is the string `"get"` (a get request), `"insert"` (an
insert request), or `"update"` (an update request). Before the first request,
`V7` is `O17`. A request sets `V7`, and `V7` keeps the last operation name
after the operation completes.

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
quantified get-request action, matching the source behavior.

## Properties

`O11` and `O18` are the key and node ranges. `O16(xs)` chooses the maximum
member, and `O21(keys)` chooses the lower-biased median. `O1(node)` tests full
occupancy. `O8(node)` tests a free node, and `O3` chooses one. `O2(node, key)`
routes through an inner node, and `O4(node, key)` recursively finds its leaf.
`O20(n)` chooses a parent. `O19(node)` chooses the parent's separator for a
non-rightmost child, and `O9(node)` tests whether it is the rightmost child.
`O6` and `O13` are the inner-node and leaf-node sets. `O23` checks domains.
`O22` projects leaf contents to the abstract key-value-store behavior. `O7`
requires inner nodes to have a rightmost child. `O14` forbids one for leaves.
`O10` preserves child key order. `O12` makes leaf keys unique. `O5` requires a
free node.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `ADD_TO_LEAF`, `FIND_LEAF_TO_ADD`, `GET_VALUE`, `MaxKey`, `MaxNode`, `MaxOccupancy`, `READY`, `SPLIT_INNER`, `SPLIT_LEAF`, `SPLIT_ROOT_INNER`, `SPLIT_ROOT_LEAF`, `UPDATE_LEAF`, `Vals`, `WHICH_TO_SPLIT`
- Variables: `V1`, `V10`, `V11`, `V12`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1`, `A10(key, val)`, `A11`, `A2`, `A3(key)`, `A4`, `A5(key, val)`, `A6`, `A7`, `A8`, `A9`
- Operators: `Init`, `Next`, `O1(node)`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O16(xs)`, `O17`, `O18`, `O19(node)`, `O2(node, key)`, `O20(n)`, `O21(keys)`, `O22`, `O23`, `O3`, `O4(node, key)`, `O5`, `O6`, `O7`, `O8(node)`, `O9(node)`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
