# Natural-language formalization task

## Model

Model a bounded B-tree supporting get, insert, and update; deletion is outside
scope. Keys are consecutive integers through `MaxKey`, node ids are consecutive
integers through `MaxNode`, values come from `Vals`, and a node is full when
it holds `MaxOccupancy` keys. The named state constants are distinct control
states.

`O17` is the absent marker for links, values, the focus, and the operation
fields. `O15` is the marker that a get returns for an absent key. The supplied
configuration assigns the model value `nil` to one name and the model value
`missing` to another name. Define each of these two names as one nullary
operator. Define `O17` as the name that receives `nil`, and define `O15` as
the name that receives `missing`.

## State

`V9` is the root node id. `V4` maps each node id to `TRUE` for a leaf and
to `FALSE` for an inner node. `V5` maps each node id to its key set. An empty
leaf is a free node.

`V2` and `V12` are total functions on pairs `<<n, k>>` of a node id and a key.
`V2[n, k]` is the child of inner node `n` that holds the keys below the
separator `k`. `V6` maps each node id to its rightmost child. `V12[n, k]` is
the value of key `k` in leaf `n`. Every absent entry of `V2`, `V6`, and `V12`
is `O17`.

`V3` is the focus node id or `O17`. `V11` is the sequence of node ids to
split. `V7` is the operation name, `V1` is its argument sequence, `V8` is its
return value, and `V10` is its control state. The operation name is the string
`"get"` (a get request), `"insert"` (an insert request), or `"update"` (an
update request). Before the first request, `V7` is `O17`. A request sets `V7`,
and `V7` keeps the last operation name after the operation completes. A get
request sets `V1` to `<<key>>`. An insert or update request sets `V1` to
`<<key, val>>`. `V8` is a value of `Vals`, `"ok"`, `"error"`, `O15`, or
`O17`.

Initially every node is an empty leaf. `V9` is node 1, the smallest free node.
Every entry of `V2`, `V6`, and `V12` is `O17`. `V3`, `V7`, `V1`, and `V8` are
`O17`. `V11` is the empty sequence. `V10` is `READY`.

## Shared-memory interaction

There is one operation at a time. Requests and internal tree steps are
separate atomic transitions. An inner node routes a key using the child under
the least separator strictly greater than it, or the rightmost child when no
such separator exists. Every free-node choice takes the smallest free node id.
The pivot of a key set is the key with as many keys below it as above it, or
with one more key below it than above it. Thus the pivot of two keys is the
larger key. The parent of node `n` is the smallest node id whose `V2` entry
for some key or whose `V6` entry equals `n`.

## Transitions

- `A3(key)` is enabled at `READY`. It sets `V7` to `"get"`, sets `V1` to
  `<<key>>`, sets `V8` to `O17`, and enters `GET_VALUE`. It keeps `V3`.
- `A4` is enabled at `GET_VALUE`. It searches from the root to the leaf for
  the key in `V1`. It sets `V8` to the value of the key in that leaf, or to
  `O15` when the leaf does not hold the key. It enters `READY`.
- `A10(key, val)` is enabled at `READY`. It sets `V7` to `"update"`, sets
  `V1` to `<<key, val>>`, sets `V8` to `O17`, sets `V3` to the leaf for the
  key, and enters `UPDATE_LEAF`.
- `A9` is enabled at `UPDATE_LEAF`. When the `V3` leaf holds the key, it
  sets the key's `V12` entry to the value in `V1` and sets `V8` to `"ok"`. Otherwise it changes no value and
  sets `V8` to `"error"`. In both cases it sets `V3` to `O17` and enters
  `READY`.
- `A5(key, val)` is enabled at `READY`. It sets `V7` to `"insert"`, sets `V1`
  to `<<key, val>>`, sets `V8` to `O17`, and enters `FIND_LEAF_TO_ADD`. It
  keeps `V3`.
- `A2` is enabled at `FIND_LEAF_TO_ADD`. It sets `V3` to the leaf for the key.
  When that leaf is full, it sets `V11` to the one-element sequence of that
  leaf and enters `WHICH_TO_SPLIT`. Otherwise it sets `V11` to the empty
  sequence and enters `ADD_TO_LEAF`.
