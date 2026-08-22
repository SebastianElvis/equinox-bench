# CCF Raft Model Checking

## Summary

This package imports Microsoft CCF's exhaustive model-checking wrapper for its production Raft specification. The model covers pre-voting, signatures, rollback, node retirement, and configuration changes in addition to ordinary Raft replication.

## Why selected

It contributes a production-maintained consensus module whose state and transition structure is much richer than textbook Raft. Its implementation-specific membership states and signing rules are useful contamination-resistant details for a hard NL-to-TLA+ task.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement `task-input/interface.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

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

The protocol module explicitly states CC BY 4.0 and attributes the Raft-derived work; the package preserves that header and the repository's Apache-2.0 license file. Community and TLA+ standard-module dependencies are separately pinned with their licenses. SANY succeeds under TLA+ Tools 1.7.4. The benchmark supplies files that compare bounded behavior rather than relying on the source configuration's newer `POSTCONDITION` directive. The package is executable and has a bounded source adapter, but the reconstruction prompt is not yet claimed to be complete as a behavior description: its large action interface still requires a separate guard-and-effect audit and behavior validation in both directions.

**References.**

- [Immutable source specification-checking root](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/MCccfraft.tla)
- [Immutable source protocol module](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/ccfraft.tla)
- [Immutable source configuration](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/MCccfraft.cfg)
- [CCF consensus-verification paper and NSDI 2025 presentation](https://www.usenix.org/conference/nsdi25/presentation/howard)
- [Pinned source repository](https://github.com/microsoft/CCF/tree/ded6766afb0dbe0604f70a1e67c5ac29a158a162)
