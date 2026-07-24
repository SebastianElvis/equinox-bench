# Natural-language formalization task

## Model

Model a finite set of consenters, a finite nonempty set of proposal values,
and a finite family of pairwise-intersecting consenter quorums. A consenter
answers offers in strictly increasing rounds. For bounded checking, the set of
rounds is the inclusive integer interval from zero through `MaxRound`.

## State

`msgs` is the persistent set of all offer and answer messages. For every
consenter, `lastRound` stores its highest accepted round, `lastVal` stores the
value accepted in that round, and `lastPrimed` says whether that accepted offer
was primed. Initially the message set is empty, every last round is minus one,
every last value is an absent-value marker outside `Values`, and every primed
flag is false.

## Communication

An offer carries a value, round, and primed flag. An answer carries the
consenter identity and repeats the accepted offer's value, round, and primed
flag. Sending adds a new record to `msgs`; messages are never removed.

A quorum-answer set contains one answer from each consenter in one quorum.
When selecting a successor, consider answers in the greatest observed round.
If any of those answers are primed, the only successor is their primed value.
Otherwise, every value appearing among answers in that greatest round is a
possible successor.

## Transitions

`Offer` may send an unprimed round-zero offer containing any value. It may also
use a quorum-answer set:

- If all answers have the same round and are all primed, it sends nothing.
- If all answers have the same round and value but are not all primed, it sends
  that value as primed in the next round, when that round is in bounds.
- If all answers have the same round but different values, it sends an
  unprimed permitted successor in the next round, when that round is in bounds.
- If answers span rounds, it sends an unprimed permitted successor in the
  greatest observed round.

`Answer(c)` selects an offer whose round is greater than `lastRound[c]`, updates
all three last-accepted fields for `c`, and appends the matching answer.
`Decided` is a stuttering marker enabled when a quorum has answers with one
round and all answers are primed. `Terminated` is a stuttering marker enabled
when finite round exhaustion leaves no offer, answer, or decision marker
enabled. `Next` is the disjunction of these transitions.

## Faults

There are no Byzantine consenters, crashes, message corruption, loss, or
removal. Asynchrony is represented by nondeterministic transition scheduling
and by choosing which historical answers a proposer observes.

## Fairness

`Spec` permits stuttering and adds no fairness condition.

## Properties

`TypeOK` checks the message records and per-consenter maps. `Chosen(v)` holds
when one quorum has same-round, all-primed answers for `v`. `Consistency`
requires any two chosen values to be equal. `Inv` is the stronger inductive
invariant over message provenance, value propagation, consenter state, and
one-answer-per-consenter-per-round. The bounded checker also requires
`SingularPrimedPerRound`: no round has two distinct primed offers, and
`ChosenRequiresEarlierUnprimedOffers`: a chosen value must have an earlier
unprimed offer of that value.

## Observable Interface

Expose exactly:

- Constants: `Consenters`, `Values`, `Quorums`, `MaxRound`
- Variables: `msgs`, `lastRound`, `lastVal`, `lastPrimed`
- Actions: `Offer`, `Answer(c)`, `Decided`, `Terminated`
- Operators: `FiniteRounds`, `Symmetry`, `Init`, `Next`, `Spec`, `TypeOK`,
  `Chosen(v)`, `Consistency`, `Inv`, `SingularPrimedPerRound`,
  `ChosenRequiresEarlierUnprimedOffers`

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Keep the offer,
answer, decision-marker, and bounded-termination transitions separate and
retain the exact observable names and arities.

## Source record
This task is grounded in the pinned
[Spire safety checker](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SpireSafe.tla),
[protocol module](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/Spire.tla),
[finite configuration](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SpireSafe.cfg),
[README](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/README.md),
and linked
[Spire paper](https://www.techrxiv.org/articles/preprint/Spire_A_Cooperative_Phase-Symmetric_Solution_to_Distributed_Consensus/13531136).
