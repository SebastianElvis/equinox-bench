# Sequence-ring multicast refreeze evidence

Date: 2026-07-20

Current normalized task digest:
`sha256:94a662b12996ffed7002d3f742cfcb0cd27fd071e98c49062fa564c2cf9d66e0`.

Fresh evidence at that digest:

- `validate-task --private`, `lint-contract`, and the 14-configuration
  evaluator-API audit pass;
- all 40 trace witnesses pass: 20 positive and 20 negative;
- the direct TLA+ oracle passes all ten gates locally and in the pinned
  networkless evaluator image;
- the genuine translated PlusCal package passes all ten gates in the pinned
  image;
- direct and PlusCal runs each explore 1,868 aggregate distinct states;
- all 12 retained mutants are freshly killed at the common pre-normalization
  digest
  `sha256:c28f18d9a5482f79a1f03145a78502093ed8418a7457d9858937078551395e10`;
- `record-mutant-audit` normalized all 12 records to the final task digest
  above with a 100% kill rate;
- a candidate with `Safety == FALSE` fails only the safety gate, while a
  candidate with `Liveness == FALSE` fails only the liveness gate.

The direct oracle was restored byte-for-byte after both controlled runs; its
SHA-256 is
`4b40717045f421670c1ab7ca101b1e81dc139ead679d3ac743fa053af60bf2c4`.
This task is promotable.
