# Gold-probe bounded semantic promotions

Date: 2026-07-21

## Scope

Three passing tasks from the committed smallest-source automatic gold probe
have been promoted to permanent bounded semantic sidecars:

- `kayadb-wal-crash-recovery`;
- `btree-key-value-store-core`; and
- `asyncio-lock-cancel-holder-bug`.

Each `semantic-contract.yaml` is a direct transcription of the complete
top-level constants and variables recorded by the committed contract
scaffolding audit. Each `semantic-small.cfg` is byte-for-byte equal, after
trailing whitespace normalization, to the committed probe's extraction of the
first imported configuration's `CONSTANT(S)` block. No protocol transition,
guard, helper, source module, or prompt was changed.

## Imported scopes and evidence

### KayaDB WAL crash recovery

The oracle is `WalCrash` at source SHA-256
`b3756e867b132aaaa6665a4a98580bda885b7912b62574c66416a15b4e30c2e0`.
The finite scope is `MaxRecords = 4`. The header-only gold probe produced:

- oracle behavior in candidate: 66 generated / 30 distinct states, depth 7,
  0.729 seconds;
- candidate behavior in oracle: 66 generated / 30 distinct states, depth 7,
  0.670 seconds.

The contract covers all five declared variables: `acked`, `log`, `phase`,
`recovered`, and `stableLen`.

### B-tree key-value store

The oracle is `kvstore` at source SHA-256
`c1131a8591f91c110f2a739dc91d20564542ac6f201d5b76be581e485cfbb376`.
The imported finite scope uses keys `{"A", "B", "C"}`, values `{X, Y, Z}`,
`NIL = NIL`, and `MISSING = "missing"`. The header-only gold probe produced:

- oracle behavior in candidate: 31,226 generated / 2,641 distinct states,
  depth 9, 0.774 seconds;
- candidate behavior in oracle: 31,226 generated / 2,641 distinct states,
  depth 9, 0.786 seconds.

The contract covers all five declared variables: `args`, `dict`, `op`, `ret`,
and `state`.

### asyncio canceled-holder lock bug

The oracle is `step1` at source SHA-256
`ff5967ff0c9f483b439602c3a1926443aea73c5b98da0f0600165e3d0e15a999`.
The imported finite scope uses three tasks and the imported model values for
lock and task states. The header-only gold probe produced:

- oracle behavior in candidate: 1,586 generated / 295 distinct states, depth
  8, 0.687 seconds;
- candidate behavior in oracle: 1,586 generated / 295 distinct states, depth
  8, 0.680 seconds.

The contract covers all three declared variables: `lockState`, `taskStates`,
and `waiters`.

## Interpretation and limitations

All six diagnostic directions passed in the committed network-disabled Docker
probe using the pinned TLA+ Tools 1.7.4 JAR. Every candidate was the exact
imported root with only its module name changed to `Solution`. The report
preserves `official_pass: null`; these promotions do not turn diagnostic
identity evidence into an official benchmark score.

The sidecars compare `Init` and `Next` over one finite imported scope and the
complete declared state vector. They do not:

- establish unbounded equivalence;
- score candidate-authored invariants, temporal properties, or fairness;
- provide negative traces, mutants, robustness scopes, or auxiliary-state
  projection; or
- prove that the natural-language prompt is behaviorally complete.

The B-tree sidecar intentionally retains comments that occur inside the
imported configuration's extracted constant block. They have no TLC semantics
but preserve exact parity with the committed automatic probe.
