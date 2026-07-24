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

`ProducerState` controls producer microsteps. `PendingCount`, `SentCount`, and
`RecvCount` are global counters. `Queue` is the sequence of blocks and
`QueueSize` separately tracks visible items. `LockCount` is the rare block-list
mutex count. `Consumers` maps ids to consumer records.

Initially there is one empty block, all counts are zero, the producer and every
consumer are idle, and consumers point to the first block.

## Shared-memory interaction

The sole producer writes the newest block. Consumers compete lock-free by
checking and advancing that block's shared read index. The lock is used only
to append a new block or advance a consumer to the next block. A null sentinel
separates visible items from an unflushed producer batch.

## Transitions

- `PushStart`, `PushPrepare`, and `PushEnd` expose a normal push as visible
  size increment, null-sentinel preparation, then sequential value publication
  with index and sent-count updates.
- `PushPending` appends a sequential value behind the sentinel without making
  it visible, creating or extending the pending batch.
- `PushFlushBlockStart`, `PushFlushBlockDo`, and `PushFlushBlockEnd` first make
  the pending count visible, move the sentinel, then publish the first pending
  value and advance the flush index.
- When the last block is full and has no pending batch,
  `PushNextBlockStart`, `PushNextBlockLocked`, and `PushNextBlockUnlock`
  acquire the lock, append a fresh block, and release it.
- `PopStart(i)` snapshots the current block read index. `PopCheckValue(i)`
  returns idle on a null sentinel or proceeds on a value. `PopCheckIdx(i)`
  consumes only if the shared read index still equals the snapshot; the winner
  increments `RecvCount`, checks that the received number is the next expected
  one, decrements visible size, and advances the shared index.
- At block end, `PopNextBlockStart(i)`, `PopNextBlockLocked(i)`, and
  `PopNextBlockUnlock(i)` acquire the lock, advance to a later block if one
  exists, and release the lock.

## Faults

There are no crashes, dynamic consumers, lost wakeups, or weak-memory effects.

## Fairness

Require strong fairness for the combined producer action `PushAny` and weak
fairness for each consumer's combined `PopAny(i)`.

## Properties

`TerminalProperty` requires that eventually all `Count` items are sent and
received and visible size remains zero. `QueueInvariant` bounds block indices
and size. `ConsumerInvariant` keeps block/read positions valid and hides
garbage. `LockInvariant` restricts the mutex count to zero or one.
`TotalInvariant` combines the three invariants.

## Observable Interface

Expose exactly:

- Constants: `Count`, `BlockSize`, `NULL`, `GARBAGE`, `ConsumerIDs`
- Variables: `ProducerState`, `PendingCount`, `RecvCount`, `SentCount`,
  `Queue`, `QueueSize`, `LockCount`, `Consumers`
- Actions: `PushNextBlockStart`, `PushNextBlockLocked`,
  `PushNextBlockUnlock`, `PushFlushBlockStart`, `PushFlushBlockDo`,
  `PushFlushBlockEnd`, `PushNextBlock`, `PushFlushBlock`, `PushStart`,
  `PushPrepare`, `PushEnd`, `Push`, `PushPending`, `PopStart(i)`,
  `PopCheckValue(i)`, `PopCheckIdx(i)`, `Pop(i)`,
  `PopNextBlockStart(i)`, `PopNextBlockLocked(i)`,
  `PopNextBlockUnlock(i)`, `PopNextBlock(i)`, `PushAny`, `PopAny(i)`
- Operators: `Init`, `Next`, `Spec`, `TerminalProperty`, `QueueInvariant`,
  `ConsumerInvariant`, `LockInvariant`, `TotalInvariant`, `BlockSizeEx`,
  `BlockNew`, `ConsumerNew`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases Ubisoft's pinned
[MCSP queue model](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/tla/MCSPQueue.tla),
[TLA notes](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/tla/README.md),
and [project documentation](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/README.md).
