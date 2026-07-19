# Byzantine Paxos by certified refinement

Write an executable TLA+ or PlusCal specification of this one-decree
Byzantine consensus protocol.

## Model

`Good` and `Faulty` are disjoint finite acceptor sets; their union is the set
of authenticated acceptor identities. Faulty acceptors may send arbitrary
well-typed messages, but cannot use a good acceptor’s identity. Ballots are
the integers from zero through `MaxBallot`. `Value` is finite and `None` is
outside all protocol sets.

Every member of `ByzQuorum` is an acceptor set. Any two Byzantine quorums
intersect in at least one good acceptor. Every member of `WeakQuorum` is an
acceptor set containing at least one good acceptor. Do not replace these with
ordinary nonempty intersection.

Messages are persistent: sending adds to a set and duplicate receipt is
idempotent. The network can delay or reorder all messages.

Use these exact public type domains and record schemas:

```tla
Ballot == 0..MaxBallot
Acceptor == Good \cup Faulty
RelayRecord == [bal : Ballot, val : Value]
Message == [
  type : {"1a", "1b", "1c", "2av", "2b"},
  bal  : Ballot,
  val  : Value \cup {None},
  acc  : Acceptor \cup {None},
  mbal : Ballot \cup {-1},
  mval : Value \cup {None},
  hist : SUBSET RelayRecord
]
```

Every message is a total record with exactly the seven fields `type`, `bal`,
`val`, `acc`, `mbal`, `mval`, and `hist`, even where a field is semantically
unused. The message-type tags are the exact quoted strings `"1a"`, `"1b"`,
`"1c"`, `"2av"`, and `"2b"`; unquoted model values or alternative tag names
do not satisfy the observable contract. Every relay-history element is a
total record with exactly the two fields `bal` and `val`.

## State

For each good acceptor, keep its highest participated ballot, highest ballot
in which it voted, and corresponding value. Keep, per good acceptor, (1) a
summary of relays it has sent, retaining only the highest ballot for each
value, and (2) the set of phase-1b messages it knows were actually sent.
Keep the global persistent message set.

Initially all ballot fields are minus one, vote values are `None`, relay and
knowledge sets are empty, and no messages have been sent.

## Transitions

- `Phase1a(b)` may send a prepare for any bounded ballot.
- `Phase1b(a,b)` lets good acceptor `a` respond to an existing prepare only
  when `b` is higher than its maximum ballot. The response reports its last
  vote and its complete relay summary, then advances its maximum ballot.
- `Phase1c(b,v)` models an arbitrary leader. It may propose any value at any
  time, including multiple conflicting values at one ballot.
- `Learn1b(a,b,sender)` lets a good acceptor learn the phase-1b messages that
  authenticated `sender` actually sent at `b`; it may not invent them.
- `Phase2av(a,b,v)` relays an existing proposal only if `a` has not relayed in
  ballot `b` or any later ballot and its known phase-1b messages prove `v`
  safe at `b`.
- `Phase2b(a,b,v)` casts a vote only after matching relays for `b,v` from all
  members of one Byzantine quorum. It advances both maximum-ballot fields.
- `Fake1b`, `Fake2av`, and `Fake2b` allow a faulty acceptor to fabricate the
  corresponding well-typed message under its own identity. Faulty state is
  otherwise unconstrained and need not be stored.

## Safe-value evidence

Good acceptor `a` knows value `v` is safe at ballot `b` if either:

1. it knows one phase-1b message at `b` from every member of a Byzantine
   quorum and every such message reports no prior vote; or
2. for some earlier ballot `c`, it knows messages at `b` from every member of
   a Byzantine quorum, each reports a last-vote ballot at most `c`, and every
   report exactly at `c` names `v`; additionally, for every member of one
   weak quorum it knows a phase-1b message whose relay summary contains `v`
   at ballot at least `c`.

The two quorum witnesses need not be the same set.

## Properties and scope

A value is chosen at a ballot when every member of one Byzantine quorum has a
matching phase-2b message. `Safety` includes type correctness and historical
agreement: at most one value is ever chosen. This source task is safety-only;
do not claim asynchronous termination or add leader fairness.

`StateConstraint` bounds the persistent message set by `MaxMessages` for
exhaustive checking; it is a scope bound, not a protocol guard.

## Observable interface

Keep the observable variables `maxBal`, `maxVBal`, `maxVVal`,
`relayHistory`, `knownPromises`, and `messages`; the exact action signatures
listed in `task.yaml`; and operators `Init`, `Next`, `Spec`, `TypeOK`,
`Safety`, and `StateConstraint`. Their exact observable types are:

```tla
maxBal       \in [Good -> Ballot \cup {-1}]
maxVBal      \in [Good -> Ballot \cup {-1}]
maxVVal      \in [Good -> Value \cup {None}]
relayHistory \in [Good -> SUBSET RelayRecord]
knownPromises \in [Good -> SUBSET Message]
messages     \subseteq Message
```

Auxiliary state is allowed.
