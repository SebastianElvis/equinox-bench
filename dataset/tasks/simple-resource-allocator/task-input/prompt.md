# Natural-language formalization task

## Model

Model an allocator for finite `Resources` shared by `Clients`. A client may
issue a nonempty request only after its previous request has been satisfied
and it holds nothing. The allocator may satisfy a request in pieces, and a
client may return held resources before its entire request is satisfied.

## State

`V2[c]` is the subset still outstanding for client c and `V1[c]` is the
subset currently allocated to c. Both mappings are initially empty.
`O9` contains exactly those resources absent from every allocation.

## Shared-memory interaction

`A2(c, S)` installs a nonempty request for an idle client.
`A1(c, S)` transfers a nonempty subset of both available and outstanding
resources to c, removing it from `V2[c]` and adding it to `V1[c]`.
`A3(c, S)` removes any nonempty held subset from c. `Next`
nondeterministically chooses a client, a resource subset, and one action.

## Transitions

`Init` initializes both mappings and `Next` combines `A2`, `A1`,
and `A3`. `O5` permits stuttering, weakly requires each
client to return all holdings when return remains enabled, and strongly
requires allocation progress for each client.

`O6` weakens the return obligation: a client must return its
holdings only while its outstanding request is empty. Its allocation
fairness remains strong.

## Faults

There are no crashes, resource failures, revocation, duplication, dynamic
clients, or message transport.

## Fairness

The two behavior operators impose the return and allocation assumptions
described above. No fairness is imposed on issuing requests.

## Properties

`O8` checks both mappings. `O4` gives every resource at
most one owner. `O2` requires a satisfied client eventually to
hold nothing. `O1` requires every outstanding resource
eventually to be allocated to its requester. `O3` requires
every client to have no outstanding request infinitely often. `O7`
permutes clients and resources for model checking.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Clients`, `Resources`
- Variables: `V1`, `V2`
- Actions: `A1(c, S)`, `A2(c, S)`, `A3(c, S)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
