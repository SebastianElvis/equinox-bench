# Natural-language formalization task

## Model

Model a semi-lock-free queue with one producer and a finite nonempty set of
consumers. The queue is an unbounded list of bounded blocks. The producer uses
the newest block. Consumers use the oldest block to which they are attached.
Normal operations inside a block are lock-free. The mutex is used only to add
a block or move a consumer to a later block.

The producer must send exactly `Count` numbered values. Each block has
`BlockSize` usable entries plus one boundary entry. `NULL` marks the visible
end of a block. `GARBAGE` marks storage that has not been made safe for a
consumer to observe.

## State

`V5` is a sequence of block records. Each block in `V5` is a record with
exactly the fields `"data"`, `"write_idx"`, `"read_idx"`, `"flush_idx"`, and
`"pending"`.

- The `"data"` field is a sequence of `BlockSize` plus one entries. Each entry
  is `NULL`, `GARBAGE`, or a sent value.
- The `"write_idx"` field holds the index of the next entry that the producer
  writes.
- The `"read_idx"` field holds the index of the next entry that a consumer
  claims.
- The `"flush_idx"` field holds the index of the `NULL` entry that ends the
  data visible to consumers.
- The `"pending"` field holds the first unpublished pending value, or `NULL`
  when the block has no pending value.

An empty block has `"write_idx"`, `"read_idx"`, and `"flush_idx"` equal to 1
and `"pending"` equal to `NULL`. Its first data entry is `NULL`, and every
other data entry is `GARBAGE`. The producer writes the new value of `V8` as
each sent value, so the sent values are 1 through `Count`.

`V6` is the separately maintained number of visible queued items. `V2` is the
mutex ownership count.

`V4` records the producer phase as one of these strings:

- `"idle"`: the producer runs no multi-phase operation.
- `"push_prepare"`: a normal push has incremented `V6` and must write the new
  `NULL` boundary.
- `"push_end"`: a normal push must write the value and advance the write and
  flush indexes.
- `"flush_block_do"`: a flush has moved the pending count into `V6` and must
  write the new `NULL` boundary.
- `"flush_block_end"`: a flush must publish the pending value, move the
  flush index to the write index, and clear the `"pending"` field.
- `"push_next_block_locked"`: the producer holds the mutex and must append a
  new block.
- `"push_next_block_unlock"`: the producer has appended a block and must
  release the mutex.

`V3` counts values written but not yet published. `V8` and `V7` count sent
and received values.

`V1` maps each consumer to a record with exactly the fields `"state"`,
`"block_idx"`, and `"read_idx"`. The `"block_idx"` field holds the index in
`V5` of the current block of the consumer. The `"read_idx"` field holds the
saved read index, or `NULL` when the consumer has no saved read index. The
`"state"` field holds one of these strings:

- `"idle"`: the consumer runs no multi-phase operation.
- `"pop_check_value"`: the consumer has saved the block read index and must
  check the indexed value.
- `"pop_check_idx"`: the consumer has seen a non-`NULL` value and must try
  to claim it.
- `"next_block_locked"`: the consumer holds the mutex and must move to the
  next block when it exists.
- `"next_block_unlock"`: the consumer must release the mutex.

Initially there is one empty block, all counters are zero, the mutex is free,
the producer is `"idle"`, and every consumer is `"idle"` at block 1 with
`"read_idx"` equal to `NULL`.

## Communication

The producer may publish one value directly or accumulate several pending
values and flush them together. One `NULL` entry must remain between visible
consumer data and unpublished producer data. Publishing updates the visible
queue count and the block indexes in the atomic phases defined below.

Each consumer reads the current block read index, observes the indexed value,
and then atomically claims the value only if the block read index is unchanged.
The consumer that succeeds increments `V7`, decrements `V6`, and
advances the block read index. The received sequence number must match the new
receive count.

## Transitions

Keep the exact source action boundaries. The newest block is the last block in
`V5`. The newest block is full when its `"write_idx"` equals `BlockSize` plus
one. Each step changes only the variables and fields that it names. Every
other variable and field stays unchanged.

`A10` is a normal push. It has three phases.

- `A23` starts only when `V4` is `"idle"`, `V8` is less than `Count`, the
  newest block is not full, and the newest block has no pending value. It
  adds 1 to `V6` and sets `V4` to `"push_prepare"`.
- `A22` starts only when `V4` is `"push_prepare"`. It writes `NULL` to the
  data entry of the newest block at `"write_idx"` plus one. It sets `V4` to
  `"push_end"`.
- `A12` starts only when `V4` is `"push_end"`. It adds 1 to `V8`. In the
  newest block, it writes the new `V8` to the data entry at the old
  `"flush_idx"`. It sets both `"write_idx"` and `"flush_idx"` to the old
  `"write_idx"` plus one. It sets `V4` to `"idle"`.

`A21` writes one unpublished value in one step. It starts only when `V4` is
`"idle"`, `V8` is less than `Count`, and the newest block is not full. It does
not need any condition on the pending value. It adds 1 to `V8` and adds 1 to
`V3`. When the newest block already has a pending value, `A21` writes the new
`V8` to the data entry at the old `"write_idx"`. When the newest block has no
pending value, `A21` stores the new `V8` in the `"pending"` field and writes no
data entry. In both cases, `A21` adds 1 to `"write_idx"` of the newest block.
`A21` does not change `V4` or `V6`.

`A13` publishes pending values. It has three phases.

