# Natural-language formalization task

## Model

Model the Chameneos concurrency game with `M` creatures and exactly `N`
completed pairwise meetings, where both constants are positive natural
numbers. `Color` is exactly the set of literal strings
`{"blue", "red", "yellow"}`. Each creature has one of those three colors
until it fades, and the meeting place can hold at most one waiting creature.

## State

`chameneoses` maps every creature identifier from 1 through `M` to its current
color and its personal meeting count from zero through `N`. `meetingPlace`
contains either one creature identifier or the distinguished empty value.
`numMeetings` is the total number of completed pairwise meetings.

Initially every creature has an arbitrary non-faded color and personal count
zero, the meeting place is empty, and the total meeting count is zero.

## Shared-memory interaction

`Color` is the set of the three ordinary colors and `Faded` is outside that
set. `Complement(c1, c2)` returns the common color when the arguments agree
and otherwise returns the unique third ordinary color. A creature may act
only while it has not faded.

## Transitions

`Meet(cid)` has three cases. Before `N` meetings, a creature entering an empty
meeting place waits there without changing creature state. If the meeting
place is occupied by a different creature, the entrant and waiter both adopt
the complement of their current colors, both personal counts increase, the
total count increases, and the place becomes empty. Once `N` meetings have
completed, a creature acting at an empty meeting place fades while retaining
its personal count.

`Next` chooses any non-faded creature and applies `Meet`. `Spec` permits
stuttering.

## Faults

There are no crashes, timeouts, dynamic creatures, weak-memory effects, or
failed meetings.

## Fairness

No fairness condition is imposed. Termination is therefore not required by
the behavior.

## Properties

`TypeOK` checks creature records and the meeting-place domain. `Sum(f, S)`
recursively sums a finite function over a finite set. `SumMet` requires that
whenever the global count reaches `N`, the sum of all personal meeting counts
is exactly twice `N`.

## Observable Interface

Expose exactly:

- Constants: `N`, `M`
- Variables: `chameneoses`, `meetingPlace`, `numMeetings`
- Action: `Meet(cid)`
- Operators: `Sum(f, S)`, `Color`, `Faded`, `Complement(c1, c2)`,
  `ChameneosID`, `MeetingPlaceEmpty`, `TypeOK`, `Init`, `Next`, `Spec`,
  `SumMet`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[Chameneos model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Chameneos/Chameneos.tla),
[artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Chameneos/README.md),
and its linked [original concurrency-game report](https://cedric.cnam.fr/fichiers/RC474.pdf).
