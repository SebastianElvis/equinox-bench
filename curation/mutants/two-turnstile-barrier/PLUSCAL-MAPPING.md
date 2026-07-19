# Two-turnstile barrier PlusCal semantic mapping

## Status

The package at
`examples/submissions/two-turnstile-barrier/pluscal/` is a genuinely authored
and translated PlusCal model, not a direct-TLA+ module relabelled as PlusCal.
The pinned PlusCal translator generated its translation block from the source
algorithm. SANY accepts the result, and the pinned networkless evaluator gives
the direct and PlusCal packages identical all-pass verdicts.

## Observable state and aliases

The seven PlusCal variables map one-to-one to the observable variables:
`phase`, `lockOwner`, `count`, `entryPermits`, `exitPermits`, `arrivals`, and
`completed`. No auxiliary PlusCal variable is declared. The closed aliases
`Phase`, `MaybeThread`, `ParticipantCount`, and `Round` reproduce the task
manifest definitions, with `N == Cardinality(Thread)`.

## Exact action mapping

Each required action is represented by a separate single-label, continuously
looping process over a tagged copy of `Thread`. The ten tagged process sets
are disjoint, avoiding PlusCal process-identifier collisions. A thin public
wrapper converts the required `thread` parameter to the corresponding tagged
process identifier. The intended translation is therefore:

| Required wrapper | PlusCal process | Tagged identifier | Atomic semantic step |
|---|---|---|---|
| `AcquireArrival(thread)` | `ArrivalAcquirer` | `<<"acquire-arrival", thread>>` | Acquire the free accounting lock and move `thread` from `outside` to `arrivalCS`. |
| `RecordArrival(thread)` | `ArrivalRecorder` | `<<"record-arrival", thread>>` | Increment `count` and `arrivals[thread]`, then enter `arrivalCounted`. |
| `OpenEntry(thread)` | `EntryOpener` | `<<"open-entry", thread>>` | Create exactly `N` entry permits and enter `arrivalOpen`. |
| `ReleaseArrival(thread)` | `ArrivalReleaser` | `<<"release-arrival", thread>>` | Release the lock after a non-last arrival or after opening entry, then enter `entryWait`. |
| `PassEntry(thread)` | `EntryPasser` | `<<"pass-entry", thread>>` | Consume one entry permit and enter `inside`. |
| `AcquireDeparture(thread)` | `DepartureAcquirer` | `<<"acquire-departure", thread>>` | Acquire the free accounting lock and enter `departureCS`. |
| `RecordDeparture(thread)` | `DepartureRecorder` | `<<"record-departure", thread>>` | Decrement `count` and enter `departureCounted`. |
| `OpenExit(thread)` | `ExitOpener` | `<<"open-exit", thread>>` | Create exactly `N` exit permits and enter `departureOpen`. |
| `ReleaseDeparture(thread)` | `DepartureReleaser` | `<<"release-departure", thread>>` | Release the lock after a non-last departure or after opening exit, then enter `exitWait`. |
| `PassExit(thread)` | `ExitPasser` | `<<"pass-exit", thread>>` | Consume one exit permit, increment `completed[thread]`, and return to `outside`. |

All assignments within a process loop body occur under one label, so each
body is intended to translate as one atomic TLA+ action. Each wrapper is a
domain guard conjoined with exactly one generated process action; it neither
combines actions nor changes an action boundary.

`ArrivalAcquirer` and `DepartureAcquirer` are declared `fair+`, which should
translate to strong fairness for every thread instance. The other eight
processes are declared `fair`, which should translate to weak fairness for
every thread instance.

## Verification

The verification run used evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with eight TLC workers, no network, a read-only root filesystem, and the
curator evidence enabled.

- The generated module has exactly the seven observable state variables and
  no generated `pc`: each loop has one label and therefore one atomic action.
- Generated `Next` has ten existential branches, one for each disjoint tagged
  process family. The ten required public wrappers remain callable.
- Generated `Spec` has strong fairness for both acquisition families and weak
  fairness for the other eight families.
- Both direct and PlusCal packages pass all ten gate families at final task
  digest
  `sha256:35f7522425111dbcfbd495e7a406d465713bf4200565d99681762eceb44bb8e8`.
- Both modes explore the same 43 small, 143 medium, and 21 edge distinct
  states and the same 1,078 aggregate distinct states across all checks.
- Both admit all 20 frozen positive traces, reject all 20 frozen negative
  traces, and pass the task-specific reachability, safety, five liveness, and
  two robustness checks.
- Direct submission digest:
  `sha256:4251dc79ffd335689fde66738944097ead7ed977371509891d81a81e2ed90288`.
- PlusCal submission digest:
  `sha256:9ae9c668d13e334344bb65ee857ff2b3180ef2ac2acc71398e2c90acdc97802a`.

All 12 retained mutants were freshly killed at the common pre-normalization
digest. Controlled false candidate-property submissions still require
scoring before the whole task can be called executably refrozen. This
document therefore closes genuine PlusCal parity and mutant discrimination,
but does not yet promote the task beyond static-ready status.
