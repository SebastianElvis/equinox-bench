# Natural-language formalization task

## Protocol

Specify Fast Paxos under a model that permits process crashes and lost or duplicated messages. The protocol must preserve nontriviality and consistency while representing the fast-path consensus behavior.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `FastQuorums, FastBallots, any, none, Replicas, Values, Ballots, Quorums`
- Variables: `cValue, messages, decision, maxBallot, maxVBallot, maxValue`
- Initialization/transition/specification operators present upstream:
  `FastInit, FastNext, FastSpec, PaxosInit, PaxosNext, PaxosSpec`
- Upstream checker entry points: `SPECIFICATION FastSpec`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
