# two-phase-commit-with-backup-manager source audit

## Classification and rights

This is an **audited artifact-backed task** based on the official,
MIT-licensed TLA+ Examples
[`2PCwithBTM.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit/2PCwithBTM.tla)
at immutable commit `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`.
The upstream
[`LICENSE.md`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
records the MIT license.

## Source-to-task mapping

| Upstream mechanism | Benchmark realization |
|---|---|
| `rmState` working/prepared/committed/aborted/failed | `workerState` ready/certified/finalized/cancelled/unavailable |
| `tmState` init/commit/abort/hidden | `managerState` open/finalize/cancel/obscured |
| resource-manager prepare/decide/fail alternatives | worker evidence, application, and bounded stop actions |
| primary `canCommit` / `canAbort` guards | unanimous certification / negative-or-failure evidence |
| primary failure after its recorded decision | one `Obscure` action guarded by hidden auxiliary state |
| backup commit evidence | all certified or at least one finalized |
| backup abort evidence | cancellation/unavailability and no finalized worker |
| fair RM/TM/BTM processes | weak fairness for worker and manager progress |

## Audit observations

The prompt accurately preserves the artifact's asymmetric recovery rule:
partial application is positive commit evidence, while any finalized worker
blocks cancellation. At most one worker can become unavailable. The benchmark
does not claim channels, recovery, Byzantine faults, logging, or a general
database transaction model.

The newly authored prompt contains no TLA+ or PlusCal fragments. Its public
names are neutralized, while the private fact sheet retains the exact pinned
reference. Direct TLA+ and genuine PlusCal have both passed the pinned
networkless Docker evaluator. Remaining release work is human blind
reconstruction, lexical leakage review, adjudication, and signoff.
