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
has voted. A vote for value `v` in ballot `b` is the pair `<<b, v>>`. `V2` is
initially empty for every acceptor.

`V1` maps each acceptor to its highest ballot. Its initial value is -1 for
every acceptor.

## Communication

This abstraction has no messages or channels. The shared vote sets represent
the information needed to decide whether a later vote is safe.

A value is chosen in a ballot when every member of some quorum voted for that
value in that ballot.

The safety test `O7(b, v)` uses this exact definition. Every value is safe
at ballot 0. At a ballot `b` above 0, value `v` is safe when some quorum `Q`
satisfies two conditions. First, every member of `Q` has a highest ballot of
at least `b`. Second, some ballot `c` from -1 through `b - 1` satisfies these
conditions:

- No member of `Q` voted in any ballot strictly between `c` and `b`.
- When `c` is not -1, `v` is safe at ballot `c`.
- When `c` is not -1, every vote by a member of `Q` in ballot `c` is for `v`.

When `c` is -1, only the first condition on `c` applies.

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

The bounded ballots are 0, 1, and 2. `Next` chooses any enabled `A5(self)`
action. `A2(self, b)` is the highest-ballot change. `A4(self, b, v)` is the
vote change. `A1(self, b)` is the disjunction of `A2(self, b)` and a vote
change in ballot `b` for some value. `A3` is the separate liveness assumption
used by `O4`. `A3` states that some quorum `Q` and ballot `b` exist with two
conditions. Every member of `Q` has weak fairness on `A1` for ballot `b`. No
member of `Q` ever takes an `A1` step in a ballot higher than `b`.

## Faults

The model does not contain messages, crashes, recovery, authentication, or an
explicit Byzantine process. It models the constrained vote layer used by the
source Byzantine Paxos proof. Do not add other behavior.

## Fairness

`Spec` has no fairness condition. It allows stuttering.

## Properties

`O1` is the bounded ballot set. `O5` is the acceptor process set.
`O14(a, b, v)` tests whether `<<b, v>>` is in the vote set of `a`.
`O3(a, b)` tests that `a` voted for no value in ballot `b`, and `O7(b, v)` is the recursive safety test. `O2(b, v)` tests
whether a quorum chose a value in one ballot, and `O15` collects all chosen
values.

`O8` checks the domains of both state variables. `O10` says one
acceptor cannot vote for two values in one ballot. `O11` says every vote is
safe at its ballot. `O12` says two acceptors cannot vote for different
values in one ballot. `O13` says an acceptor did not vote in any ballot above its highest
ballot. `O6` checks refinement to the
source abstract consensus specification. `O9` combines `O8`, `O11`,
`O12`, and `O13`. `O4` combines `Spec` with `A3`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Acceptor`, `Quorum`, `Value`
- Variables: `V1`, `V2`
- Actions: `A1(self, b)`, `A2(self, b)`, `A3`, `A4(self, b, v)`, `A5(self)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14(a, b, v)`, `O15`, `O2(b, v)`, `O3(a, b)`, `O4`, `O5`, `O6`, `O7(b, v)`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
