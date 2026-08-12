# Natural-language formalization task

## Model

Model a semi-lock-free multiple-consumer, single-producer queue made of
bounded blocks. `Count` is the total sequentially numbered items to send,
`BlockSize` is each block's capacity, `ConsumerIDs` is the finite consumer
set, and `NULL` and `GARBAGE` are distinct sentinels.

Each block has data plus write, read, and flush indices and an optional pending
value. Each consumer has a lifecycle state, current block index, and tentative
read index.

## State

`V4` controls producer microsteps. `V3`, `V8`, and
`V7` are global counters. `V5` is the sequence of blocks and
`V6` separately tracks visible items. `V2` is the rare block-list
mutex count. `V1` maps ids to consumer records.

Initially there is one empty block, all counts are zero, the producer and every
consumer are idle, and consumers point to the first block.

## Shared-memory interaction

The sole producer writes the newest block. Consumers compete lock-free by
checking and advancing that block's shared read index. The lock is used only
to append a new block or advance a consumer to the next block. A null sentinel
separates visible items from an unflushed producer batch.

## Transitions

- `A23`, `A22`, and `A12` expose a normal push as visible
  size increment, null-sentinel preparation, then sequential value publication
  with index and sent-count updates.
- `A21` appends a sequential value behind the sentinel without making
  it visible, creating or extending the pending batch.
- `A16`, `A14`, and `A15` first make
  the pending count visible, move the sentinel, then publish the first pending
  value and advance the flush index.
- When the last block is full and has no pending batch,
  `A19`, `A18`, and `A20`
  acquire the lock, append a fresh block, and release it.
- `A9(i)` snapshots the current block read index. `A4(i)`
  returns idle on a null sentinel or proceeds on a value. `A3(i)`
  consumes only if the shared read index still equals the snapshot; the winner
  increments `V7`, checks that the received number is the next expected
  one, decrements visible size, and advances the shared index.
- At block end, `A7(i)`, `A6(i)`, and
  `A8(i)` acquire the lock, advance to a later block if one
  exists, and release the lock.

## Faults

There are no crashes, dynamic consumers, lost wakeups, or weak-memory effects.

## Fairness

Require strong fairness for the combined producer action `A11` and weak
fairness for each consumer's combined `A2(i)`.

## Properties

`O35` requires that eventually all `Count` items are sent and
received and visible size remains zero. `O27` bounds block indices
and size. `O16` keeps block/read positions valid and hides
garbage. `O22` restricts the mutex count to zero or one.
`O36` combines the three invariants.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `BlockSize`, `ConsumerIDs`, `Count`, `GARBAGE`, `NULL`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`
- Actions: `A1(i)`, `A10`, `A11`, `A12`, `A13`, `A14`, `A15`, `A16`, `A17`, `A18`, `A19`, `A2(i)`, `A20`, `A21`, `A22`, `A23`, `A3(i)`, `A4(i)`, `A5(i)`, `A6(i)`, `A7(i)`, `A8(i)`, `A9(i)`
- Operators: `Init`, `Next`, `O1(v, s)`, `O10(v, s)`, `O11(i, v, s)`, `O12(i, v, s)`, `O13`, `O14`, `O15`, `O16`, `O17`, `O18`, `O19`, `O2(s)`, `O20`, `O21`, `O22`, `O23`, `O24`, `O25`, `O26`, `O27`, `O28(v, b)`, `O29(i, v, b)`, `O3(s)`, `O30(v, b)`, `O31(v, b)`, `O32(v, b)`, `O33(v, b)`, `O34(v, b)`, `O35`, `O36`, `O4(i, v, s)`, `O5(i, v, s)`, `O6(v, s)`, `O7(i, v, s)`, `O8(v, s)`, `O9(v, s)`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
