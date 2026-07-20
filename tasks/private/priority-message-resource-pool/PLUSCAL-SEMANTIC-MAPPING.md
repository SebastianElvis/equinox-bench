# Priority resource-pool PlusCal semantic mapping

Status: translated and executable-refrozen with the pinned TLA+ 1.7.4
toolchain. Direct TLA+ and genuine PlusCal pass the same ten evaluator gates
locally and in the pinned networkless Java 21 container.

The algorithm declares exactly the six observable variables and retains the
exact public `Message` alias. Tagged process identifiers are auxiliary and
keep the process sets disjoint.

## Public action mapping

| Required API | PlusCal source |
|---|---|
| `Request(client, resources)` | `Requester(<<"request", client, resources>>)` |
| `RReq(message)` | Weakly fair `RequestReceiver(<<"receive-request", message>>)` |
| `Schedule` | Weakly fair singleton `Scheduler` |
| `Allocate(client, resources)` | `AllocationCandidate(<<"allocate", client, resources>>)` |
| `RAlloc(message)` | Weakly fair `AllocationReceiver(<<"receive-allocation", message>>)` |
| `Return(client, resources)` | `ReturnCandidate(<<"return", client, resources>>)` |
| `RRet(message)` | Weakly fair `ReturnReceiver(<<"receive-return", message>>)` |

Every public wrapper delegates to a generated process action; it is not a
renamed copy of the direct TLA+ oracle. Each process body implements the
corresponding transition from the structured prompt.

## Fairness mapping

The public allocation and return actions must permit arbitrary nonempty
subsets without imposing fairness on every subset. Two additional process
families encode the weaker aggregate obligations:

- `FairAllocator(<<"allocate-fair", c>>)` nondeterministically chooses any
  currently eligible allocation subset for client `c`. Per-process weak
  fairness therefore matches weak fairness of the disjunction of `c`'s
  possible `Allocate` steps.
- `FairReturner(<<"return-fair", c>>)` is enabled only when `wanted[c]` is
  empty and `owned[c]` is nonempty, and returns the entire owned set. Its weak
  fairness matches `WF_vars(wanted[c] = {} /\ Return(c, owned[c]))`.

These fair helper actions duplicate projected `Allocate` and `Return`
transitions; they introduce no new observable behavior. Reception processes
are indexed by every value in `Message`, matching per-message fairness.
`Scheduler` is weakly fair. `Requester`, `AllocationCandidate`, and
`ReturnCandidate` are deliberately not fair.

## Executable-refreeze evidence

- The pinned translator emitted a source-checksummed translation without a
  program counter or local variables; the six observables are the complete
  translated state tuple.
- SANY, the submission validator, and the evaluator-API audit pass.
- Direct and PlusCal exhaustive state counts match for all public scopes:
  965 small, 17,701 medium, and 49 edge states.
- Both bounded refinement directions pass, establishing equality of the
  projected initial states and reachable transition systems in the small
  scope.
- All 40 traces have identical direct/PlusCal replay records: 20 intended
  traces are admitted and 20 near misses are rejected.
- All 12 retained semantic mutants are killed, and all eight fairness cases
  return their expected verdict.
- Both submissions pass all ten evaluator gates locally and in the pinned
  network-disabled Java 21 container.

The generated `Spec` has per-message weak fairness for all three receive
families, aggregate per-client allocation fairness, conditional full-return
fairness, and schedule fairness. It intentionally has no request fairness or
per-subset allocation/return fairness.
