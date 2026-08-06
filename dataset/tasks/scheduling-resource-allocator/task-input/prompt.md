# Natural-language formalization task

## Model

Model a finite-resource allocator that orders clients with outstanding
requests in a schedule. Requests may be filled in pieces and out of schedule
order, but a later client may receive a resource only when no earlier
scheduled client still requests it.

## State

For every client, `V3` records outstanding resources and `V1` records
held resources. `V2` is a sequence of scheduled clients. All are initially
empty. `O15` is the set held by no client; `O10(f)` is a function's
range; and `O16` contains requesting clients not already in `V2`.

## Shared-memory interaction

`A2(c, S)` installs a nonempty request for a client with no outstanding
request or holding. `A4` appends an arbitrary permutation of all
currently unscheduled requesters. `A1(c, S)` transfers a nonempty
available subset requested by scheduled c, provided no earlier scheduled
client requests any member of S. It removes c from the schedule exactly when
the allocation completes c's request. `A3(c, S)` relinquishes a nonempty
held subset.

## Transitions

`O8(S)` produces all sequence permutations of a finite set and
`O5(seq, i)` removes one position. `Next` chooses a request, allocation,
return, or scheduling action. `O1` combines initialization,
stuttering behavior, and `O7`.

## Faults

There are no crashes, resource failures, revocation, duplicate schedule
entries, dynamic participants, or message transport.

## Fairness

`O7` weakly requires satisfied clients to return their holdings, weakly
requires each client's possible allocations to progress, and weakly requires
`A4` to run when continuously enabled.

## Properties

`O13` checks request, allocation, and sequence domains.
`O11` requires exclusive allocation. `O14`,
`O9(i)`, and `O2` establish that scheduled
requests remain satisfiable in order and later clients do not hold earlier
clients' requested resources. `O4`, `O3`, and
`O6` state return, acquisition, and repeated-satisfaction
progress. `O12` permutes resources only.

## Observable Interface

Expose exactly:

- Constants: `Clients`, `Resources`
- Variables: `V3`, `V1`, `V2`
- Actions: `A2(c, S)`, `A1(c, S)`, `A3(c, S)`, `A4`
- Operators: `SchedulingAllocatorAssumptions`, `O13`, `O8(S)`,
  `O5(seq, i)`, `O15`, `O10(f)`, `O16`, `Init`, `Next`,
  `O7`, `O1`, `O11`, `O14`,
  `O9(i)`, `O2`, `O4`,
  `O3`, `O6`, `O12`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
