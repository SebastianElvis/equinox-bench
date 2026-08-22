# Hazmat secret-store recovery

## Summary

This source specification describes crash-safe reconciliation of host-owned and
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
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `bounded_behavior_comparison` | `unknown` | the bounded behavior comparison record is stale. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_behavior_comparison` is `unknown`: the bounded behavior comparison record is stale.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The package pins `https://github.com/dredozubov/hazmat` at revision `34e57a3e5ab3edad462a70b191c5032832c2d206`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned source root](https://github.com/dredozubov/hazmat/blob/34e57a3e5ab3edad462a70b191c5032832c2d206/tla/MC_SecretStoreRecovery.tla)
- [Pinned source configuration](https://github.com/dredozubov/hazmat/blob/34e57a3e5ab3edad462a70b191c5032832c2d206/tla/MC_SecretStoreRecovery.cfg)
- [Pinned TLA+ documentation](https://github.com/dredozubov/hazmat/blob/34e57a3e5ab3edad462a70b191c5032832c2d206/tla/README.md)
- [Pinned MIT license](https://github.com/dredozubov/hazmat/blob/34e57a3e5ab3edad462a70b191c5032832c2d206/LICENSE)
