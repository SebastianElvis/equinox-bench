# Natural-language formalization task

## Model

Model a concurrency game with `M` creatures and exactly `N`
completed pairwise meetings, where both constants are positive natural
numbers. `O2` is exactly the set of literal strings
`{"blue", "red", "yellow"}`. Each creature has one of those three colors
until it fades, and the meeting place can hold at most one waiting creature.

## State

`O1` is the set of creature identifiers, the integers from 1 through `M`.
`V1` is a function from `O1` to a two-element tuple `<<color, count>>`.
The first tuple element is the creature's current color. This color is a
member of `O2`, or `O4` after the creature fades. The second tuple element
is the creature's personal meeting count, an integer from zero through `N`.
`O6` is the distinguished empty value, and `O6` is not a creature
identifier. The supplied configuration assigns a model value to one name for the empty
meeting place. Define that name as one nullary operator, and define `O6` as
that name. Do not use a number or a string for `O6`. `V2` is either one creature identifier or `O6`.
`V3` is the total number of completed pairwise meetings.

Initially every creature has an arbitrary color from `O2` and personal count
zero, `V2` is `O6`, and the total meeting count is zero.

## Shared-memory interaction

`O2` is the set of the three ordinary colors. `O4` is the faded color, and
`O4` is outside that set. The supplied configuration assigns a model value to one name for the faded
color. Define that name as one nullary operator, and define `O4` as that name.
Do not use a string for `O4`. `O3(c1, c2)` returns the common color when the arguments agree
and otherwise returns the unique third ordinary color. A creature may act
only while it has not faded.

## Transitions

`O5(cid)` has three cases. Before `N` meetings, a creature entering an empty
meeting place waits there without changing creature state. If the meeting
place is occupied by a different creature, the entrant and waiter both adopt
the color `O3(entrant color, waiter color)`, both personal counts increase, the
total count increases, and the place becomes empty. The creature in `V2` cannot take a step while
it waits. Once `N` meetings have
completed, a creature acting at an empty meeting place fades. Its color
becomes `O4`, and it keeps its personal count.

`Next` chooses any non-faded creature and applies `O5`. `Spec` permits
stuttering.

## Faults

There are no crashes, timeouts, dynamic creatures, weak-memory effects, or
failed meetings.

## Fairness

No fairness condition is imposed. Termination is therefore not required by
the behavior.

## Properties

`O9` checks creature records and the meeting-place domain. `O7(f, S)`
recursively sums a finite function over a finite set. `O8` requires that
whenever the global count reaches `N`, the sum of all personal meeting counts
is exactly twice `N`.

## Observable Interface

Expose exactly:

- Constants: `N`, `M`
- Variables: `V1`, `V2`, `V3`
- Actions: none
- Operators: `O5(cid)`, `O7(f, S)`, `O2`, `O4`,
  `O3(c1, c2)`, `O1`, `O6`, `O9`, `Init`, `Next`,
  `Spec`, `O8`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
