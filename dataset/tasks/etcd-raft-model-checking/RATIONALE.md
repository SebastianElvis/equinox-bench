# etcd Raft model checking

## Summary

The etcd project's bounded Raft model-checking wrapper, including requests,
term limits, bootstrap configuration, and reconfiguration.

## Why selected

It directly reflects a maintained production Raft implementation and includes
multiple upstream checking configurations.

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
| `bounded_execution` | `not_satisfied` | the recorded bounded execution did not pass. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The importer copied both repositories byte-for-byte and SANY succeeds. TLC
reaches an evaluation error inside the pinned `BagsExt` implementation under
the primary configuration, so the package remains `imported` pending a
compatibility audit.

**References.**

- [Executable root](https://github.com/etcd-io/raft/blob/26647d57a34382bc60457ad508cea835ed9b52da/tla/MCetcdraft.tla)
- [Protocol module](https://github.com/etcd-io/raft/blob/26647d57a34382bc60457ad508cea835ed9b52da/tla/etcdraft.tla)
- [Primary TLC configuration](https://github.com/etcd-io/raft/blob/26647d57a34382bc60457ad508cea835ed9b52da/tla/MCetcdraft.cfg)
- [Pinned repository](https://github.com/etcd-io/raft/tree/26647d57a34382bc60457ad508cea835ed9b52da)
- [Pinned CommunityModules sources](https://github.com/tlaplus/CommunityModules/tree/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/modules)
- [Primary Apache-2.0 license](https://github.com/etcd-io/raft/blob/26647d57a34382bc60457ad508cea835ed9b52da/LICENSE)
- [CommunityModules MIT license](https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/LICENSE)

The external closure is exactly `BagsExt`, `FiniteSetsExt`, `Folds`,
`Functions`, and `SequencesExt`; their source paths and hashes are recorded in
the manifest.
