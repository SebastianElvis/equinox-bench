# Full Alpha weak-memory model

## Summary

This is the complete operational scope of the archive's Alpha memory model:
ordinary loads and stores, barriers, and LL/SC, all governed by the same
partial-order and value axioms.

## Why selected

It composes every mechanism isolated by the three narrower tasks. The
interaction among barriers, source order, masked writes, response order, and
LL/SC interference makes it the hardest Alpha reconstruction task.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `unknown` | the source license is provisional. |
| `bounded_execution` | `unknown` | the bounded execution record does not match the current package records. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `source_record` is `unknown`: the source license is provisional.
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

All TLA+ files are exact archive bytes, and no replacement transition system
or behavior wrapper has been introduced.

Status is `license_pending_private_only`; the archive provides no
explicit redistribution license, so release remains blocked.

No finite TLC configuration is present because a runnable environment must
define the action-valued request and response interface constants. Doing so
would require new TLA+ transition behavior and is intentionally deferred.

**References.**

- [Direct source archive](https://lamport.org/tla/wildfire-challenge.zip)
- [Challenge description](https://lamport.org/tla/wildfire-challenge.html)
- Archive SHA-256: `d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`
- Executable root: `InnerAlpha.tla`
- Dependencies: `AlphaInterface.tla`, `AlphaConstants.tla`
