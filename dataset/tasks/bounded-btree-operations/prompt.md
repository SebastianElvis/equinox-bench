# Natural-language formalization task

## Model

Model a bounded B-tree supporting get, insert, and update; deletion is outside
scope. Keys are consecutive integers through `MaxKey`, node ids are consecutive
integers through `MaxNode`, values come from `Vals`, and each node holds at most
`MaxOccupancy` keys. The named state constants are distinct control states.
`NIL` and `MISSING` are absent sentinels.

## State

`root` names the root. `isLeaf` classifies nodes. `keysOf` gives each node's
key set; an empty leaf is a free node. `childOf` maps an inner-node separator
key to its left child, `lastOf` gives its rightmost child, and `valOf` stores
leaf values. `focus` is the leaf being changed, `toSplit` is the ordered
bottom-up split worklist, and `op`, `args`, `ret`, and `state` describe the
single outstanding request.

Initially all nodes are empty leaves, one free node is chosen as root, all
links and values are absent, no operation is active, and state is `READY`.

## Shared-memory interaction

There is one operation at a time. Requests and internal tree steps are
separate atomic transitions. An inner node routes a key using the child under
the least separator strictly greater than it, or the rightmost child when no
such separator exists.

## Transitions

- `GetReq(key)` records a get and enters `GET_VALUE`. `GetValue` searches to a
  leaf and returns its value or `MISSING`.
- `UpdateReq(key, val)` records an update and its target leaf.
  `UpdateLeaf` changes an existing value and returns `"ok"`, or changes
  nothing and returns `"error"`.
- `InsertReq(key, val)` begins insertion. `FindLeafToAdd` finds the target; an
  underfull leaf proceeds to `ADD_TO_LEAF`, while a full leaf starts a split
  worklist.
- `WhichToSplit` walks from the full leaf toward the root while parents are
  full, then selects leaf, inner, root-leaf, or root-inner splitting.
- `SplitRootLeaf` makes a new inner root and two leaves. Leaf keys at or above
  the lower-biased median pivot move right.
- `SplitRootInner` makes a new root, promotes the pivot, and divides inner
  keys strictly below and above it while preserving their children.
- `SplitLeaf` creates a right sibling, adds the pivot separator to the parent,
  redistributes values, updates a rightmost-parent link when necessary, and
  redirects `focus` according to the inserted key.
- `AddToLeaf` inserts only if absent and returns `"ok"`; duplicates return
  `"error"` without changing the tree.

The pinned artifact declares the `SPLIT_INNER` control state but intentionally
contains no `SplitInner` transition. Preserve that boundary; do not invent an
ordinary-inner-node split action.

## Faults

There are no crashes, allocation failures, concurrent operations, or deletes.
The finite node pool must retain at least one free node.

## Fairness

Require weak fairness of the operation variable for the existentially
quantified get-request action, matching the upstream behavior.

## Properties

`TypeOk` checks domains. `Refinement` projects leaf contents to the abstract
key-value-store behavior. Inner nodes have a rightmost child, leaves do not,
child key ordering is preserved, leaf keys are unique across nodes, and some
free node remains.

## Observable Interface

Expose exactly:

- Constants: `Vals`, `MaxKey`, `MaxNode`, `MaxOccupancy`, `READY`,
  `GET_VALUE`, `FIND_LEAF_TO_ADD`, `WHICH_TO_SPLIT`, `ADD_TO_LEAF`,
  `SPLIT_LEAF`, `SPLIT_INNER`, `SPLIT_ROOT_LEAF`, `SPLIT_ROOT_INNER`,
  `UPDATE_LEAF`
- Variables: `root`, `isLeaf`, `keysOf`, `childOf`, `lastOf`, `valOf`,
  `focus`, `toSplit`, `op`, `args`, `ret`, `state`
- Actions: `GetReq(key)`, `GetValue`, `InsertReq(key, val)`,
  `UpdateReq(key, val)`, `UpdateLeaf`, `FindLeafToAdd`, `WhichToSplit`,
  `AddToLeaf`, `SplitLeaf`, `SplitRootLeaf`, `SplitRootInner`
- Operators: `Keys`, `Nodes`, `NIL`, `MISSING`, `Init`, `Next`, `Spec`,
  `TypeOk`, `Refinement`, `InnersMustHaveLast`, `KeyOrderPreserved`,
  `LeavesCantHaveLast`, `KeysInLeavesAreUnique`, `FreeNodesRemain`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[B-tree model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/btree/btree.tla)
and [B-tree documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/btree/README.md).
