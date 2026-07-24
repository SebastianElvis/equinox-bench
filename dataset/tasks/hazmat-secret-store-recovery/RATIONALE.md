# Hazmat secret-store recovery

## Summary

This upstream model describes crash-safe reconciliation of host-owned and
session-local credential copies across recovery, materialization, runtime
refresh, harvest, cleanup, and repeated launches. It includes divergent-copy
archival and two runtime credential sinks.

## Why selected

The state machine has several interacting phases and recovery paths, a
committed TLC configuration, and implementation-facing comments. It tests
whether an NL-to-TLA+ agent can preserve recovery ordering, conflict handling,
and cross-session isolation rather than implementing only a generic crash bit.

Taxonomy caveat: this is application credential recovery, not a
persistent-memory concurrency algorithm. It is a provisional breadth
substitute.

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
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The package pins `https://github.com/dredozubov/hazmat` at revision `34e57a3e5ab3edad462a70b191c5032832c2d206`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned upstream root](https://github.com/dredozubov/hazmat/blob/34e57a3e5ab3edad462a70b191c5032832c2d206/tla/MC_SecretStoreRecovery.tla)
- [Pinned upstream configuration](https://github.com/dredozubov/hazmat/blob/34e57a3e5ab3edad462a70b191c5032832c2d206/tla/MC_SecretStoreRecovery.cfg)
- [Pinned TLA+ documentation](https://github.com/dredozubov/hazmat/blob/34e57a3e5ab3edad462a70b191c5032832c2d206/tla/README.md)
- [Pinned MIT license](https://github.com/dredozubov/hazmat/blob/34e57a3e5ab3edad462a70b191c5032832c2d206/LICENSE)
