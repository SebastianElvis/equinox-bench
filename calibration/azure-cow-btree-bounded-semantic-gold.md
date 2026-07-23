# Azure CoW B+tree bounded semantic gold check

Date: 2026-07-21

## Gold comparison

The bounded bidirectional semantic evaluator was run in the network-disabled
`tla-agent-bench:semantic-current` image with the pinned TLA+ Tools 1.7.4 JAR:

`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`.

The candidate was the pinned Azure `CowBtreeCrash.tla` oracle with only its
module header changed from `CowBtreeCrash` to `Solution`. No transition,
guard, helper, record definition, invariant, or recovery rule was changed.

The curator-owned `semantic-small.cfg` supplies only finite constant values:
one key, one data value, two metadata addresses, one leaf address, and one
transaction. Both exhaustive identity-refinement directions completed:

- oracle behavior in candidate: 56 generated / 20 distinct states, depth 4,
  TLC duration 0.654 seconds;
- candidate behavior in oracle: 56 generated / 20 distinct states, depth 4,
  TLC duration 0.653 seconds.

SANY succeeded in both directions. Each direction had a 120-second limit and
completed in under one second of TLC time. The evaluator returned
`semantic_pass: true`, `semantic_equivalence_assessed: true`, and
`official_pass: null`.

## Scope evidence

The scope was separately exhausted against the exact pinned upstream module
with `NeverReturnsWrongBytes`, `StateConstraint`, deadlock checking disabled,
and TLC action coverage enabled. It completed with 36 generated / 20 distinct
states at depth 4 and no error.

Every source action was exercised. TLC reported one `Fault` transition,
six `FlushOne` transitions, 21 `Crash` transitions, four `Recover`
transitions, and three `Rebuild` transitions. In particular, one issued
transaction creates both an in-flight leaf and metadata write; the crash
adversary explores clean, torn, and dropped outcomes. Clean valid metadata
makes `Recover` reachable, while loss or tearing of metadata with a valid leaf
makes `Rebuild` reachable.

## Limitations

- This is finite identity checking over the complete five-variable upstream
  state vector. It does not establish unbounded equivalence.
- `MaxTxn = 1` is the smallest scope that reaches fault, crash, dual-meta
  recovery, and leaf rebuild. It does not exercise a second metadata-slot
  toggle, selection between different valid metadata transaction numbers, or
  fallback from a newer transaction to an older durable version.
- The semantic wrapper compares `Init` and `Next`; it does not directly
  compare `ReadResult` or check `NeverReturnsWrongBytes`. The separate
  source-only scope run checks that upstream invariant, but candidate property
  quality and hidden safety remain separate gates.
- The source imposes no fairness. This sidecar adds no temporal or liveness
  claim.
- `semantic-small.cfg` is curator-owned finite metadata, not an imported
  upstream configuration. The transition-system oracle remains the exact
  SHA-256-pinned upstream module, and no wrapper adds protocol transitions.
- No auxiliary-state projection, traces, mutants, robustness scope, or
  official benchmark verdict is included.
