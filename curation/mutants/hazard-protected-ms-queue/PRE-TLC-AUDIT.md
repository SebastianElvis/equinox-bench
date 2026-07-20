# Hazard-protected MS queue executable refreeze

Status: direct TLA+ executable refreeze complete; genuine PlusCal parity remains
an explicit release blocker.

## Frozen contract and provenance

Prompt version 1.1 exposes four executable aliases, twenty-six observable
variables, twenty exact parameterized actions, and the required `Init`, `Next`,
`Spec`, `TypeOK`, `Safety`, `Liveness`, and `StateConstraint` operators.
`validate-task --private`, `lint-contract`, and `validate-submission` all accept
the frozen package.

The rationale retains task-specific selection reasoning and three source links:

- Michael and Scott's PODC 1996 queue paper,
  `https://doi.org/10.1145/248052.248106`;
- Michael's TPDS 2004 hazard-pointer paper,
  `https://doi.org/10.1109/TPDS.2004.8`;
- the BSD-3-Clause OOPSLA 2023 mechanized artifact pinned at
  `https://github.com/kaist-cp/smr-verification/tree/53fdc1648c17c5527c2499ed0ad10d55c01e1344/theories/hazptr`.

The final direct-oracle submission digest is
`sha256:ef7f9f989a2bf7755893f443123bf93e84d59a4de2cc8f6f42b5eb5b21e42a44`.
The final task digest is
`sha256:faabd27b516f0b80c8f6a5b3c451bae8cb695882de4edfb9d6a76e3088dda4d6`.
The private and submission oracle modules are byte-identical with module
SHA-256 `cb75d91fa746811fe8ffd7a23a8474414973b55f03d8437f925b1108bc690fe3`.

## Direct oracle and evaluator evidence

The direct oracle passes all ten gate families locally and in the pinned,
network-disabled evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.
Both runs explore 1,101,185 TLC distinct states and report:

- package/build 1/1;
- execution 3/3;
- non-vacuity 3/3;
- positive inclusion 22/22;
- negative exclusion 21/21;
- under-specification 2/2;
- over-specification 2/2;
- safety 2/2;
- liveness 7/7;
- robustness 2/2.

Evidence:

- `direct-score-refreeze.json`, SHA-256
  `aaeedfddb7f954abb6d0bbae01cd5394bab5f123c58672a2f9502ad778e2f71e`;
- `docker-score-refreeze.json`, SHA-256
  `46d48cb870c1683eab0adbe1ee4c3285f46a0c8372e41ee32fe391d8469d5818`;
- `evaluator-api-refreeze.json`, SHA-256
  `0a8c82aec55b204af4c5657115871192ee45f66b908223b421f11f5b60457b6c`.

The evaluator API audit accepts the single hidden wrapper module and all
seventeen hidden configurations.

## Traces, mutants, fairness, and candidate properties

All twenty positive and twenty negative frozen traces validate. The trace audit
has SHA-256
`435121c3e300dd2530814cb1f930d10d48aa2663583b271a284ded5d99b7538c`.

All twelve retained mutants were rescored against evaluated task digest
`sha256:051ec1cbc9b31503ba95783779f35c2c64b9f8a0e38ceac0db52bb287d527624`.
The subsequent machine-audit normalization is the only reason the final task
digest differs. Every result records the same evaluated digest, every mutant is
killed, and `audit.json` reports kill rate 1.0 with SHA-256
`6dfc43ede4c843fa534a07941abaf0ad4b80b52e6820d4bf789aa3e192497351`.
The individual result JSON files are retained under `results-refreeze/`.

The five registered fairness cases cover candidate-declared liveness, full
worker-and-scan weak fairness, no fairness, worker-only fairness, and scan-only
fairness. The fair cases pass and each designated unfair variant produces the
expected temporal violation.

Transient controls were scored and the canonical oracle was then restored
byte-for-byte:

- false candidate `Safety` fails only the safety gate
  (`property-safety-false.json`, SHA-256
  `0862f55b047069fa719c7afde93f2e8de591809383b2b09440ff496587bc9a64`);
- false candidate `Liveness` fails only the liveness gate
  (`property-liveness-false.json`, SHA-256
  `92b78422d13bd3fa91f776430c9f28dc36e0ed2e74c299455e0b095973310114`).

## Genuine PlusCal blocker

A genuine exact-action PlusCal package is feasible in principle but is not safe
to claim without a separate implementation and parity audit. The obstacle is
not syntax; it is preserving the public transition boundary.

The translator naturally emits a process-label action parameterized by `self`.
This contract additionally requires `BeginPush(p, v)`,
`ObserveHazards(p, q)`, and `Reclaim(p, n)`. A faithful PlusCal implementation
must use internal labels such as `PCBeginPush`, `PCObserveHazards`, and
`PCReclaim`, then define public wrapper actions that recover the chosen
`v`, `q`, or `n` from the same atomic transition. It must also keep every branch
of `PushCAS` and `PopCAS` in one translated action: splitting the validation,
helping, link/head CAS, abstract `contents` update, or phase change across
labels would introduce observable intermediate states and fail trace parity.

Hazard publication and validation have a second boundary constraint.
`ProtectHead`/`ProtectTail` must atomically publish the address and save its
generation, while `ValidateHead`/`ValidateTail` must be distinct later actions;
similarly, `ProtectNext`, `ValidateNext`, and `ReadTail` cannot be fused. The
translated `pc` may be auxiliary, but the public `phase` updates and public
action wrappers must project exactly to the direct oracle.

Until a translated package passes SANY, all forty trace witnesses, exact
projected state/action parity, all ten local gates, and all ten pinned-Docker
gates at one final digest, PlusCal parity remains a release blocker rather than
an inferred success.
