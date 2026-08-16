# Ewd840 Json Trace Export

## Summary

The source EWD840 executable variant that exports model-checking traces as JSON.

## Why selected

It preserves the termination detector while adding a real trace-consumption interface, useful for testing whether benchmark tooling handles source instrumentation faithfully.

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
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `not_satisfied` | the pinned source executed no finite configuration. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `unknown` | the observable interface is missing. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the pinned source executed no finite configuration.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the observable interface is missing.
<!-- tlacurator:gaps:end -->

## Source record

The repository's existing breadth importer copied the executable root, its
locally resolved TLA+ dependency closure, all selected source TLC
configurations, the cited source documentation, and the MIT license
byte-for-byte. `hidden-eval-data/manifest.yaml` records the immutable commit and SHA-256
digest of every copied file.

Package status: `imported`. No `task-input/prompt.md` is included because the local
source documentation and metadata have not yet been independently certified as a
complete operational natural-language specification. Promotion to
`prompt_ready` requires prompt curation based on source documentation; the executable TLA+
source module must not be used as hidden prose.

**References.**

- [Immutable source executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd840/EWD840_json.tla)
- [Immutable source documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd840/README.md)
- [Pinned source repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
