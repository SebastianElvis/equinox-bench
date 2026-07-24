# SafeAtomic atomic visibility

## Summary

This task models an atomic file replacement. A writer may create a partial
temporary file, finish that file, and replace the target. A reader observes
the target. A crash removes unfinished temporary data without changing the
committed target.

## Why selected

This is a small persistent-concurrency anchor. It tests whether an agent can
separate temporary state from committed state and preserve atomic visibility
across reads and crashes. The upstream project supplies a complete TLA+ model,
an exact finite TLC configuration, three checked invariants, documentation,
and an MIT license. Its semantics are different from the checksum-sidecar
task: this task is about atomic replacement, not integrity verification.

No transition, property, or finite bound was added for this benchmark package.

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
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The package copies `SafeAtomicSmoke.tla`, `SafeAtomicSmoke.cfg`, the formal
README, and the license byte-for-byte. Their hashes are recorded in
`task.yaml`.

**References.**

- [Pinned repository](https://github.com/deepcausa/safeatomic/tree/4905a74334eb7fd0c93e292866d754047718f010)
- [TLA+ model](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicSmoke.tla)
- [TLC configuration](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicSmoke.cfg)
- [Formal-model documentation](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/README.md)
- [MIT license](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/LICENSE)
