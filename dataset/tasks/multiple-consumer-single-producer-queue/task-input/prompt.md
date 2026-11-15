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

`V4` controls producer microsteps. `V8` counts the items that the producer
sent. `V3` counts the pending items that the producer wrote but did not yet
make visible. `V7` counts the items that the consumers received. `V5` is the
sequence of blocks. `V6` is the visible size. The model updates `V6`
separately from `V5`. `V2` is the rare block-list mutex count. `V1` maps ids
to consumer records.

Each block in `V5` is a record with exactly the fields `"data"`,
`"write_idx"`, `"read_idx"`, `"flush_idx"`, and `"pending"`. The `"data"`
field is a sequence of `BlockSize` plus one entries. Each entry holds an item
number, `NULL`, or `GARBAGE`. The `"write_idx"` field holds the next data
position that the producer writes. The `"read_idx"` field holds the shared
read position of the consumers. The `"flush_idx"` field holds the data
position of the null sentinel that separates visible items from the pending
batch. The `"pending"` field holds the first item of the pending batch, or
`NULL` when the block has no pending batch. A block is full when its
`"write_idx"` equals `BlockSize` plus one.

A new block has all three indices equal to 1 and `"pending"` equal to
`NULL`. Its first data entry is `NULL` and every other data entry is
`GARBAGE`.

Each consumer record in `V1` has exactly the fields `"state"`,
`"block_idx"`, and `"read_idx"`. The `"state"` field holds the consumer
lifecycle state. The `"block_idx"` field holds the position in `V5` of the
current block. The `"read_idx"` field holds the tentative read index, or
`NULL` when the consumer has no snapshot.

`V4` is one of these strings:

- `"idle"`: the producer is between operations.
- `"push_prepare"`: `A23` incremented the visible size, and `A22` is next.
- `"push_end"`: `A22` prepared the null sentinel, and `A12` is next.
- `"flush_block_do"`: `A16` made the pending count visible, and `A14` is
  next.
- `"flush_block_end"`: `A14` moved the sentinel, and `A15` is next.
- `"push_next_block_locked"`: `A19` acquired the lock, and `A18` is next.
- `"push_next_block_unlock"`: `A18` appended a fresh block, and `A20` is
  next.

`A12`, `A15`, and `A20` return `V4` to `"idle"`. `A21` requires and keeps
`"idle"`.

The `"state"` field of a consumer record is one of these strings:

- `"idle"`: the consumer is between operations.
- `"pop_check_value"`: `A9(i)` took the read index snapshot, and `A4(i)` is
  next.
- `"pop_check_idx"`: `A4(i)` found a value, and `A3(i)` is next.
- `"next_block_locked"`: `A7(i)` acquired the lock, and `A6(i)` is next.
- `"next_block_unlock"`: `A6(i)` finished the block advance, and `A8(i)` is
  next.

`A4(i)` on a null sentinel, `A3(i)`, and `A8(i)` return the consumer to
`"idle"`. `A4(i)` on a null sentinel and `A3(i)` also set the consumer
`"read_idx"` to `NULL`.

Initially there is one new block, all counts are zero, `V4` is `"idle"`, and
every consumer has state `"idle"`, block index 1, and read index `NULL`.

## Shared-memory interaction

The sole producer writes the newest block. Consumers compete lock-free by
checking and advancing that block's shared read index. The lock is used only
to append a new block or advance a consumer to the next block. A null sentinel
separates visible items from an unflushed producer batch.

## Transitions

In this section, "the last block" is the last block in `V5`. The last block
"has space" when its `"write_idx"` is not `BlockSize` plus one. The last block
"has a pending batch" when its `"pending"` is not `NULL`. The lock is free
when `V2` is 0. A lock take requires `V2` = 0 and sets `V2` to 1. A lock
release requires `V2` > 0 and subtracts 1 from `V2`. An action changes no
variable that this section does not name.

Producer steps:

- `A23` requires `V4` = `"idle"`, `V8` < `Count`, a last block with space,
  and a last block with no pending batch. It adds 1 to `V6` and sets `V4` to
  `"push_prepare"`.
