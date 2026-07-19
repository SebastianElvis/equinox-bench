# Machine audit log

## Scope correction history

The first draft stored only `abstractMap`; it could not check that a completed
range matched the version at `queryTS`. The audited oracle adds the bounded
observable `mapHistory` and requires `FinishRange` to equal the captured
version. Removal of an unstamped insertion is disallowed, and a prior target
whose reused incarnation has no timestamp requests rollback instead of causing
an ill-typed comparison.

An exploratory three-begun-operation scope passed with four TLC workers
(`1,856,769` distinct small states), but the official Docker evaluator uses one
TLC worker. Repeating that graph across mandatory gates exceeded the wrapper's
900-second total timeout during trace replay. No gate result was retained from
that timed-out run.

The frozen public scope bounds `started <= 2`. This is sufficient to exercise
all 19 required actions and all 44 retained witnesses, including remove plus
range, prior traversal, retirement, address reuse, failed validation, and
rollback. Every official execution check exhausts the exact corresponding
public constants and the exact candidate `StateConstraint`; there is no hidden
narrowing:

| Configuration | Distinct states | Generated states | Docker time |
|---|---:|---:|---:|
| small | 90,425 | 433,309 | 9.392 s |
| medium | 90,425 | 435,477 | 7.254 s |
| edge | 2,583 | 5,137 | 1.008 s |

The edge scope is deliberately singleton-process with two values and three
epochs. The medium scope renames every identity and extends the timestamp
bound. Both are declared public configurations.

## Frozen golden result

- Result: all ten mandatory gates pass.
- Task digest: `sha256:d7cedb259d2e738bf0048240ff339ca9790c81cd92f1f90a7bcffa0bfb0a7ea4`
- Submission digest: `sha256:92a1de2a249bdb028f3c22192f0aade1a4e62e48f5208b6d35e5daf1d4806418`
- Aggregate distinct states across independent checks: 735,650.
- Required-action reachability: 19/19 dedicated predicates plus nonzero
  exhaustive action coverage for all 19 actions.
- Trace replay: 24/24 positive and 20/20 negative.
- Evaluator API audit: valid; hidden modules depend only on the declared API.
- Sandbox: read-only input mounts, writable temporary workspace, network
  disabled.

The above digest precedes final evidence normalization. A final post-mutant,
post-audit Docker score must be retained after the task package is frozen.

## Mutant audit

Fourteen concrete, executable, non-equivalent mutants were scored in the same
networkless evaluator. All fourteen fail at least one mandatory gate, for a
retained kill rate of 100%. The normalized audit records both the single
evaluated pre-normalization task digest and the final post-normalization task
digest; see `curation/mutants/scored-003/audit.json`.

The retained errors cover logical-presence and timestamp guards, successor-copy
history, removed-key linearization, missing helping, map-version propagation,
insertion prior history, stale timestamps, collection of newer nodes, prior
reuse validation, birth assignment, incarnation clearing, rollback clearing,
and early range completion.

## Liveness exclusion

The benchmark defines `Liveness == TRUE` and makes no completion claim.
Section 3.3 of the source paper permits repeated range rollback after reuse;
the source rationale and fact sheet preserve that limitation. The liveness gate
checks only this explicit safety-only contract.
