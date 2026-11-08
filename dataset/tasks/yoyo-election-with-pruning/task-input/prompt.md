# Natural-language formalization task

## Model

Model a connected loop-free undirected graph. `O10` is `1..5`. `O1` is
`{{1,2}, {1,5}, {3,4}, {3,5}, {4,5}}`. Initially orient every edge from
smaller to larger identity. Nodes may become inactive through pruning. An
isolated active node is a leader.

## State

Per node, `V1` is the active flag, `V5` is the phase, `V2` is the
incoming-neighbor set, `V4` is the outgoing-neighbor set, and `V3` is the
mailbox set. `O8(n)` is the fixed neighbor set. `O14(n)` classifies a node as
leader, source, sink, or internal.

## Communication

`O13(s, v)` constructs a down record with sender and value. `O15(s, r, p)`
constructs an up record with sender, yes/no reply, and prune flag. Every
message in `V3` is a record. A down record has the fields `"phase"`, `"sndr"`,
and `"val"`: `"phase"` is `"down"`, `"sndr"` is the sending node, and `"val"`
is the candidate identity. An up record has the fields `"phase"`, `"sndr"`,
`"reply"`, and `"prune"`: `"phase"` is `"up"`, `"sndr"` is the sending node,
`"reply"` is `"yes"` or `"no"`, and `"prune"` is a boolean. `V5` gives each
node the phase `"down"` or `"up"`, and every node starts at `"down"`. `O4` is the
union of both record sets. At most one phase message per neighbor is pending.
Down evidence is retained until up processing.

## Transitions

Down propagation forwards minimum candidate identities. During up processing,
choose one incoming sender to keep for each distinct value and prune duplicate
paths. A one-input sink prunes itself inactive. Negative replies reverse
unpruned edges. Sources incorporate replies and start the next round. The
minimum identity eventually remains as isolated leader. `O5(S)` chooses a
least member of `S`. `A3`, `A2`, and `A1` are the source, nonsource, and
combined down actions. `A6`, `A5`, and `A4` are the source, nonsource, and
combined up actions.

## Faults

No faults.

## Fairness

Weak fairness applies to `Next`.

## Properties

`O12` checks the state domains, graph neighbors, and mailbox consistency.
`O7` permits an orientation mismatch only while a negative reply reverses an
edge or a prune reply removes it. `O11` requires the minimum node to be the
leader, all other nodes to be inactive, and all mailboxes to be empty. `O3`
requires eventual `O11`. `O2` says that `Next` is disabled exactly in `O11`.
Diagnostic `O6` says that two distinct sources exist. Diagnostic `O9` says
that a step cannot create a new source.

## Observable Interface

Expose exactly:

- Constants: none
- Variables: `V1`, `V5`, `V2`, `V4`, `V3`
- Actions: `A3(n)`, `A2(n)`, `A1(n)`, `A6(n)`,
  `A5(n)`, `A4(n)`
- Message and classification helpers: `O8(n)`, `O5(S)`, `O14(n)`,
  `O4`, `O13(s, v)`, `O15(s, r, p)`
- Other operators: `O10`, `O1`, `O12`, `Init`, `Next`, `Spec`, `O6`,
  `O7`, `O9`, `O11`, `O3`,
  `O2`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
