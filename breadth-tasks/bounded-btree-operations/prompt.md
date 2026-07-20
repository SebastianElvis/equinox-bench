# Natural-language formalization task

## Protocol

Specify the B-tree data structure from Lorin Hochstein's upstream artifact and linked modeling writeup.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `Vals, MaxKey, MaxNode, MaxOccupancy, READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT, ADD_TO_LEAF, SPLIT_LEAF, SPLIT_INNER, SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF, Keys, MISSING, NIL`
- Variables: `root, isLeaf, keysOf, childOf, lastOf, valOf, focus, toSplit, op, args, ret, state, dict`
- Initialization/transition/specification operators present upstream:
  `Init, Next, Spec`
- Upstream checker entry points: `SPECIFICATION Spec`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
