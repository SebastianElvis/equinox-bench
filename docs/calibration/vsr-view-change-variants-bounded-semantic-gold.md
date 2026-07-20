# VSR view-change variants bounded semantic gold checks

Date: 2026-07-21

## Scope and contracts

The two analysis modules share the same twelve constants but do not share the
base `VSR` state vector or even the same state vector as each other.
`VR_INC_RESEND` declares seventeen variables, including `rep_sent_svc` and
`rep_recv_dvc`; `VR_ASSUME_NEWVIEWCHANGE` declares fifteen variables and has
neither. Each semantic contract therefore records its own complete upstream
declaration surface.

Both curator-owned `semantic-small.cfg` files use three replicas, one command
value, one timer-triggered view change, and no explicit no-progress changes.
This is the smallest tested scope that reaches higher-view do-view-change
handling while retaining a three-replica majority.

## Source action coverage

Separate exhaustive source-only runs used the exact imported transition
systems, `Spec`, deadlock checking disabled, and TLC action coverage.

For `VR_INC_RESEND`, TLC completed with 135,162 generated / 52,635 distinct
states at depth 24. It exercised the complete normal and view-change path,
including 75 `ReceiveHigherDVC` transitions, 13,203 `SendDVC` transitions,
2,715 `SendSV` transitions, and 26,167 `ReceiveSV` transitions. This scope did
not enable `ResendSVC`.

For `VR_ASSUME_NEWVIEWCHANGE`, TLC completed with 106,794 generated / 42,753
distinct states at depth 24. It likewise exercised all normal and view-change
actions except the deliberately disabled `NoProgressChange`, including 75
`ReceiveHigherDVC` transitions, 13,203 `SendDVC` transitions, 2,715 `SendSV`
transitions, and 20,146 `ReceiveSV` transitions.

An exploratory incremental-resend scope with three replicas and two timer
changes did reach `ResendSVC`. It was not retained: at the 60-second progress
snapshot it had already generated 6,052,068 states, found 2,177,754 distinct
states, and still had 931,040 states queued. The exploratory run was manually
stopped without an exhaustive verdict. The committed scope makes no resend
coverage claim.

## Docker gold comparisons

Both checks ran in network-disabled `tla-agent-bench:semantic-current` with
the pinned TLA+ Tools 1.7.4 JAR:

`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`.

Each candidate was its exact imported upstream module with only the module
header renamed to `Solution`.

For `vsr-view-change-incremental-resend`:

- oracle behavior in candidate: 187,797 generated / 52,635 distinct states,
  depth 24, TLC duration 18.519 seconds;
- candidate behavior in oracle: 187,797 generated / 52,635 distinct states,
  depth 24, TLC duration 18.041 seconds.

For `vsr-view-change-assume-new-view-change`:

- oracle behavior in candidate: 149,547 generated / 42,753 distinct states,
  depth 24, TLC duration 12.856 seconds;
- candidate behavior in oracle: 149,547 generated / 42,753 distinct states,
  depth 24, TLC duration 13.189 seconds.

SANY and TLC passed in every direction. Both evaluators returned
`semantic_pass: true`, `semantic_equivalence_assessed: true`, and
`official_pass: null`. Every direction completed within its 120-second limit.

## Limitations and prompt finding

- The committed incremental scope exercises increment-mode higher-view
  handling but not the `ResendSVC` action. It therefore cannot distinguish a
  candidate that is correct in this bounded graph but mishandles the
  source-defined resend path.
- With only one timer change, higher-view delivery is exercised but does not
  produce every possible multi-view gap. In particular, the assume-mode
  assignment to the received view is not tested across arbitrarily large
  jumps.
- The wrappers compare finite `Init`/`Next` behavior over each full state
  vector. They do not check named actions, safety properties, `LivenessSpec`,
  fairness, or temporal convergence.
- The sidecar audit found and repaired two prompt/API defects before
  calibration: the assume-mode prompt named nonexistent `rep_svc_recv` and
  `rep_dvc_recv` variables, and the incremental prompt omitted the
  source-defined `ResendSVC` action. Regression tests now compare those prompt
  surfaces with the exact executable variants.
- The finite configurations are curator metadata, not imported upstream
  checker configurations. No transition logic was authored or modified.
- No auxiliary-state projection, trace corpus, mutants, robustness scopes, or
  official benchmark verdict is included.
