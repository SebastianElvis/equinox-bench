# PlusCal semantic mapping: snapshot-conflict-key-value-transactions

## Status

This is a genuine, hand-authored PlusCal adaptation, not a direct-TLA+ module
relabeled as PlusCal. It was translated, parsed, and scored in the pinned
networkless evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.
The direct and translated PlusCal packages both pass all ten gates at task
digest
`sha256:e681997c42d8430c2c3cebb05b58c9e138d00662d387ab7493bc37e6c2df47a9`.
All 43 trace witnesses were separately replayed successfully. All twelve
retained mutants were rerun at the common pre-audit digest
`sha256:fc0d1e4d9ac9d04fccfd1cac23b17a3a34aa6e6c9d323b342eacfd0406aaeb6b`
and killed, giving a consolidated mutation kill rate of 100%.

The verified PlusCal source digest is
`sha256:2044ff1c44e71d80b32204d5b01f524b00dc544d47482515d84b44d7378a2e2e`;
its all-gates result digest is
`sha256:b3d89b0297c2fd7a1b836f2fb0baa73ceca31502ed54402cebfac90ee74ababe`.
The exact-final direct-TLA+ result digest is
`sha256:873080838ed36a90f0ffa4ad8b2e1aede8ef76c210caeb54fd3b197a42ef770e`,
and the consolidated mutant-audit digest is
`sha256:1667b053f122c61317beb5f45a315b6ef708a2016d650237f771a21810890582`.

## Executable repair

The first translation exposed a real refinement defect. `PCStageWrites`
selected `PCCommit` while its missed-write set was still empty. Another
transaction could then commit an overlapping write and update that missed set,
but the cached control choice still allowed the first transaction to commit.
The bounded oracle-refinement check rejected this behavior after 1,911
distinct states.

The repaired model sends `PCStageWrites` unconditionally to `PCFinish`.
`PCFinish` rechecks the conflict at finish time and atomically chooses its
committed or aborted branch. The public `Commit` and `Abort` wrappers partition
those branches by the primed outcome. This repair preserves the exact five
public actions and passes bounded refinement without weakening any gate.

## Provenance

The adaptation follows the transaction process in the official TLA+ Examples
`KVsnap.tla` artifact pinned at revision
`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`:

- [pinned `KVsnap.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore/KVsnap.tla);
- [pinned KeyValueStore artifact directory](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore);
- [pinned component BSD-2-Clause license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore/LICENSE); and
- local source hash recorded in the task fact sheet:
  `KVsnap.tla = c05c349c4b3f07e06781e2666e73f5ed6c1185d7cc6998c852a6eebd80894582`.

The upstream `START`, `READ`, `UPDATE`, and atomic `COMMIT` lifecycle is
preserved. The benchmark adaptation exposes the upstream failed conflict check
as an explicit terminal `Abort`, matching the benchmark oracle.

## Exact public contract

The PlusCal module declares the same aliases as the benchmark:

```tla
DBValue == Tx \cup {NoValue}
StoreType == [Key -> DBValue]
Phase == {"ready", "reading", "updating", "checking", "done"}
Outcome == {"none", "committed", "aborted"}
ReadMap == [Key -> SUBSET DBValue]
```

Its ten observable variables are `store`, `active`, `phase`, `snapshot`,
`readKeys`, `writeKeys`, `readValues`, `staged`, `missed`, and `outcome`.
The translator may add `pc` as auxiliary state; hidden scoring projects only
the declared observables.

## Action mapping

| Benchmark action | PlusCal label | Upstream operation | Preserved semantics |
|---|---|---|---|
| `Start(t, reads, writes)` | `PCStart` | `START` | Atomically activates `t`, captures the entire current store, chooses nonempty read/write sets, and resets all transaction-local state. The wrapper constrains the label's nondeterministic choices to its public parameters. |
| `ReadSnapshot(t)` | `PCReadSnapshot` | `READ` | Records singleton values from the frozen snapshot on exactly the declared read keys. |
| `StageWrites(t)` | `PCStageWrites` | `UPDATE` | Rebuilds the private image from the frozen snapshot, writes `t` on exactly its write set, and enters checking without deciding the later conflict outcome. |
| `Commit(t)` | committed branch of `PCFinish` | successful `COMMIT` | Rechecks the missed-write conflict at finish time, atomically publishes only declared write keys, removes `t` from `active`, informs every other still-active transaction of the committed write set, and records `"committed"`. The wrapper selects this generated branch by constraining `outcome'[t]`. |
| `Abort(t)` | aborted branch of `PCFinish` | failed `COMMIT` / rollback | Rechecks the missed-write conflict at finish time, removes `t` from `active`, records `"aborted"`, and leaves storage, snapshot, observations, staged state, access sets, and missed sets unchanged. The wrapper selects this generated branch by constraining `outcome'[t]`. |

There is one fair PlusCal process per transaction. Its weak fairness is
intended to translate to weak fairness of the complete four-label internal
transaction step family, whose `PCFinish` branches expose the fifth public
action, matching the benchmark's per-transaction fairness rather than
strengthening fairness separately for every phase.

The process loops from `PCFinish` back to `PCStart`, where the
`phase = "ready"` guard is false after termination. This is intended to avoid
introducing a sixth terminal transition or a generated `Terminating` action.
That expectation must be checked against the pinned translator.

## Executed and remaining checks

Completed:

1. Translated with the evaluator's pinned `pcal.trans -nocfg` invocation and
   retained the generated checksum block.
2. Confirmed the generated module has exactly four `PC*` label actions, with
   the two conflict outcomes remaining atomic branches of `PCFinish`, their
   `Transaction(t)` disjunction, and no enabled terminal action such as
   `Terminating`. Confirmed the five public wrappers partition these four
   internal labels into the exact benchmark action API.
3. Confirmed the public wrappers parse and that `Start(t, reads, writes)`
   constrains the generated existential `with` choices.
4. Inspected the committed branch of generated `PCFinish`; it rechecks
   the conflict and its missed-set update tests
   `active \ {t}`, so the committing transaction is not updated and all other
   still-active transactions are.
5. Inspected the aborted branch of generated `PCFinish`; it rechecks
   the conflict and every observable except `active`, `phase`, and `outcome`
   is unchanged.
6. Confirmed generated `Spec` applies weak fairness to the full
   `Transaction(t)` family for every `t`, not to each phase independently.
7. Ran SANY, all small/medium/edge checks, action coverage, candidate
   properties, five fairness checks, and all ten evaluator gates.
8. Replayed all 43 trace witnesses and confirmed direct/PlusCal all-gate
   parity in the pinned networkless image.

9. Reran all twelve retained mutants at one common task digest, confirmed that
   every mutant failed at least one mandatory gate, and recorded the
   consolidated 100%-kill audit exactly once.
10. Reran ordinary direct-TLA+ and PlusCal goldens after that audit write; both
    pass all ten gates at the exact final task digest.
