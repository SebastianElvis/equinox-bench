# Natural-language formalization task

## Model

Model gossip among a finite set of processes. Each process knows a subset of
the finite data set. The union of initial knowledge across all processes is
all data. Communication uses one explicit directed channel for every ordered
pair of processes.

## State

Expose `V1` and `V2`. `V1` maps each process to the data it
currently knows. `V2` maps each sender and receiver to the data currently
in that directed channel. Initially every channel is empty, while initial
knowledge is any distribution whose union equals `Data`.

## Communication

A process can send its complete nonempty knowledge set to a different process
only when that directed channel is empty. A receiver unions the channel data
into its knowledge and empties that channel. Knowledge never shrinks.

## Transitions

- `A2(p, t)` fills the empty directed channel from `p` to `t` with `p`'s
  current nonempty knowledge.
- `A1(p, t)` unions a nonempty channel from `p` into `t`'s knowledge and
  then empties that channel.
- `Next` chooses one send or receive over an ordered process pair.

## Faults

Do not add crashes, message loss, duplication, corruption, dynamic membership,
or channel bounds beyond the single set stored per directed pair.

## Fairness

`Spec` permits stuttering and applies weak fairness separately to every
parameterized `A2(p, t)` and `A1(p, t)` action.

## Properties

`A3` checks that knowledge and every directed channel contain only
members of `Data`. `O1` requires that eventually every process knows
all data.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Data`, `Proc`
- Variables: `V1`, `V2`
- Actions: `A1(p, t)`, `A2(p, t)`, `A3`
- Operators: `Init`, `Next`, `O1`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
Preserve the exact observable names and parameters. Auxiliary helpers are
allowed.
