# Lossy hinted-handoff register executable refreeze

Status: direct-TLA+ release evidence complete; genuine PlusCal parity remains a
release blocker.

## Frozen contract and provenance

Prompt version 1.3 publishes the exact `Clock`, `Version`, `Hint`, `Kind`,
`Message`, and `Phase` aliases used by all eleven observable variables. The
nineteen parameterized actions and required `Init`, `Next`, `Spec`, `TypeOK`,
`Safety`, `Liveness`, `StateConstraint`, and `Symmetry` operators pass the
contract linter and evaluator-API audit.

The rationale retains the Dynamo SOSP paper, DOI
`10.1145/1294261.1294281`, pinned TLA+ Examples commit
`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`, and pinned upstream PlusCal
commit `559f4b1e1956999fe8751acc3720b671822d21f8`. The locally archived Dynamo
PDF has SHA-256
`5cacd624cd7bfd37e3d22e04d8c2e347a49579d2927dbb06f40a89c0bcd40bd4`.
The rationale explains why sloppy-holder identity, vector-clock siblings,
durable hints, lossy acknowledgements, recovery, and conditional liveness make
the task discriminating.

## Executable evidence

- Final task digest:
  `sha256:f5c438734e038ebf1122c4155e7d22cdd72ae4bc2ee518a856f583541f6281b5`.
- Direct oracle submission digest:
  `sha256:e828e8dfb534ce18289822aa988132e164ddda7b040d94fb571df1e1584236f3`.
- Local and digest-pinned networkless Docker scores both pass all ten gates,
  explore exactly 1,116,743 distinct TLC states, and report 3/3 execution,
  7/7 non-vacuity, 23/23 positive inclusion, 23/23 negative exclusion,
  2/2 under-specification, 2/2 over-specification, 2/2 safety, 10/10
  liveness, and 2/2 robustness checks.
- All 43 declared traces replay: 21 positive and 22 negative.
- All 12 retained mutants are killed on common evaluated task digest
  `sha256:f75bb33c9375447963d3363b55cf942032360ee34b3a4c1b7c1252ca9bd08453`;
  the normalized audit has a 1.0 kill rate.
- The seven fairness cases cover full service, omitted retry/request/response/
  completion fairness, clogged-slot service with and without fairness, and
  transient quorum loss.
- An exact-copy `Safety == FALSE` control fails only safety. An exact-copy
  `Liveness == FALSE` control fails only liveness.
- `small.cfg`, `medium.cfg`, and `edge.cfg` use two singular `INVARIANT`
  directives instead of a plural `INVARIANTS` directive. TLC semantics are
  unchanged; this prevents the candidate safety directive from leaking into
  the generated refinement configuration and restores diagnostic gate
  isolation.

The pinned evaluator image is
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.

## Genuine PlusCal blocker

The pinned upstream `VoldemortKV` artifact was inspected at its exact commit.
Its two PlusCal-bearing files are:

- `voldemortSimple.tla`, SHA-256
  `6850b6e60bcccc99a2d6cc5494a79060b9994d7f6d481f9bda65e748b5106473`;
- `voldchain.tla`, SHA-256
  `0c78afbf2fa5f47f56b086859a5b97d4d930abf8b85dd458e83c3bf8806d48a3`.

Neither source can be adapted while preserving this benchmark's exact
observable and action API. `voldemortSimple` performs direct quorum updates
over scalar `[ver, val]` records: it has no message network, loss/drop,
logical-home versus fallback-holder distinction, hinted-handoff obligations or
acknowledgements, vector clocks, concurrent siblings, epochs, stale-response
rejection, or read repair. `voldchain` instead models a reconfigured chain with
per-process sequence inboxes and the same scalar-version abstraction; it also
lacks the required sloppy-quorum and hinted-handoff semantics.

Adopting either translated action graph would therefore change the admitted
projected behaviors and omit most of the nineteen required actions. Closing
PlusCal parity requires authoring and independently translating a new PlusCal
algorithm with this exact record/action interface; presenting either upstream
model as equivalent would be false. No benchmark PlusCal package is claimed.
