# Natural-language formalization task

## Model

Model `N` processes, values `Inputs`, shared storage devices `Disk`, disjoint
positive ballot sets `Ballot(p)`, and a predicate `IsMajority` whose majority
device sets intersect. Each device stores one persistent block per process.
Processes may fail and restart while disks retain their contents.

## State

`input` and `output` are per-process values, with `NotAnInput` denoting no
output. `disk[d][p]` is process `p`'s persistent block on device `d`; a block
has maximum promised ballot `mbal`, accepted ballot `bal`, and value `inp`.
Per process, `phase` ranges from zero through three, `dblock` is its working
block, `disksWritten` records devices written in the current phase, and
`blocksRead[p][d]` records process-tagged blocks read from device `d`.

Initially every stored and working block has both ballots zero and no value,
outputs are empty, processes are in phase zero, and per-phase read/write sets
are empty.

## Communication

Processes communicate only through individual atomic reads and writes of
their per-process blocks on disks. Persistent state survives `Fail`.

## Transitions

In phase zero, `Phase0Read(p,d)` reads `p`'s own block. After reading a
majority, `EndPhase0(p)` chooses a fresh ballot greater than every observed
promise and adopts the highest-ballot observed value.

`StartBallot(p)` starts or restarts phase one with a higher owned ballot.
In phases one and two, `Phase1or2Write(p,d)` writes the working block;
`Phase1or2Read(p,d,q)` then reads another process's block if its promise is
lower, otherwise restarts the ballot. `EndPhase1or2(p)` requires a majority
of fully processed disks. Ending phase one selects either the process input
or the highest accepted value and moves to phase two; ending phase two emits
that value and moves to phase three. `Fail(p)` resets all volatile state,
allows a new input, and preserves `disk`. `Next` schedules one such action.

`HInit`/`HNext` additionally track `allInput` and the first nonempty
`chosen` output.

## Faults

Any process may fail and restart arbitrarily. Disks neither fail nor lose
writes in this model. Ballot ownership is disjoint and majority sets
intersect.

## Fairness

The behavior permits stuttering and imposes no fairness or termination
guarantee.

## Properties

`HInv1` types the complete state. `HInv2`–`HInv5` constrain block provenance,
phase accounting, majority promises, and preservation of the highest
accepted value. `valueChosen(v)` characterizes durable majority choice.
`HInv6` says tracked choice is genuinely chosen and every nonempty process
output equals it.

## Observable Interface

Expose constants `N`, `Inputs`, `Ballot(_)`, `Disk`, `IsMajority(_)`;
variables `input`, `output`, `disk`, `dblock`, `phase`, `disksWritten`,
`blocksRead`, `allInput`, `chosen`; and operators/actions `Proc`,
`NotAnInput`, `DiskBlock`, `InitDB`, `Init`, `hasRead(p,d,q)`,
`allBlocksRead(p)`, `InitializePhase(p)`, `StartBallot(p)`,
`Phase0Read(p,d)`, `EndPhase0(p)`, `Phase1or2Write(p,d)`,
`Phase1or2Read(p,d,q)`, `EndPhase1or2(p)`, `Fail(p)`, `Next`,
`DiskSynodSpec`, `HInit`, `HNext`, `HInv1`, `HInv2`, `HInv3`, `HInv4`,
`HInv5`, `valueChosen(v)`, `HInv6`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Keep disk and
volatile state separate so crash behavior remains observable.

## Source record
This prompt is grounded in the pinned TLA+ Examples
[disk protocol](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos/DiskSynod.tla)
and [history-variable safety layer](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos/HDiskSynod.tla).
