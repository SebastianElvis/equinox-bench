# CCF Raft Model Checking

## Summary

This package imports Microsoft CCF's exhaustive model-checking wrapper for its production Raft specification. The model covers pre-voting, signatures, rollback, node retirement, and configuration changes in addition to ordinary Raft replication.

## Why selected

It contributes a production-maintained consensus artifact whose state and transition structure is much richer than textbook Raft. Its implementation-specific membership states and signing rules are useful contamination-resistant details for a hard NL-to-TLA+ task.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement `interface.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `not_satisfied` | the recorded bounded execution did not pass. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The protocol module explicitly states CC BY 4.0 and attributes the Raft-derived work; the package preserves that header and the repository's Apache-2.0 license file. Community and TLA+ standard-module dependencies are separately pinned with their licenses. SANY succeeds under TLA+ Tools 1.7.4. The benchmark supplies a bounded semantic sidecar rather than relying on the upstream configuration's newer `POSTCONDITION` directive. The package is executable and has a bounded semantic contract, but the reconstruction prompt is not yet claimed to be semantically complete: its large action surface still requires a separate guard-and-effect audit and bidirectional gold validation.

**References.**

- [Immutable upstream model-checking root](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/MCccfraft.tla)
- [Immutable upstream protocol module](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/ccfraft.tla)
- [Immutable upstream configuration](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/MCccfraft.cfg)
- [CCF consensus-verification paper and NSDI 2025 presentation](https://www.usenix.org/conference/nsdi25/presentation/howard)
- [Pinned upstream repository](https://github.com/microsoft/CCF/tree/ded6766afb0dbe0604f70a1e67c5ac29a158a162)
