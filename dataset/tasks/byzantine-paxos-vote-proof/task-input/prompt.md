# Natural-language formalization task

## Model

Model a ballot-based consensus voting layer. Three acceptors may vote for one
of two values in ballots numbered 0, 1, and 2. A quorum is any pair of
acceptors or the set of all three acceptors. Every two quorums therefore
intersect.

An acceptor can raise its highest ballot or cast a vote. Ballots do not run in
a fixed order, and different acceptors may act in different ballots at the
same time.

## State

`V2` maps each acceptor to the set of ballot-and-value pairs for which it
has voted. It is initially empty for every acceptor.

`V1` maps each acceptor to its highest ballot. Its initial value is -1 for
every acceptor.

## Communication

This abstraction has no messages or channels. The shared vote sets represent
the information needed to decide whether a later vote is safe.

A value is chosen in a ballot when every member of some quorum voted for that
value in that ballot. A value is safe at a ballot when earlier ballots and
the current highest-ballot values prevent a conflicting value from becoming
chosen.

## Transitions

`A5(self)` chooses one acceptor and one bounded ballot. It performs one
of these atomic changes:

- Raise that acceptor's highest ballot when the chosen ballot is higher. Do
  not change its votes.
- Vote for a chosen value when the ballot is not below the acceptor's current
  highest ballot, the acceptor has not voted in that ballot, all existing
  votes by other acceptors in that ballot use the same value, and the value
  is safe at that ballot. Add the vote and set the highest ballot to that
  ballot.

`Next` chooses any enabled `A5(self)` action.

## Faults

The model does not contain messages, crashes, recovery, authentication, or an
explicit Byzantine process. It models the constrained vote layer used by the
source Byzantine Paxos proof. Do not add other behavior.

## Fairness

`Spec` has no fairness condition. It allows stuttering.

## Properties

`O8` checks the domains of both state variables. `O10` says one
acceptor cannot vote for two values in one ballot. `O11` says every vote is
safe at its ballot. `O12` says two acceptors cannot vote for different
values in one ballot. `O13` connects an acceptor's highest ballot to the
absence of votes in higher ballots. `O6` checks refinement to the
source abstract consensus specification.

## Observable Interface

Expose exactly:

- Constants: `Value`, `Acceptor`, `Quorum`
- Variables: `V2`, `V1`
- Action: `A5(self)`
- Operators: `O1`, `O14(a, b, v)`, `O3(a, b)`,
  `O7(b, v)`, `vars`, `Init`, `Next`, `Spec`, `O8`, `O10`,
  `O11`, `O12`, `O13`, `O6`

Names and parameter lists are exact. The finite evaluator assigns two values,
three acceptors, the four intersecting quorums listed above, and the three
ballots listed above.

## Deliverables

Write an executable module named `Solution` in direct TLA+.
Preserve the exact observable names and parameters. Auxiliary state and helper
operators are allowed.
