# Natural-language formalization task

## Protocol

Specify the non-blocking atomic-commit protocol described by the Babaoğlu-Özalp-Toueg lineage, including its distributed decision behavior under the source model.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `participants, yes, no, undecided, commit, abort, waiting, notsent, VARIABLES, participant, coordinator`
- Variables: `participant, coordinator`
- Initialization/transition/specification operators present upstream:
  `Init, InitCoordinator, InitNB, InitParticipant, InitParticipantNB, Spec, SpecNB`
- Upstream checker entry points: `SPECIFICATION SpecNB`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
