# Alpha load/store weak-memory scope

## Summary

This task isolates reads and masked writes from the source Alpha axiomatic
memory model. It exercises per-location order, reads-from selection, masked
updates, and different-address reordering without barriers or LL/SC.

## Why selected

It is the smallest operationally meaningful scope in the archive and provides
an anchor for distinguishing ordinary weak-memory reasoning from the added
barrier and reservation behavior of the other Alpha tasks.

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

All imported TLA+ files are byte-identical to the archive. The operation
restriction is stated only in the natural-language environment contract; no
transition system was authored or rewritten.

The archive has no explicit redistribution license. Status:
`license_pending_private_only`. The label is a project handling
restriction, not a grant of rights; release eligibility remains blocked.

No finite TLC configuration is included. The source interface deliberately
leaves the action-valued environment constants unspecified; binding them
requires a TLA+ environment module, which would add transition behavior and
is outside this byte-preserving import.

**References.**

- [Direct source archive](https://lamport.org/tla/wildfire-challenge.zip)
- [Challenge description](https://lamport.org/tla/wildfire-challenge.html)
- Archive SHA-256: `d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`
- Executable root in the archive: `InnerAlpha.tla`
- Dependencies in the archive: `AlphaInterface.tla`, `AlphaConstants.tla`
