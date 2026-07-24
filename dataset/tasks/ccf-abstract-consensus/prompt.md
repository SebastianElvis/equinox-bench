# Natural-language formalization task

## Model

Model finite `Servers` maintaining abstract committed logs. Log entries are
elements of strictly totally ordered `Terms`, whose least element is
`StartTerm`. An action may atomically inspect every server's log.

## State

The sole variable `cLogs` maps each server to a finite term sequence. Each
initial log has length zero, two, or four and consists entirely of
`StartTerm`; servers choose such initial lengths independently.

## Communication

Communication is abstracted as atomic copying between logs. There are no
message buffers or intermediate states.

## Transitions

`Copy(i)` chooses a server with a longer log and appends a nonempty prefix of
that server's missing suffix to `i`. `Extend(i)` permits a server whose log is
at least as long as every other log to append any finite term sequence.
`ExtendAxiom(i)` is the equivalent prefix-based relation.

`CopyMaxAndExtend(i)` chooses one of the globally longest logs and replaces
`i`'s log by that log followed by any finite sequence;
`CopyMaxAndExtendAxiom(i)` is its equivalent relational form. `Next` chooses
one server and applies `Copy`, `ExtendAxiom`, or
`CopyMaxAndExtendAxiom`.

## Faults

There are no crashes, Byzantine behavior, or communication faults. The model
is a behavioral abstraction whose atomic global inspection is intentional.

## Fairness

`AbsSpec` permits stuttering and imposes no fairness.

## Properties

`TypeOK` types the server logs. `AppendOnlyProp` requires every individual log
to grow only by suffix extension. `NoConflicts` requires every pair of logs
to be prefix-comparable. `EquivExtendProp` and
`EquivCopyMaxAndExtendProp` assert equivalence of the constructive and
relational action definitions.

## Observable Interface

Expose exactly:

- Constants: `Servers`, `Terms`, `StartTerm`
- Variable: `cLogs`
- Operators/actions: `TypeOK`, `InitialLogs`, `Init`, `Copy(i)`, `Extend(i)`,
  `ExtendAxiom(i)`, `CopyMaxAndExtend(i)`, `CopyMaxAndExtendAxiom(i)`,
  `Next`, `AbsSpec`, `AppendOnlyProp`, `NoConflicts`, `EquivExtendProp`,
  `EquivCopyMaxAndExtendProp`

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve the
nondeterministic choice of copied suffix length and appended term sequences.

## Source record
This prompt paraphrases Microsoft's pinned
[abstract consensus module](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/abs.tla)
and its [finite checker](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/MCabs.tla).
