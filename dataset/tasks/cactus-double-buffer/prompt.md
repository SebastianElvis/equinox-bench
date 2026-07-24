# Natural-language formalization task

## Model

Model a single-reader, single-writer double buffer for communication between a
real-time writer and a non-real-time reader. Two data slots hold fixed-size
objects. A shared atomic control record selects the writer's slot and records
whether new data exists and whether a write is busy.

The writer is modeled as wait-free and the reader as lock-free. Copying an
object is not atomic. Each object cell is read or written in a separate step so
that a bad interleaving could expose a torn object. Both processes repeat a
finite number of times to make exhaustive checking possible.

Use `kTotalIterationsCount` as the iteration bound and `kObjectSize` as the
number of cells in each object. Preserve `defaultInitValue`, which initializes
generated local state that has not yet been assigned by a process.

## State

`kStartingIdx` is initially either slot index. `g_slots` is the two-slot shared
buffer. Both slots initially contain an object whose cells are zero. `g_idx` is
the shared control record with fields `idx`, `newdata`, and `busy`; it initially
selects `kStartingIdx` and has both flags false. `hWriterMaximumData` starts at
zero and records the last complete value produced by the writer.

The generated process-control map is `pc`. The reader locals are `r_current`,
`r_new_value`, `r_data_read_i`, `r_local_data`,
`hReaderOuterLoopIdx`, `hReaderGotNewData`, and
`hReaderMaximumData`. The writer locals are `w_idx`, `w_data_write_i`, and
`hWriterOuterLoopIdx`. Both outer-loop indexes start at one, and the reader's
and writer's maximum values start at zero. Other locals start with
`defaultInitValue`.

`ObjectWithValue(value)` builds an object of `kObjectSize` equal cells.
`FlipIndex(index)` maps either slot index to the other. `DataIsNotTorn(data)`
holds exactly when every cell of the object has the same value.

## Shared-memory interaction

At the start of a reader iteration, reset its cell index and local object, clear
its new-data observation, and advance its outer-loop counter. The reader then
loads the shared control record into `r_current`.

If the loaded record says that new data exists, prepare a compare-and-swap by
clearing the local busy field. Build `r_new_value` by flipping the selected
index and clearing both flags. If the shared record no longer equals the
prepared current value, reload it and repeat the preparation. Otherwise,
atomically install `r_new_value`, retain that value in `r_current`, and record
that new data was obtained.

The reader reads the slot opposite `r_current.idx`, one cell per step. Before
each cell read, the shared slot must not be torn. After all cells have been
copied, the local object must not be torn. If the reader obtained new data,
every copied cell must be greater than `hReaderMaximumData`, after which the
first copied cell becomes the new reader maximum.

At the start of a writer iteration, advance its outer-loop counter and reset
its cell index. The writer loads the selected index into `w_idx` while setting
the shared busy flag. It then writes one cell at a time into that slot. Every
cell receives one more than `hWriterMaximumData`. After the object is complete,
the writer clears the busy flag, sets the new-data flag, and increments its
maximum value.

## Transitions

Preserve the exact generated reader label actions:
`ReaderOuterLoop`, `ReaderLoadIndex`, `ReaderCheckNewData`, `ReaderCASPrep`,
`ReaderCAS`, `ReaderReadDataLoop`, and `ReaderAfterReadData`. Their disjunction
is the top-level action `reader`.

Preserve the exact generated writer label actions: `WriterOuterLoop`,
`WriterLoadIdx`, `WriterWriteDataLoop`, and `WriterAfterWriteData`. Their
disjunction is the top-level action `writer`.

`Terminating` is enabled after both process-control entries are done and leaves
all variables unchanged. `Next` chooses `reader`, `writer`, or `Terminating`.

## Faults

There are no crashes, dropped operations, extra readers or writers, or weak
memory effects. Interleaving occurs only at the source action boundaries. The
cell-by-cell copies make torn access observable, but torn access is an
assertion failure rather than an allowed fault behavior.

## Fairness

Apply weak fairness separately to `reader` and `writer`. Ordinary stuttering is
allowed. `Terminating` supplies an explicit stuttering step after both
processes finish.

## Properties

Preserve the three source assertions:

- before every shared cell read, the selected shared slot is not torn;
- after the copy, the reader's local object is not torn;
- whenever the reader reports that it obtained new data, every copied cell is
  strictly newer than the greatest value that reader previously accepted.

Expose `Termination`, which states that both processes eventually reach their
done control state. The upstream configuration checks `Spec`; it does not add
`Termination` as a separate configured property.

## Observable Interface

Expose exactly:

- Constants: `kTotalIterationsCount`, `kObjectSize`, `defaultInitValue`
- Variables: `kStartingIdx`, `g_slots`, `g_idx`, `hWriterMaximumData`, `pc`,
  `r_current`, `r_new_value`, `r_data_read_i`, `r_local_data`,
  `hReaderOuterLoopIdx`, `hReaderGotNewData`, `hReaderMaximumData`, `w_idx`,
  `w_data_write_i`, `hWriterOuterLoopIdx`
- Required reader actions: `ReaderOuterLoop`, `ReaderLoadIndex`,
  `ReaderCheckNewData`, `ReaderCASPrep`, `ReaderCAS`,
  `ReaderReadDataLoop`, `ReaderAfterReadData`
- Required writer actions: `WriterOuterLoop`, `WriterLoadIdx`,
  `WriterWriteDataLoop`, `WriterAfterWriteData`
- Required terminal action: `Terminating`
- Helpers and core operators: `ObjectWithValue(value)`, `FlipIndex(index)`,
  `DataIsNotTorn(data)`, `vars`, `ProcSet`, `reader`, `writer`, `Init`,
  `Next`, `Spec`, `Termination`

The exact finite source configuration sets `kTotalIterationsCount` to three,
sets `kObjectSize` to two, and assigns `defaultInitValue` to its own model
value. Do not change this scope.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.
Preserve the exact observable names and action parameters. Auxiliary helpers
are allowed.

## Source record
This prompt is grounded only in cactus-rt's pinned
[double-buffer model](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/tla/double_buffer/original/double_buffer.tla),
[exact finite configuration](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/tla/double_buffer/original/double_buffer.cfg),
[matching implementation header](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/include/cactus_rt/experimental/lockless/spsc/realtime_writable_value.h),
and [project documentation](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/README.md#real-time-safe-inter-thread-communication).
