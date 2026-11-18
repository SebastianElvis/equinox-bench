# Natural-language formalization task

## Model

Model values `Value`, acceptors `Acceptor`, natural ballots, and intersecting
acceptor sets `Quorum`. Acceptors promise ballots and accept at most one value
per ballot. In the finite wrapper, `O7` is `{a1}`, `O16` is `{v1}`, `O14` is
`{{a1}}`, `O13` is `1`, and `O8` is `0..O13`. `O15` is the union of all
permutations of `O7` and `O16`. The exposed `a2`, `a3`, and `v2` constants do
not belong to these finite sets.

Define the ballot set as one nullary operator. Use the name that the
supplied configuration replaces with the finite ballot set. The operator is
the set of natural numbers. Every ballot quantifier in `Next` ranges over this
operator. The finite configuration replaces it with `O8`.

## State

`V1[a]` is the greatest ballot promised by acceptor `a`; `V2[a]`
and `V3[a]` record its highest accepted ballot/value; `V4` is a set of
phase records. Accepted values use a distinguished absent-value marker
outside `Value`. Define this marker as one nullary operator. Use the name to
which the supplied configuration assigns a model value of the same name.
Initially, `V1` and `V2` map every acceptor to -1, `V3` maps every acceptor to
this marker, and `V4` is empty.

## Communication

Messages are persistent set elements: phase-1 prepare, phase-1 promise with
prior accepted data, phase-2 proposal, and phase-2 acceptance.

Each message in `V4` is a record. Its `"type"` field holds the message kind:
`"1a"` for a prepare, `"1b"` for a promise, `"2a"` for a proposal, and `"2b"`
for an acceptance. Every message has a `"bal"` field that holds its ballot.

- A `"1a"` message has only the fields `"type"` and `"bal"`.
- A `"1b"` message has the fields `"type"`, `"acc"`, `"bal"`, `"mbal"`, and
  `"mval"`. The `"acc"` field holds the responding acceptor. The `"mbal"` and
  `"mval"` fields hold that acceptor's highest accepted ballot and value at the
  time of the response.
- A `"2a"` message has the fields `"type"`, `"bal"`, and `"val"`. The `"val"`
  field holds the proposed value.
- A `"2b"` message has the fields `"type"`, `"acc"`, `"bal"`, and `"val"`. The
  `"acc"` field holds the accepting acceptor, and the `"val"` field holds the
  accepted value.

## Transitions

Each action adds at most one message to `V4` and never removes a message.
Each action changes only the variables that it names.

- The phase-one request action takes a ballot `b` in the ballot set. It has no
  other guard. It adds the `"1a"` message with ballot `b` to `V4`.
- The phase-one response action takes an acceptor `a`. It requires a `"1a"`
  message in `V4` whose ballot is greater than `V1[a]`. It sets `V1[a]` to
  that ballot. It adds a `"1b"` message with `"acc"` equal to `a`, that
  ballot, `"mbal"` equal to `V2[a]`, and `"mval"` equal to `V3[a]`.
- The phase-two proposal action takes a ballot `b` in the ballot set and a value
  `v` in `Value`. It requires that `V4` contains no `"2a"` message with
  ballot `b`. It also requires a quorum `Q` in `Quorum` such that every
  acceptor in `Q` has a `"1b"` message with ballot `b` in `V4`. Consider the
  `"1b"` messages with ballot `b` from acceptors in `Q` whose `"mbal"` is at
  least 0. Either no such message exists, or one such message has `"mval"`
  equal to `v` and an `"mbal"` that is at least the `"mbal"` of every other
  such message. The action adds the `"2a"` message with ballot `b` and value
  `v` to `V4`.
- The phase-two response action takes an acceptor `a`. It requires a `"2a"`
  message in `V4` whose ballot is at least `V1[a]`. It sets `V1[a]` and
  `V2[a]` to that ballot and sets `V3[a]` to the message value. It adds a
  `"2b"` message with `"acc"` equal to `a` and the same ballot and value.

`Next` chooses any enabled phase action.

## Faults

Message delivery is asynchronous, but persistent message facts are not lost.
No Byzantine acceptor behavior occurs.

## Fairness

The behavior specification has no fairness. `O11` adds weak fairness for the
phase-one request at ballot `O13`, every phase-two proposal at that ballot,
and the combined response action for `a1` and `a2`. `O12` requires an eventual
nonempty chosen set. `O17` is the source voting behavior under the refinement
mapping.

## Properties

The type invariant checks acceptor state and messages. The main invariant
combines typing and agreement. The voting refinement records accepted votes
and chosen values. It requires safe votes, one vote per acceptor and ballot,
and one value per ballot. `O2` is the checker form of the type predicate.
`O1` combines `O2` with the last three conjuncts of the main invariant. `O10`
uses `O1` as its initial predicate and then permits protocol steps. `O3`
through `O6` expose the four main-invariant conjuncts separately. `O9` checks
that each `O10` step implements a voting step or stutter.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Acceptor`, `Quorum`, `Value`, `a1`, `a2`, `a3`, `v1`, `v2`
- Variables: `V1`, `V2`, `V3`, `V4`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O16`, `O17`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
