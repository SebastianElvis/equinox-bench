# Natural-language formalization task

## Model

Model one target file and one temporary file during an atomic replacement.
Use four distinct constant values named `Old`, `New`, `Partial`, and
`NoneVal`. `Old` and `New` are committed file versions, `Partial` is an
unfinished temporary write, and `NoneVal` means no file value or no read.

## State

Use the exact variables `V3`, `V4`, `V2`, and `V1`.

Initially, the target contains `Old`, the temporary file and read result are
`NoneVal`, and replacement has not succeeded. `V2` records whether the
completed temporary file has replaced the target. `V1` records the
value returned by the latest read.

## Shared-memory interaction

The target is the shared persistent object observed by readers. The writer
builds data in `V4` and exposes it only through the atomic replacement step.
Each transition is one abstract atomic step. A reader does not inspect the
temporary file.

## Transitions

`A5` may change an absent temporary file to `Partial`.
`A4` may change an absent or partial temporary file to `New`.

`A3` is enabled only when the temporary file contains `New`. It
sets the target to `New`, removes the temporary file, and records successful
replacement.

`A2` copies the current target value into `V1`. `A1` removes the
temporary file and leaves the target, success flag, and read result unchanged.
`Next` allows exactly these five actions.

## Faults

A crash may occur at any time. It discards unfinished or completed temporary
data that has not yet replaced the target. It does not roll back a completed
replacement and does not damage the target.

## Fairness

No fairness condition is required. The behavior allows stuttering, so an
enabled write, replacement, read, or crash may remain unchosen forever.

## Properties

`O3` keeps both file values in the set named `O4`, keeps
`V2` Boolean, and keeps the read result in `O4`.

`O1` says the committed target is never `Partial`.
`O2` says a read result is only `NoneVal`, `Old`, or
`New`, never `Partial`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `New`, `NoneVal`, `Old`, `Partial`
- Variables: `V1`, `V2`, `V3`, `V4`
- Actions: `A1`, `A2`, `A3`, `A4`, `A5`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `Spec`

## Deliverables

Write an executable `Solution.tla` module in direct TLA+. Preserve
all observable names above. Auxiliary state is allowed only if it does not
change the visible behavior.
