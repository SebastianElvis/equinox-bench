# Natural-language formalization task

## Model

Model values `Value`, acceptors `Acceptor`, natural ballots, and intersecting
acceptor sets `Quorum`. Acceptors promise ballots and accept at most one value
per ballot. In the finite wrapper, `O7` is `{a1}`, `O16` is `{v1}`, `O14` is
`{{a1}}`, `O13` is `1`, and `O8` is `0..O13`. `O15` is the union of all
permutations of `O7` and `O16`. The exposed `a2`, `a3`, and `v2` constants do
not belong to these finite sets.

## State

`V1[a]` is the greatest ballot promised by acceptor `a`; `V2[a]`
and `V3[a]` record its highest accepted ballot/value; `V4` is a set of
phase records. Initially promises and accepted ballots are -1. Accepted values
use a distinguished absent-value marker outside `Value`, and no message
exists.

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

A phase-one request action takes a ballot and broadcasts a preparation. A
phase-one response action takes an acceptor. It responds to a higher prepare,
raises `V1` for that acceptor, and reports the acceptor's prior vote. A
phase-two proposal action takes a ballot and a value. It requires phase-one
responses from a quorum at that ballot. It must select the value from the
greatest reported accepted ballot, or any value if no value was reported. A
phase-two response action takes an acceptor. It accepts a phase-two proposal
whose ballot is at least the acceptor promise and updates the promise and
accepted state. `Next` chooses any enabled phase action.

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
