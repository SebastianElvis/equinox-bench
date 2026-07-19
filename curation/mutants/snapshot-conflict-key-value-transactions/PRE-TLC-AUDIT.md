# Pre-TLC audit: snapshot-conflict-key-value-transactions

## Status

This milestone is a static curation audit only. No Java, SANY, PlusCal
translation, TLC, evaluator API, Docker, or agent evaluation was run.

## Exact observable contract

The manifest and prompt now publish the artifact-backed oracle's exact aliases:

```tla
DBValue == Tx \cup {NoValue}
StoreType == [Key -> DBValue]
Phase == {"ready", "reading", "updating", "checking", "done"}
Outcome == {"none", "committed", "aborted"}
ReadMap == [Key -> SUBSET DBValue]
```

Observable store images, phases, outcomes, and read maps now refer to these
aliases. This closes the previous undefined public atoms for the unquoted
phase and outcome labels. The manifest also now matches the prompt and oracle
assumptions by declaring both `Tx` and `Key` finite and nonempty.

## Candidate property diagnostics

Candidate-authored `Liveness` was already exercised under candidate `Spec`,
and the check plan separately tests the required fairness and three controlled
fair/unfair variants. Candidate-authored `Safety`, however, was only included
inside the compound hidden invariant. A new small exhaustive diagnostic checks
`Safety` directly under candidate `Init` and `Next`; hidden lifecycle and
snapshot-isolation safety remain authoritative.

## Frozen source evidence

The golden submission directory digest is
`sha256:cdef1953db34e10fbba75d89493b4384e18196fd9c667983df11072ff236828b`,
which the check manifest now pins.

The frozen evidence inventory is:

- 21 positive and 22 negative traces;
- 12 retained semantic mutants;
- 5 fairness/lasso cases; and
- 22 pre-existing checks, plus the new candidate-safety diagnostic.

Before this edit, source evidence hashes were:

- `traces.yaml`: `939e9a32763e582e2db74b4bfc05e4c3b57784ff5fb7a686558ad25671d3c7d5`;
- `mutants.yaml`: `b009b3846f679ee5b15a8424e8bf2f09ea39dcf26dacca282ba625443a7d25d7`;
- `fairness-lassos.yaml`: `f6fafe672cea0cc88107e00900d33b4a5a28f04cf0090f8075be39d26863456e`;
- `RATIONALE.md`: `a82ddbc71b9f47831de7e2064af7069336bbd9d21003da152ea437487077651b`;
- curation fact sheet:
  `e0e8c7af747743d32805ada8b097810223fb927721486fa223fe110b73a54af8`.

The rationale retains its PODC paper, DOI, proceedings, pinned artifact-module,
PlusCal-module, client-centric-module, and license links. Its why-selected
section continues to explain the snapshot-versus-current-state, missed-write,
write-skew, partial-publish, and no-invented-network discriminators.

## Post-release execution plan

When toolchain execution is released:

1. Run task validation and contract lint, then SANY-check every task, wrapper,
   and golden module.
2. Run the golden submission directly with one TLC worker before evaluator-API
   or parallel execution.
3. Re-run all 43 trace witnesses and all 12 retained mutants.
4. Verify that `Safety == FALSE` fails the new candidate diagnostic while the
   hidden isolation checks remain independently meaningful.
5. Re-run candidate liveness, required fairness, and all five recorded
   fairness/lasso cases.
6. Audit a genuine translated PlusCal submission against the exact five-action
   observable API; if translation changes action boundaries, record that as a
   blocker rather than labeling a direct-TLA+ model as PlusCal.
