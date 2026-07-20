# Release/acquire sequence ring refreeze

Status: complete.

The task is frozen at
`sha256:1b9d3bee0182f6b3b7ac1a85a02451f3b511774b4ed651c8710169e4defa1a37`.
All 40 traces replay, all 12 retained semantic mutants are directly
distinguished without timeout-only kills, all five fairness cases behave as
declared, the evaluator API is independent of candidate helpers, and both
direct TLA+ and genuine translated PlusCal pass all ten gates locally and in
the pinned networkless evaluator image.

During refreeze, the missing-`EndRead` fairness case revealed that consumer
operation completion needed to be explicit in the liveness property. Four
initial mutant edits were also rejected as behaviorally redundant or
misapplied and replaced with reachable wrong-release, wrong-cell, and
claim-only-acquire behaviors before the final 12/12 sweep.
