# Selection rationale: Byzantine Paxos vote proof

## Summary

This is the bounded vote-level model from the TLA+ Examples Byzantine Paxos
module. It records votes and highest ballots for three acceptors and checks
the safety conditions needed for consensus refinement.

## Why selected

The model gives the benchmark an exact source task about concurrent ballots,
quorum intersection, recursive vote safety, and refinement. The source
configuration checks four non-type invariants plus refinement, and its state
space is small enough for repeated diagnostics. We count it as a behavior
variant in the existing Byzantine Paxos lineage, not as an independent
lineage.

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
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
<!-- tlacurator:gaps:end -->

## Source record

- [Model and proof](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/VoteProof.tla)
- [Finite TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/VoteProof.cfg)
- [Source documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/README.md)
- [TLA+ Examples MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
- [TLAPM BSD-2-Clause license](https://github.com/tlaplus/tlapm/blob/fd3988fc4e930565e0fa118158055448673dbcd2/LICENSE)
- [CommunityModules MIT license](https://github.com/tlaplus/CommunityModules/blob/a20cc8eb2ee6e7140848ca511040cf283e9d7256/LICENSE)

Every imported file is byte-identical to the file at its recorded commit.
The `behavior_validation` property remains `unknown`.

**References.**

- [Pinned source repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
- [Source license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
