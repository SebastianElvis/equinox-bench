# Paxos Commit Protocol

## Summary

The upstream Paxos Commit specification from the Consensus on Transaction Commit artifact family.

## Why selected

It combines per-resource-manager consensus instances into non-blocking transaction commitment and is a substantially richer counterpart to Two-Phase Commit.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | a bounded source execution is not recorded. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: a bounded source execution is not recorded.
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The repository's existing breadth importer copied the executable root, its
locally resolved TLA+ dependency closure, all selected upstream TLC
configurations, the cited upstream documentation, and the MIT license
byte-for-byte. `task.yaml` records the immutable commit and SHA-256
digest of every copied file.

The structured prompt is a faithful prose paraphrase of the safety
abstraction, message schema, initialization, leader, acceptor, resource-
manager, and decision actions documented in the immutable upstream
`PaxosCommit.tla` comments. It contains no copied TLA+ expressions; only the
separately declared observable API preserves exact names.

Package status: `prompt_ready`. The source commentary is sufficiently
operational to reconstruct each phase and its quorum guards without consulting
the executable expressions.

**References.**

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit/PaxosCommit.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit/README)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
