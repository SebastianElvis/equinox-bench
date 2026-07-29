# Natural-language formalization task

## Model

Model crash recovery for one host-owned authentication module per environment.
`Harnesses` and `Versions` are nonempty finite sets. `NoSecret` is not a
version, and `NoHarness` is not an environment. A session has an idle, recovering,
materializing, running, harvesting, or removing phase.

## State

`phase` is the lifecycle phase and `active` is the selected environment.
`host` is the durable host-owned secret, `agent` the materialized file copy,
and `keychain` the runtime keychain copy. `conflicts` stores archived host
versions. `latest` tracks the last known live value. `recovered` is the set of
environments reconciled since the last crash. `baseline` records each active
session's starting host value.

Initially the phase is idle, no environment is active, host/runtime/latest values
are arbitrary well-typed values consistent with `latest`, file and keychain
copies are never both live, no environment is recovered, and baselines are empty.

## Shared-memory interaction

The host store is durable. The agent file and keychain are session-local
runtime sinks. Recovery and harvest promote the effective runtime value,
preferring a nonempty file copy and otherwise the keychain. When a different
nonempty host value would be overwritten, archive it in `conflicts`.

## Transitions

- `BeginRecover`, `RecoverOne(h)`, and `FinishRecover` reconcile all environments.
  Each recovery promotes runtime residue to the host, archives a conflicting
  old host value, clears both runtime sinks, and marks the environment recovered.
- `BeginLaunch(h)` requires every environment recovered and all runtime sinks
  empty. It selects `h`, saves its host baseline, and begins materialization.
  `MaterializeStored(h)` copies a present host value to the file;
  `MaterializeAbsent(h)` starts with no file value.
- `ToolRefresh(h, v)` writes a new version to the file and `latest`.
  `ToolRefreshKeychain(h, v)` writes it to the keychain, empties the file, and
  updates `latest`. `ToolLogout(h)` clears an unchanged baseline file value.
- `ExternalStoreUpdate(h, v)` changes host and latest only while idle.
- `BeginHarvest(h)` enters harvest. `Harvest(h)` promotes the effective runtime
  value when present and archives a conflicting host value that differs from
  the session baseline. `RemoveAgentCopy(h)` clears both runtime sinks and the
  baseline, returns idle, and leaves all environments recovered.
- `Crash` can occur outside idle. It returns idle, clears the active environment,
  recovery set, and baselines, but preserves host, runtime residue, conflicts,
  and latest values. `Stutter` changes nothing.

## Faults

A crash may interrupt recovery, materialization, execution, harvest, or
removal. Runtime residue survives for reconciliation on the next launch.
Concurrent host updates during an active session are excluded.

## Fairness

No fairness condition is imposed.

## Properties

`TypeOK` defines all state domains. `LatestValueNeverSilentlyLost` retains each
latest value in a live or archived location. `AgentKeychainNeverBothLive`
forbids simultaneous runtime copies. Clean recovered idle states have no
runtime residue and keep latest values host-owned. Active phases expose only
the selected environment and require full prior recovery. Idle states clear every
session baseline.

## Observable Interface

Expose exactly:

- Constants: `Harnesses`, `Versions`, `NoSecret`, `NoHarness`
- Variables: `phase`, `active`, `host`, `agent`, `keychain`, `conflicts`,
  `latest`, `recovered`, `baseline`
- Actions: `BeginRecover`, `RecoverOne(h)`, `FinishRecover`, `BeginLaunch(h)`,
  `MaterializeStored(h)`, `MaterializeAbsent(h)`, `ToolRefresh(h, v)`,
  `ToolRefreshKeychain(h, v)`, `ToolLogout(h)`, `ExternalStoreUpdate(h, v)`,
  `BeginHarvest(h)`, `Harvest(h)`, `RemoveAgentCopy(h)`, `Crash`, `Stutter`
- Operators: `Init`, `Next`, `Spec`, `TypeOK`,
  `LatestValueNeverSilentlyLost`, `AgentKeychainNeverBothLive`,
  `CleanRecoveredStateHasNoAgentResidue`,
  `CleanRecoveredStateKeepsLatestHostOwned`, `NoCrossHarnessAgentExposure`,
  `LaunchOnlyAfterRecovery`, `IdleClearsSessionBaseline`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases Hazmat's pinned
[secret-store recovery model](https://github.com/runchaohan/hazmat/blob/3fbe98e8af1d0a7851c892d9ef85948a35c3b022/tla/MC_SecretStoreRecovery.tla)
and [TLA model documentation](https://github.com/runchaohan/hazmat/blob/3fbe98e8af1d0a7851c892d9ef85948a35c3b022/tla/README.md).