- `A16` starts only when `V4` is `"idle"` and the newest block has a pending
  value. It does not need a condition on `V8`. It adds `V3` to `V6`, sets
  `V3` to 0, and sets `V4` to `"flush_block_do"`.
- `A14` starts only when `V4` is `"flush_block_do"`. It writes `NULL` to the
  data entry of the newest block at `"write_idx"`. It sets `V4` to
  `"flush_block_end"`.
- `A15` starts only when `V4` is `"flush_block_end"`. In the newest block, it
  writes the old `"pending"` value to the data entry at the old
  `"flush_idx"`, sets `"flush_idx"` to `"write_idx"`, and sets `"pending"` to
  `NULL`. It sets `V4` to `"idle"`.

`A17` appends a block. It has three phases.

- `A19` starts only when `V4` is `"idle"`, `V8` is less than `Count`, `V2` is
  0, the newest block is full, and the newest block has no pending value. It
  adds 1 to `V2` and sets `V4` to `"push_next_block_locked"`.
- `A18` starts only when `V4` is `"push_next_block_locked"`. It appends one
  empty block to `V5` and sets `V4` to `"push_next_block_unlock"`.
- `A20` starts only when `V4` is `"push_next_block_unlock"`. It subtracts 1
  from `V2` and sets `V4` to `"idle"`.

`A1(i)` is a consumer pop. It has three phases. In these phases, the current
block is the block of `V5` at the `"block_idx"` of consumer `i`, and the saved
index is the `"read_idx"` of consumer `i` in `V1`.

- `A9(i)` starts only when the consumer state is `"idle"` and the
  `"read_idx"` of the current block is at most `BlockSize`. It needs no other
  condition. It saves the `"read_idx"` of the current block as the saved index
  and sets the consumer state to `"pop_check_value"`.
- `A4(i)` starts only when the consumer state is `"pop_check_value"`. When the
  data entry of the current block at the saved index is `NULL`, it sets the
  consumer state to `"idle"` and the saved index to `NULL` in one step.
  Otherwise, it sets the consumer state to `"pop_check_idx"`.
- `A3(i)` starts only when the consumer state is `"pop_check_idx"`. When the
  `"read_idx"` of the current block equals the saved index, it adds 1 to
  `V7`, subtracts 1 from `V6`, and sets the `"read_idx"` of the current block
  to the saved index plus one. Otherwise, it changes no counter and no block.
  In both cases, it sets the consumer state to `"idle"` and the saved index to
  `NULL`.

`A5(i)` moves a consumer to the next block. It has three phases.

- `A7(i)` starts only when the consumer state is `"idle"`, `V2` is 0, and the
  `"read_idx"` of the current block equals `BlockSize` plus one. It does not
  need a next block to exist. It adds 1 to `V2` and sets the consumer state
  to `"next_block_locked"`.
- `A6(i)` starts only when the consumer state is `"next_block_locked"`. When
  the `"block_idx"` of the consumer is less than the length of `V5`, it adds
  1 to the `"block_idx"`. Otherwise, it keeps the `"block_idx"`. In both
  cases, it sets the consumer state to `"next_block_unlock"`.
- `A8(i)` starts only when the consumer state is `"next_block_unlock"`. It
  subtracts 1 from `V2` and sets the consumer state to `"idle"`.

`A11` is the disjunction of `A17`, `A13`, `A10`, and `A21`. `A2(i)` is the
disjunction of `A1(i)` and `A5(i)`. `Next` chooses either `A11` or `A2(i)` for
one consumer `i`.

## Faults

Do not model crashes, cancellation, memory allocation failure, corrupted
values, weak memory, or mutex failure. Scheduling and read races are modeled
by nondeterministic interleaving of the source action phases.

## Fairness

`Spec` permits stuttering. It uses strong fairness for `A11` and weak
fairness for every consumer's `A2(i)` action.

## Properties

`O27` keeps all block indexes within the boundary and keeps
`V6` nonnegative. `O16` keeps each consumer on an existing
block and prevents a saved consumer read from observing `GARBAGE`.
`O22` requires `V2` to be zero or one. `O36` is
their conjunction.

`O35` states that eventually and permanently all `Count` values
have been sent and received and the visible queue size is zero.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `BlockSize`, `ConsumerIDs`, `Count`, `GARBAGE`, `NULL`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`
- Actions: `A1(i)`, `A10`, `A11`, `A12`, `A13`, `A14`, `A15`, `A16`, `A17`, `A18`, `A19`, `A2(i)`, `A20`, `A21`, `A22`, `A23`, `A3(i)`, `A4(i)`, `A5(i)`, `A6(i)`, `A7(i)`, `A8(i)`, `A9(i)`
- Operators: `Init`, `Next`, `O1(v, s)`, `O10(v, s)`, `O11(i, v, s)`, `O12(i, v, s)`, `O13`, `O14`, `O15`, `O16`, `O17`, `O18`, `O19`, `O2(s)`, `O20`, `O21`, `O22`, `O23`, `O24`, `O25`, `O26`, `O27`, `O28(v, b)`, `O29(i, v, b)`, `O3(s)`, `O30(v, b)`, `O31(v, b)`, `O32(v, b)`, `O33(v, b)`, `O34(v, b)`, `O35`, `O36`, `O4(i, v, s)`, `O5(i, v, s)`, `O6(v, s)`, `O7(i, v, s)`, `O8(v, s)`, `O9(v, s)`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
Preserve the exact observable names and action parameters. Auxiliary helpers
are allowed.
