# Selection rationale: cactus-rt real-time double buffer

## Summary

The task uses the correct `original` model and its exact checked-in config from
cactus-rt commit `1ac871c818d4698684461e9fdbb6555c59cf549b`. The package also
includes the pinned project documentation, matching implementation header, and
MPL-2.0 license. Standard modules supplied by TLA+ Tools are its only imported
TLA+ dependencies.

## Why selected

This is a compact but nontrivial concurrent-data-structure task. Correctness
depends on the relation among a busy bit, a new-data bit, a slot index, a
compare-and-swap loop, and non-atomic cell copies. The model checks that a
reader never observes torn shared data, never produces a torn local copy, and
never accepts an older value as new. These interacting details give semantic
mutants clear distinguishing behavior without requiring a hand-written
protocol or finite scope.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement `interface.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The unchanged source run is diagnostic only. The task cannot contribute to an
official correctness score until the pinned source is mechanically bound to
the evaluator and an exact-source identity candidate passes both behavioral
directions.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `satisfied` | the semantic contract passed exact bidirectional source identity. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The package pins `https://github.com/cactusdynamics/cactus-rt` at revision `1ac871c818d4698684461e9fdbb6555c59cf549b`. The manifest records imported paths, hashes, and license data.

**References.**

- [Model](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/tla/double_buffer/original/double_buffer.tla)
- [Config](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/tla/double_buffer/original/double_buffer.cfg)
- [Implementation](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/include/cactus_rt/experimental/lockless/spsc/realtime_writable_value.h)
- [Documentation](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/README.md#real-time-safe-inter-thread-communication)
- [License](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/LICENSE)
