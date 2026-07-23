# Azure buffer-pool wedge bounded semantic gold check

Date: 2026-07-21

## Gold comparison

The bounded bidirectional semantic evaluator was run in the network-disabled
`tla-agent-bench:semantic-current` image (local image ID `943168975290`) with
the pinned TLA+ Tools 1.7.4 JAR:

`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`.

The candidate was the pinned Azure `BufferpoolSingleflight.tla` oracle with
only its module header changed from `BufferpoolSingleflight` to `Solution`.
No transition, guard, constant declaration, variable declaration, helper,
property, fairness condition, or configuration byte was copied from a
benchmark-authored implementation.

The curator-owned `semantic-small.cfg` supplies only finite constant values:
two tasks, one key, one physical page, one page per stripe, at most one
cancellation, and both `ReleaseBeforeWake` and `PreserveOnCancel` fixed to
false. Both exhaustive identity-refinement directions completed:

- oracle behavior in candidate: 150 generated / 53 distinct states, depth 10,
  TLC duration 0.765 seconds;
- candidate behavior in oracle: 150 generated / 53 distinct states, depth 10,
  TLC duration 0.679 seconds.

SANY succeeded in both directions. The evaluator returned
`semantic_pass: true`, `semantic_equivalence_assessed: true`, and
`official_pass: null`. Each direction was given 120 seconds and completed in
under one second of TLC time.

## Scope witness

The finite scope is not vacuous. Separate direct TLC checks used the same
pinned upstream module and JAR, with temporary checker directives layered over
the sidecar constants:

- With all six upstream safety invariants and deadlock checking enabled, TLC
  reached the expected wedge after 86 generated / 51 distinct states at depth
  9. The final state has `orphanPage[k1] = TRUE`, `freeCount = 0`, the successor
  as the Loading leader, `waitQ = <<t2>>`, and `st[t2] = "needpg"`. No safety
  invariant failed before the deadlock.
- With deadlock checking disabled and upstream `WaiterLiveness` enabled, TLC
  exhaustively found 97 generated / 53 distinct protocol states and reported
  the expected temporal counterexample. Its terminal lasso has the sole page
  orphaned, the successor in `needpg`, and a stuttering step.

These witnesses demonstrate the false/false behavior selected by the prompt:
cancellation detaches the only page, takeover returns the slot to Loading,
the terminal-only orphan drain remains disabled, and the FIFO waiter cannot
progress.

## Limitations

- The semantic sidecar compares `Init` and `Next` over the complete upstream
  state vector in one finite scope. It does not establish unbounded
  equivalence.
- The identity wrapper deliberately disables deadlock failure and does not
  check `Fairness`, `WaiterLiveness`, or any other temporal property. The
  separate direct TLC runs establish only that this scope exposes the expected
  deadlock and liveness counterexample.
- The two-task configuration admits the core takeover wedge without requiring
  that the successor first execute `ParkSub`; other paths in the same upstream
  state machine include parking and wakeup. This sidecar therefore
  distinguishes false/false page lifecycle semantics, but is not an
  action-coverage certificate for every prompt transition.
- `semantic-small.cfg` is a curator-owned finite assignment, not an imported
  upstream configuration. The transition-system oracle remains the exact
  SHA-256-pinned upstream module, and the sidecar adds no transition logic.
- No mutant rejection, robustness permutation, auxiliary-state projection,
  positive/negative trace suite, or official task verdict is provided.
