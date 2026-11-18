# Natural-language formalization task

## Model

Model a connected loop-free undirected graph. `O9` is `1..5`. `O1` is
`{{1,2}, {1,5}, {3,4}, {3,5}, {4,5}}`. Initially orient edges from smaller to
larger identity. Sources have no incoming edges. Sinks have no outgoing edges.

## State

Per node, `V4` is the phase, `V1` is the incoming-neighbor set, `V3` is the
outgoing-neighbor set, and `V2` is the mailbox set. `O7(n)` is the set of
neighbors of `n`. `O13(n)` classifies `n` as source, sink, or internal.

## Communication

`O12(s, v)` constructs a down record with sender `s` and value `v`.
`O14(s, r)` constructs an up record with sender `s` and reply `r`.
A down record has fields `"phase"`, `"sndr"`, and `"val"`. Its `"phase"` is
`"down"`, `"sndr"` is the sending node, and `"val"` is the node identity that
it carries. An up record has fields `"phase"`, `"sndr"`, and `"reply"`. Its
`"phase"` is `"up"`, `"sndr"` is the sending node, and `"reply"` is `"yes"`
or `"no"`. Each node phase in `V4` is `"down"` or `"up"`, and every node
starts in `"down"`. `O3` is the union of both record sets. Each phase has at most one pending
message per neighbor. Down messages remain through the corresponding up phase.

## Transitions

Sources send identity down; other nodes wait for every incoming value and
forward the minimum. Sinks start replies. A node sends yes toward neighbors
that supplied the minimum only if all outgoing replies are yes; otherwise it
sends no. Every no reverses its edge. Sources consume all replies and begin
the next round. No edge or node is pruned. `O4(S)` chooses a least member of
`S`. `A3`, `A2`, and `A1` are the source, nonsource, and combined down
actions. `A6`, `A5`, and `A4` are the source, nonsource, and combined up
actions.

## Faults

No faults.

## Fairness

Weak fairness applies to `Next`.

## Properties

`O11` checks the state domains, graph neighbors, and mailbox consistency.
`O6` permits an orientation mismatch only while a negative reply reverses the
edge. `O8` says that a step cannot create a new source. `O10` says that only
the minimum node is a source, all down values equal that node, and all up
replies are yes. `O2` requires eventual permanent `O10`. Diagnostic `O5` says
that two distinct sources exist.

## Observable Interface

Expose exactly:

- Constants: none
- Variables: `V4`, `V1`, `V3`, `V2`
- Actions: `A3(n)`, `A2(n)`, `A1(n)`, `A6(n)`,
  `A5(n)`, `A4(n)`
- Message and classification helpers: `O7(n)`, `O4(S)`, `O13(n)`,
  `O3`, `O12(s, v)`, `O14(s, r)`
- Other operators: `O9`, `O1`, `O11`, `Init`, `Next`, `Spec`, `O5`,
  `O6`, `O8`, `O10`, `O2`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
