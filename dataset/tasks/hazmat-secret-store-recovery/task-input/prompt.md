# Natural-language formalization task

## Model

Model crash recovery for one host-owned authentication module per environment.
`Harnesses` and `Versions` are nonempty finite sets. `NoSecret` is not a
version, and `NoHarness` is not an environment. A session has an idle, recovering,
materializing, running, harvesting, or removing phase. Each phase is one of the
literal strings `"idle"`, `"recovering"`, `"materializing"`, `"running"`,
`"harvesting"`, and `"removing"`. The materializing, running, harvesting, and
removing phases are the active phases.

## State

`V8` is the lifecycle phase and `V1` is the selected environment.
`V5` is the durable host-owned secret, `V2` the materialized file copy,
and `V6` the runtime keychain copy. `V4` stores archived host
versions. `V7` tracks the last known live value. `V9` is the set of
environments reconciled since the last crash. `V3` records each active
session's starting host value.

The value shapes are as follows:

- `V8` is one phase string.
- `V1` is a member of `Harnesses`, or `NoHarness` when no environment is
  active.
- `V5`, `V2`, `V6`, `V7`, and `V3` are each a function from `Harnesses` to
  a member of `Versions` or `NoSecret`. `NoSecret` means that the location
  holds no value.
- `V4` is a function from `Harnesses` to a set of members of `Versions`.
  Each environment has its own archive set.
- `V9` is a subset of `Harnesses`.

Initially the phase is `"idle"` and `V1` is `NoHarness`. Host, runtime, and
latest values are arbitrary well-typed values. For each environment, the
latest value is `NoSecret` or equals the host, file, or keychain value. For
each environment, the file copy or the keychain copy is `NoSecret`. `V4` maps
every environment to the empty set. `V9` is the empty set. `V3` maps every
environment to `NoSecret`.

## Shared-memory interaction

The host store is durable. The agent file and keychain are session-local
runtime sinks. Recovery and harvest promote the effective runtime value,
preferring a nonempty file copy and otherwise the keychain. When a different
nonempty host value would be overwritten, archive it in `V4`.

## Transitions

- `A3`, `A10(h)`, and `A6` reconcile all environments.
  Each recovery promotes runtime residue to the host, archives a conflicting
  old host value, clears both runtime sinks, and marks the environment recovered.
- `A2(h)` requires every environment recovered and all runtime sinks
  empty. It selects `h`, saves its host baseline, and begins materialization.
  `A9(h)` copies a present host value to the file;
  `A8(h)` starts with no file value.
- `A14(h, v)` writes a new version to the file and `V7`.
  `A15(h, v)` writes it to the keychain, empties the file, and
  updates `V7`. `A13(h)` clears an unchanged baseline file value.
- `A5(h, v)` changes host and latest only while idle.
- `A1(h)` enters harvest. `A7(h)` promotes the effective runtime
  value when present and archives a conflicting host value that differs from
  the session baseline. `A11(h)` clears both runtime sinks and the
  baseline, returns idle, and leaves all environments recovered.
- `A4` can occur outside idle. It returns idle, clears the active environment,
  recovery set, and baselines, but preserves host, runtime residue, conflicts,
  and latest values. `A12` changes nothing.

## Faults

A crash may interrupt recovery, materialization, execution, harvest, or
removal. Runtime residue survives for reconciliation on the next launch.
Concurrent host updates during an active session are excluded.

## Fairness

No fairness condition is imposed.

## Properties

`O8` defines all state domains. `O5` retains each
latest value in a live or archived location. `O1`
forbids simultaneous runtime copies. `O2` says a clean recovered idle state
has no runtime residue. `O3` says such a state keeps every latest value in the
host or its archive. `O7` prevents runtime copies for any environment other
than the selected one. `O6` requires full recovery in every active phase.
`O4` clears every session baseline while idle.

## Observable Interface

Expose exactly:

- Constants: `Harnesses`, `Versions`, `NoSecret`, `NoHarness`
- Variables: `V8`, `V1`, `V5`, `V2`, `V6`, `V4`,
  `V7`, `V9`, `V3`
- Actions: `A3`, `A10(h)`, `A6`, `A2(h)`,
  `A9(h)`, `A8(h)`, `A14(h, v)`,
  `A15(h, v)`, `A13(h)`, `A5(h, v)`,
  `A1(h)`, `A7(h)`, `A11(h)`, `A4`, `A12`
- Operators: `Init`, `Next`, `Spec`, `O8`,
  `O5`, `O1`,
  `O2`,
  `O3`, `O7`,
  `O6`, `O4`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