- `A11` is enabled at `WHICH_TO_SPLIT`. Each `A11` step examines only the
  head of `V11`. When the head is not the root and its parent is full, the
  step prepends the parent to `V11` and stays at `WHICH_TO_SPLIT`. Otherwise
  the step keeps `V11` and selects the next state. A root leaf selects
  `SPLIT_ROOT_LEAF`. A root inner node selects `SPLIT_ROOT_INNER`. A non-root
  leaf selects `SPLIT_LEAF`. A non-root inner node selects `SPLIT_INNER`.
- `A8` is enabled at `SPLIT_ROOT_LEAF`. The split node is the head of `V11`,
  and it stays the left node. The new right node is the smallest free node.
  The new root is the next smallest free node. The step sets `V9` to the new
  root, marks the new root as inner, and marks the right node as a leaf. The
  new root holds only the pivot. The left node keeps the keys below the pivot.
  The right node takes the keys at or above the pivot and their values. The
  left node's `V12` entries for the moved keys become `O17`. The new root
  maps the pivot to the left node in `V2`, and its `V6` entry is the right
  node. The step sets `V3` to the left node when the key in `V1` is below the
  pivot, and to the right node otherwise. It enters `ADD_TO_LEAF` and keeps
  `V11`.
- `A7` is enabled at `SPLIT_ROOT_INNER`. The split node is the head of `V11`,
  and it stays the left node. The new right node is the smallest free node.
  The new root is the next smallest free node. The step sets `V9` to the new
  root and marks both new nodes as inner. The new root holds only the pivot.
  The left node keeps the keys strictly below the pivot. The right node takes
  the keys strictly above the pivot. For each moved key, the right node takes
  the left node's `V2` entry, and the left node's `V2` entry becomes `O17`.
  The left node keeps its `V2` entry for the pivot. The new root maps the
  pivot to the left node in `V2`, and its `V6` entry is the right node. The
  left node's `V6` entry becomes the child that its pivot entry in `V2`
  mapped to. The right node's `V6` entry becomes the previous `V6` entry of
  the left node. The step sets `V11` to the empty sequence and enters
  `ADD_TO_LEAF`. It does not split the leaf in `V3`, and it keeps `V3` and
  `V12`.
- `A6` is enabled at `SPLIT_LEAF`. The split node is the head of `V11`, and it
  stays the left node. The new right node is the smallest free node, and it
  stays a leaf. The step adds the pivot to the parent's key set. The left node
  keeps the keys below the pivot. The right node takes the keys at or above
  the pivot and their values, and the left node's `V12` entries for the moved
  keys become `O17`. The parent maps the pivot to the left node in `V2`. When
  the left node is the parent's `V6` entry, that `V6` entry becomes the right
  node. Otherwise the parent's separator that mapped to the left node now maps
  to the right node. The step sets `V3` to the left node when the key in `V1`
  is below the pivot, and to the right node otherwise. It enters
  `ADD_TO_LEAF` and keeps `V9` and `V11`.
- `A1` is enabled at `ADD_TO_LEAF`. When the `V3` leaf does not hold the key,
  it adds the key with its value and sets `V8` to `"ok"`. Otherwise it changes
  nothing in the tree and sets `V8` to `"error"`. It enters `READY` and keeps
  `V3` and `V11`.

Every action leaves unchanged each variable that its description does not
change. Only `A2` and `A7` reset `V11`, and only `A11` prepends to it.

The pinned module declares the `SPLIT_INNER` control state but intentionally
contains no transition from it. Preserve that boundary; do not invent an
ordinary-inner-node split action.

## Faults

There are no crashes, allocation failures, concurrent operations, or deletes.
The finite node pool must retain at least one free node.

## Fairness

Require weak fairness of the operation variable for the existentially
quantified get-request action, matching the source behavior.

## Properties

`O11` and `O18` are the key and node ranges. `O16(xs)` chooses the maximum
member, and `O21(keys)` chooses the pivot. `O1(node)` tests full
occupancy. `O8(node)` tests a free node, and `O3` chooses the smallest one. `O2(node, key)`
routes through an inner node, and `O4(node, key)` recursively finds its leaf.
`O20(n)` chooses the parent. `O19(node)` chooses the parent's separator for a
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
