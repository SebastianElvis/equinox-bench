# Natural-language formalization task

## Model

Model a finite set of consenters, a finite nonempty set of proposal values,
and a finite family of pairwise-intersecting consenter quorums. A consenter
answers offers in strictly increasing rounds. For bounded checking, the set of
rounds is the inclusive integer interval from zero through `MaxRound`.

## State

`V4` is the persistent set of all offer and answer messages. For every
consenter, `V2` stores its highest accepted round, `V3` stores the
value accepted in that round, and `V1` says whether that accepted offer
was primed. Initially the message set is empty, every last round is minus one,
every last value is an absent-value marker outside `Values`, and every primed
flag is false. The finite configuration sets the absent-value marker to the
string `"none"`.

## Communication

An offer carries a value, round, and primed flag. An answer carries the
consenter identity and repeats the accepted offer's value, round, and primed
flag. Sending adds a new record to `V4`; messages are never removed.

Each message in `V4` is a record. Its `"type"` field is `"Offer"` for an offer
and `"Answer"` for an answer.

- An `"Offer"` message has the fields `"type"`, `"val"`, `"round"`, and
  `"primed"`. These fields hold the offered value, the round, and the primed
  flag.
- An `"Answer"` message has the fields `"type"`, `"cons"`, `"lastVal"`,
  `"lastRound"`, and `"lastPrimed"`. The `"cons"` field holds the answering
  consenter. The other fields repeat the `"val"`, `"round"`, and `"primed"`
  fields of the accepted offer.

A quorum-answer set contains one answer from each consenter in one quorum.
When selecting a successor, consider answers in the greatest observed round.
If any of those answers are primed, the only successor is their primed value.
Otherwise, every value appearing among answers in that greatest round is a
possible successor.

## Transitions

The offer action may send an unprimed round-zero offer that contains any
value. It may also use a quorum-answer set:

- If all answers have the same round and are all primed, it sends nothing.
- If all answers have the same round and value but are not all primed, it sends
  that value as primed in the next round, when that round is in bounds.
- If all answers have the same round but different values, it sends an
  unprimed permitted successor in the next round, when that round is in bounds.
- If answers span rounds, it sends an unprimed permitted successor in the
  greatest observed round.

The answer action takes a consenter. It selects an offer whose round is
greater than that consenter's entry in `V2`, updates all three last-accepted
fields for the consenter, and appends the matching answer. The decision marker
is a stuttering step. It is enabled when a quorum has answers with one round
and all answers are primed. The termination marker is also a stuttering step.
It is enabled when finite round exhaustion leaves no offer, answer, or
decision marker enabled. `Next` is the disjunction of these transitions.

## Faults

There are no Byzantine consenters, crashes, message corruption, loss, or
removal. Asynchrony is represented by nondeterministic transition scheduling
and by choosing which historical answers a proposer observes.

## Fairness

The behavior specification permits stuttering and adds no fairness condition.

## Properties

The type invariant checks the message records and per-consenter maps. A value
is chosen when one quorum has same-round, all-primed answers for that value.
The consistency property requires any two chosen values to be equal. The
stronger inductive invariant covers message provenance, value propagation,
consenter state, and one answer per consenter per round. The bounded checker
also requires `O11`: no round has two distinct values in primed answers. It
requires `O3`: a value chosen in one round must have an earlier quorum of
unprimed answers for that value.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Consenters`, `MaxRound`, `Quorums`, `Values`
- Variables: `V1`, `V2`, `V3`, `V4`
- Actions: none
- Operators: `Init`, `Next`, `O1(p)`, `O10`, `O11`, `O12`, `O2`, `O3`, `O4`, `O5`, `O6(a, b)`, `O7`, `O8(M)`, `O9`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
