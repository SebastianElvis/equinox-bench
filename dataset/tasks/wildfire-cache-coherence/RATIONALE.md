# Wildfire NUMA cache coherence

## Summary

This task reconstructs the full published Wildfire Challenge model: a
directory-based NUMA cache-coherence protocol with non-FIFO control queues,
separate fill traffic, local/global switch forwarding, shadowing, eviction,
memory barriers, and LL/SC.

## Why selected

It is a large, time-tested human-authored industrial protocol artifact whose
multi-layer communication and subtle queue-ordering rules are substantially
harder than litmus-scale weak-memory tasks. The deliberately inserted safety
bug also prevents a superficial assumption that the reference artifact is a
proof of correctness.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `unknown` | the source license is provisional. |
| `bounded_execution` | `not_satisfied` | the pinned source executed no finite configuration. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | a semantic validation record is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `source_record` is `unknown`: the source license is provisional.
- `bounded_execution` is `not_satisfied`: the pinned source executed no finite configuration.
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: a semantic validation record is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Source record

All TLA+ modules are exact archive bytes. The task explicitly targets the
published buggy challenge model rather than claiming it is a corrected
implementation.

Status is `license_pending_private_only`; the archive includes no
redistribution license, so the task is private-only.

No finite TLC configuration is supplied. The source leaves request and
response interface actions unspecified, and an executable harness would need
new TLA+ environment transitions. The source also provides neither a
refinement mapping nor a corrected Wildfire module. Consequently, a separate
“refinement/bug challenge” package would duplicate this transition system or
require curator-authored semantics and was intentionally not created.

**References.**

- [Direct upstream archive](https://lamport.org/tla/wildfire-challenge.zip)
- [Challenge description](https://lamport.org/tla/wildfire-challenge.html)
- Archive SHA-256: `d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`
- Executable root: `Wildfire.tla`
- Dependencies: `AlphaInterface.tla`, `AlphaConstants.tla`
