# Unordered-cut snapshot executable refreeze

Date: 2026-07-20

## Frozen contract

The final normalized task digest is
`sha256:7d977b07cccd2286918f9f436b596c85362610ad1e869ebc8730874a28c062d5`.
`validate-task --private`, `lint-contract`, and `audit-evaluator-api` all pass.
The evaluator audit covers `Check.tla` across 16 configurations. The public
contract contains three closed aliases, ten observable variables, five
parameterized actions, and the required candidate property operators.

## Trace and mutant evidence

All 40 witnesses were freshly replayed against the current oracle:

- 20 intended traces are admitted;
- 20 distinguishing near misses are rejected; and
- the trace audit reports no failures.

All 12 retained non-equivalent mutants were freshly scored at common
pre-normalization digest
`sha256:892e3f1f0b44c1b4bf4f1ead6c42f363e36c21c317ae3e5b0cf2533d21036684`.
Every mutant fails at least one semantic gate, for a 12/12 kill rate. The
recorded audit SHA-256 is
`408c142c4ab0529702dfe58ff6c4fa9ee655122a127d08da50eec5433bc03601`.

The four declared fairness/lasso cases are exercised by seven evaluator
liveness checks: fully fair completion, candidate liveness, candidate-Spec
fairness, the exact required weak-fairness contract, and three designated
unfair counterexamples.

## Golden parity

Direct TLA+ and genuine translated PlusCal pass all ten gates both locally and
in the pinned networkless evaluator image. Each run explores 31,700 aggregate
distinct states. The Docker result SHA-256 digests are:

- direct:
  `b9026169d31d33b81eaf83dab691a08290349485c79565b89c7b569c2dab4897`;
- PlusCal:
  `5a66b5eefabdeb256d230730254fb85cfed33418d6207ec5dfcc53c3e21b52c5`.

## Isolated candidate-property controls

The controls changed only one candidate-authored property at a time and ran
in the pinned networkless image. The canonical oracle was restored byte for
byte after each run.

- With `Safety == FALSE`, all other nine gate families pass and only `safety`
  fails. Result SHA-256:
  `79268d4977553969143f1201a350b5c85f2f1ef0e9354b23b12fc067b26727e6`.
- With `Liveness == FALSE`, all other nine gate families pass and only
  `liveness` fails. Result SHA-256:
  `083cd662d4dfc4354fafb96417ff0e04d5e6556b9c7ee38a3f1a5fbed2d4e3ff`.

This closes the task-local executable evidence, property-isolation, and
direct/PlusCal parity requirements.

