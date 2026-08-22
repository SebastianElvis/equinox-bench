# Multi-producer multicast sequence ring

## Summary

Multiple producers claim global sequence numbers and publish into a bounded
ring, while every consumer reads the same sequence stream in order. Slot
access is split into begin/end actions and wrap rounds are marked by parity.

## Why selected

This concurrent-data-structure task combines nonblocking-style sequencing,
bounded-buffer backpressure, slot reuse, out-of-order producer completion, and
multicast consumers. It is compact enough for exhaustive TLC scopes but has
many realistic implementations that satisfy basic type and race checks while
getting ordering wrong.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

Claims are globally unique; publication may be out of claim order; consumers
cannot pass a publication gap; slot reuse waits for the slowest consumer;
readers and writers never overlap; parity distinguishes wrap rounds; and
cursor alignment changes during a split read. Hidden traces isolate these
requirements.

**Scope and assumptions.**

These configurations define machine-checking scopes. They do not change the protocol behavior.

- `small`: `task-input/configurations/small.cfg` with a 120-second timeout and a 500000-state limit.
- `medium`: `task-input/configurations/medium.cfg` with a 600-second timeout and a 2000000-state limit.
- `edge`: `task-input/configurations/edge.cfg` with a 120-second timeout and a 100000-state limit.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | the bounded execution record does not match the current package records. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The task is adapted from the MIT-licensed Disruptor-style sequence-ring model
in the official TLA+ Examples dataset. The observable API, structured prose,
bounded source module, trace basis, liveness cases, and mutant suite are benchmark
curation.

**References.**

- [Official TLA+ Disruptor module](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor)
