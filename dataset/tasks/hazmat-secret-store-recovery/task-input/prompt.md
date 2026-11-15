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
nonempty host value would be overwritten, archive it in `V4`. The Transitions
section gives the exact archive condition for each step.

The effective runtime value of environment `h` is `V2[h]` when `V2[h]` is not
`NoSecret`. Otherwise, the effective runtime value is `V6[h]`.

## Transitions

Each action changes only the variables that its description names. Every other
variable keeps its value. Every action with a parameter `h` requires `h` in
`Harnesses`. Every action with a parameter `v` requires `v` in `Versions`.

- `A3` is enabled only when `V8` is `"idle"`, `V1` is `NoHarness`, and `V9`
  is not equal to `Harnesses`. It sets `V8` to `"recovering"`.
- `A10(h)` is enabled only when `V8` is `"recovering"` and `h` is not in `V9`.
  Let `e` be the effective runtime value of `h`. If `e` is not `NoSecret`,
  `V5[h]` becomes `e`. Otherwise, `V5[h]` keeps its value. If `e` is not
  `NoSecret`, `V5[h]` is not `NoSecret`, and `V5[h]` differs from `e`, the
  old `V5[h]` is added to `V4[h]`. `A10(h)` sets `V2[h]` and `V6[h]` to
  `NoSecret` and adds `h` to `V9`. It does not change `V7`.
- `A6` is enabled only when `V8` is `"recovering"` and `V9` equals
  `Harnesses`. It sets `V8` to `"idle"`.
- `A2(h)` is enabled only when `V8` is `"idle"`, `V1` is `NoHarness`, `V9`
  equals `Harnesses`, and `V2[x]` and `V6[x]` are `NoSecret` for every
  environment `x`. It sets `V8` to `"materializing"`, sets `V1` to `h`, and
  sets `V3[h]` to `V5[h]`.
- `A9(h)` is enabled only when `V8` is `"materializing"`, `V1` is `h`,
  `V5[h]` is not `NoSecret`, and `V2[h]` is `NoSecret`. It sets `V2[h]` to
  `V5[h]` and sets `V8` to `"running"`.
- `A8(h)` is enabled only when `V8` is `"materializing"`, `V1` is `h`,
  `V5[h]` is `NoSecret`, and `V2[h]` is `NoSecret`. It sets `V8` to
  `"running"` and changes nothing else.
- `A14(h, v)` is enabled only when `V8` is `"running"`, `V1` is `h`, and
  `V6[h]` is `NoSecret`. The value `v` can be any member of `Versions`. The
  value `v` can equal the current `V2[h]`. It sets `V2[h]` and `V7[h]` to `v`.
- `A15(h, v)` is enabled only when `V8` is `"running"` and `V1` is `h`. It
  has no condition on the current file or keychain values. It sets `V6[h]` to
  `v`, sets `V2[h]` to `NoSecret`, and sets `V7[h]` to `v`.
- `A13(h)` is enabled only when `V8` is `"running"`, `V1` is `h`, `V2[h]` is
  not `NoSecret`, `V2[h]` equals `V3[h]`, and `V6[h]` is `NoSecret`. It sets
  `V2[h]` to `NoSecret`. It does not change `V7`.
- `A5(h, v)` is enabled only when `V8` is `"idle"` and `v` differs from
  `V5[h]`. It sets `V5[h]` and `V7[h]` to `v`.
- `A1(h)` is enabled only when `V8` is `"running"` and `V1` is `h`. It sets
  `V8` to `"harvesting"`.
- `A7(h)` is enabled only when `V8` is `"harvesting"` and `V1` is `h`. Let
  `e` be the effective runtime value of `h`. If `e` is not `NoSecret`,
  `V5[h]` becomes `e`. Otherwise, `V5[h]` keeps its value. The old `V5[h]` is
  added to `V4[h]` only when `e` is not `NoSecret`, `V5[h]` is not
  `NoSecret`, `V5[h]` differs from `e`, and `V5[h]` differs from `V3[h]`.
  `A7(h)` sets `V8` to `"removing"`. It does not change `V2`, `V6`, or `V7`.
- `A11(h)` is enabled only when `V8` is `"removing"` and `V1` is `h`. It sets
  `V2[h]`, `V6[h]`, and `V3[h]` to `NoSecret`. It sets `V1` to `NoHarness`,
  sets `V8` to `"idle"`, and sets `V9` to `Harnesses`.
- `A4` is enabled only when `V8` is not `"idle"`. It sets `V8` to `"idle"`,
  sets `V1` to `NoHarness`, sets `V9` to the empty set, and maps every
  environment in `V3` to `NoSecret`. It does not change `V5`, `V2`, `V6`,
  `V4`, or `V7`.
- `A12` changes nothing.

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
