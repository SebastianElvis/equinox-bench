# Quorum reconfiguration machine audit

## Frozen package

- Final task digest:
  `sha256:d09eaf366fdb5765ad18695eac072b2a8af9540d1650f058c74a9efbe2b44455`
- Evaluator source commit: `164023f`
- Evaluator: `tlabench` 0.1.0, pinned networkless Docker execution, eight workers
- TLA+ tools: TLC 2.19, revision `5a47802`
- Runtime: OpenJDK 26.0.1

The final direct and PlusCal runs used evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.
The earlier local results remain useful reproducibility evidence.

## Golden submissions

Both independently authored artifacts pass every mandatory gate at the frozen
task digest. Each run explores 187,307 distinct TLC states.

| Artifact | Result | Result digest |
|---|---|---|
| Direct TLA+ oracle | `direct-final-score.json` | `sha256:d2d24c07920d35615f5f00094314ac31ea04d3cff283c46aa0520efbf1f405b5` |
| Genuine PlusCal model | `pluscal-final-score.json` | `sha256:4eaaa6cf1ef909283caf813e19ebb3539be6d132ee4059dad9a9a7ee897eca00` |

For each artifact the gate counts are package 1/1, execution 3/3,
non-vacuity 3/3, positive inclusion 22/22, negative exclusion 21/21,
under-specification 1/1, over-specification 1/1, safety 2/2, liveness 7/7,
and robustness 2/2.

## Trace and fairness evidence

The corpus has 20 positive and 20 distinct negative traces. Oracle and PlusCal
trace audits both validate 40/40 and are byte-identical:
`sha256:d53844f4ddcb01821da1631c6cf1ca536f72d52228496f589ea618467903dc46`.

Five fairness/lasso cases cover the fair progress path, the unfair
counterfactual, and missing prepare, write, or commit fairness. Candidate
`Safety` and `Liveness` are checked diagnostically; an unfair candidate
liveness counterfactual is expected to fail.

## Mutant evidence

All 12 retained, semantically non-equivalent mutants are killed. The normalized
audit is `audit.json`, digest
`sha256:1f7c08bb23b74b7a51141e0364445daa787d61b5dd93cfba8ac2469f624bcbd1`.
Its records bind every result and submission digest to the evaluated task
digest
`sha256:8495659ebbdc521bcec2bd9b4813b781a68dbe34681fcddc64cabb001b2c0e12`
and record the post-normalization frozen digest above. The digest transition is
caused solely by writing those machine records into `private/mutants.yaml`.

Eleven mutants are distinguished by executable safety, trace-language, or
robustness evidence. `mutant-no-commit-fairness` is a pure temporal kill and
fails only the liveness gate.
