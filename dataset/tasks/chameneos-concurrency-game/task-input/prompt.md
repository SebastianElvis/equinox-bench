# Natural-language formalization task

## Model

Model the Chameneos concurrency game with `M` creatures and exactly `N`
completed pairwise meetings, where both constants are positive natural
numbers. `O2` is exactly the set of literal strings
`{"blue", "red", "yellow"}`. Each creature has one of those three colors
until it fades, and the meeting place can hold at most one waiting creature.

## State

`V1` maps every creature identifier from 1 through `M` to its current
color and its personal meeting count from zero through `N`. `V2`
contains either one creature identifier or the distinguished empty value.
`V3` is the total number of completed pairwise meetings.

Initially every creature has an arbitrary non-faded color and personal count
zero, the meeting place is empty, and the total meeting count is zero.

## Shared-memory interaction

`O2` is the set of the three ordinary colors and `Faded` is outside that
set. `O3(c1, c2)` returns the common color when the arguments agree
and otherwise returns the unique third ordinary color. A creature may act
only while it has not faded.

## Transitions

`O5(cid)` has three cases. Before `N` meetings, a creature entering an empty
meeting place waits there without changing creature state. If the meeting
place is occupied by a different creature, the entrant and waiter both adopt
the complement of their current colors, both personal counts increase, the
total count increases, and the place becomes empty. Once `N` meetings have
completed, a creature acting at an empty meeting place fades while retaining
its personal count.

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

Expose exactly these required names and signatures.

- Constants: `M`, `N`
- Variables: `V1`, `V2`, `V3`
- Actions: none
- Operators: `Faded`, `Init`, `MeetingPlaceEmpty`, `Next`, `O1`, `O2`, `O3(c1, c2)`, `O5(cid)`, `O7(f, S)`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