- `A22` requires `V4` = `"push_prepare"`. It writes `NULL` into the last
  block data at position `"write_idx"` plus 1 and sets `V4` to `"push_end"`.
- `A12` requires `V4` = `"push_end"`. It adds 1 to `V8`. In the last block,
  it writes the new value of `V8` into data at position `"flush_idx"`, and it
  sets both `"write_idx"` and `"flush_idx"` to the old `"write_idx"` plus 1.
  It sets `V4` to `"idle"`.
- `A21` requires `V4` = `"idle"`, `V8` < `Count`, and a last block with
  space. It does not require the absence of a pending batch. It adds 1 to
  `V8` and adds 1 to `V3`. If the last block has no pending batch, `A21` sets
  `"pending"` to the new value of `V8` and writes no data entry. If the last
  block has a pending batch, `A21` writes the new value of `V8` into data at
  position `"write_idx"`. In both cases, `A21` adds 1 to `"write_idx"` of the
  last block. `A21` keeps `V4` at `"idle"` and does not change `V6`.
- `A16` requires `V4` = `"idle"` and a last block with a pending batch. It
  adds `V3` to `V6`, sets `V3` to 0, and sets `V4` to `"flush_block_do"`.
- `A14` requires `V4` = `"flush_block_do"`. It writes `NULL` into the last
  block data at position `"write_idx"` and sets `V4` to
  `"flush_block_end"`.
- `A15` requires `V4` = `"flush_block_end"`. In the last block, it writes the
  `"pending"` value into data at position `"flush_idx"`, sets `"flush_idx"`
  to `"write_idx"`, and sets `"pending"` to `NULL`. It sets `V4` to
  `"idle"`.
- `A19` requires `V4` = `"idle"`, `V8` < `Count`, a last block with no space,
  a last block with no pending batch, and a free lock. It takes the lock and
  sets `V4` to `"push_next_block_locked"`. Thus, the producer appends no
  block after it sent all `Count` items.
- `A18` requires `V4` = `"push_next_block_locked"`. It appends a new block to
  the end of `V5` and sets `V4` to `"push_next_block_unlock"`.
- `A20` requires `V4` = `"push_next_block_unlock"`. It releases the lock and
  sets `V4` to `"idle"`.

Consumer steps for consumer `i`. "The current block" is the block in `V5` at
the consumer `"block_idx"`. "The shared read index" is the `"read_idx"` of
the current block.

- `A9(i)` requires consumer state `"idle"` and a shared read index less than
  `BlockSize` plus one. It copies the shared read index into the consumer
  `"read_idx"` and sets the consumer state to `"pop_check_value"`.
- `A4(i)` requires consumer state `"pop_check_value"`. It reads the current
  block data at the consumer `"read_idx"`. If that entry is `NULL`, `A4(i)`
  sets the consumer state to `"idle"` and the consumer `"read_idx"` to
  `NULL`. Otherwise, `A4(i)` sets the consumer state to `"pop_check_idx"`.
- `A3(i)` requires consumer state `"pop_check_idx"`. If the shared read index
  equals the consumer `"read_idx"`, the consumer wins. The winner adds 1 to
  `V7`, checks that the new `V7` equals the current block data entry at the
  consumer `"read_idx"`, subtracts 1 from `V6`, and sets the shared read
  index to the consumer `"read_idx"` plus 1. A loser changes none of `V7`,
  `V6`, and `V5`. In both cases, `A3(i)` sets the consumer state to `"idle"`
  and the consumer `"read_idx"` to `NULL`.
- `A7(i)` requires consumer state `"idle"`, a shared read index equal to
  `BlockSize` plus one, and a free lock. It takes the lock and sets the
  consumer state to `"next_block_locked"`.
- `A6(i)` requires consumer state `"next_block_locked"`. If the consumer
  `"block_idx"` is less than the length of `V5`, `A6(i)` adds 1 to the
  consumer `"block_idx"`. Otherwise, `A6(i)` keeps the `"block_idx"`. In both
  cases, `A6(i)` sets the consumer state to `"next_block_unlock"`.
- `A8(i)` requires consumer state `"next_block_unlock"`. It releases the lock
  and sets the consumer state to `"idle"`.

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
