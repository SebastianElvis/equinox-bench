# Nano blockchain semantic binding

This task has an exact bounded semantic binding.

`MCNanoSmall.cfg` binds the three-argument `CalculateHash` constant to the
source operator `CalculateHashImpl`. The general adapter recovers that complete
multiline definition and its exact reachable source dependencies. It does not
change the pinned source or configuration.

The reversible module-header identity candidate passes both behavioral
directions. Each direction reaches 3,003 distinct states at depth 7. This is a
finite diagnostic identity result, not an official agent score.

Evidence is in `exact-source-identity.json`. The evaluator contract is in
`semantic-contract.yaml`, and `semantic-small.cfg` contains only the exact
constant blocks from the pinned upstream configuration.
