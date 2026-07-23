# Abstract thread barrier bounded semantic gold check

Date: 2026-07-21

## Source and prompt audit

The oracle is the exact imported `APBarrier.tla` root at SHA-256
`09e60969912d06bdbb88e391d821acb8e29718f78e6a15352a758ea826f4090a`.
It declares only constant `N` and variable `pc`, then obtains `Init`, `b0`,
`b1`, `Next`, `Spec`, `TypeOK`, and `BarrierProperty` through the unqualified
instance of the exact imported `Barrier.tla` dependency at SHA-256
`e4a28b2900e3769602e700c3d474e5ac2147a1187ce80ef2f365a029abc5c220`.

The prompt previously described `N, VARIABLES, pc` as constants. That is not
the source API: `VARIABLES` is a declaration keyword and `pc` is the sole
variable. The prompt now names constant `N`, variable `pc`, the source-defined
initialization, transition, specification, and property operators, and both
checker directives from the imported configuration. No protocol behavior was
changed or authored.

## Gold comparison

The bounded bidirectional evaluator ran with networking disabled in
`tla-agent-bench:semantic-current` (local image ID
`94316897529011dc60e1f94c4ee35fc59844da70c20cf7e9ead72bedf8a73ad9`)
and the pinned TLA+ Tools 1.7.4 JAR at SHA-256
`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`.

The candidate was the exact `APBarrier.tla` oracle with only the outer module
header changed from `APBarrier` to `Solution`. The evaluator-owned
`semantic-small.cfg` contains only `CONSTANT N = 6`, exactly the finite
assignment in the imported `APBarrier.cfg`. Both exhaustive directions
completed:

- oracle behavior in candidate: 258 generated / 64 distinct states, TLC
  duration 0.580 seconds;
- candidate behavior in oracle: 258 generated / 64 distinct states, TLC
  duration 0.596 seconds.

The evaluator returned `semantic_pass: true`,
`semantic_equivalence_assessed: true`, and `official_pass: null`. Each
direction had a 120-second limit and completed in under one second of TLC
time.

## Source action and property coverage

A separate network-disabled direct TLC run used the same exact modules and
`N = 6`, with coverage enabled and the source-defined `Spec`, `TypeOK`, and
`BarrierProperty`. It completed with no error after 194 generated / 64
distinct states at depth 7 in under one second.

The 64 states are all subsets of six processes at the barrier. TLC's source
coverage reported evaluations in both action bodies:

- the arrival action `b0(self)` at `Barrier.tla` lines 17–18, including 192
  executions of its state update; and
- the simultaneous release action `b1` at lines 21–22, including one
  execution of its all-process reset.

The `TypeOK` body at line 33 was evaluated over all 64 distinct states.
`BarrierProperty` was also enabled as a temporal property and the exhaustive
run completed without a violation. The auxiliary
`semantic-source-check.cfg` records only these source operator names and the
same imported finite constant assignment; it defines no transition logic.

## SANY warnings-only compatibility

Both exact modules produce the upstream warning that `APBarrier`'s annotated
local `vars` definition duplicates `vars` imported by `INSTANCE Barrier`.
SANY exits successfully with `*** Warnings: 1`, but places that warning below
its generic `Semantic errors:` heading.

The toolchain success predicate previously rejected the heading by itself,
preventing TLC from running despite exit code zero and the absence of errors.
It now admits warnings-only, exit-zero output while retaining the full warning
in diagnostics. It still fails closed on a nonzero exit, timeout,
`*** Errors:`, fatal parsing output, or `AbortException`; focused regression
tests cover all of those cases.

## Limitations

- This sidecar establishes equality of the complete one-variable state vector
  only for the imported finite scope `N = 6`; it is not an unbounded proof.
- The gold comparison checks `Init` and `Next` with stuttering in both
  directions. The direct run supplies separate evidence for the two source
  actions and source properties.
- The sidecar has no mutants, robustness scopes, fairness gate, trace suite,
  or official benchmark verdict. The source `Spec` imposes no fairness.
- The candidate is an identity control. No benchmark-authored implementation
  or modified protocol action participates in the comparison.

