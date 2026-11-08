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

`V1` is initially either slot index. `V2` is the two-slot shared
buffer. Both slots initially contain an object whose cells are zero. `V3` is
the shared control record with fields `"idx"`, `"newdata"`, and `"busy"`.
The `"idx"` field holds a slot index, and the other two fields hold booleans.
It initially selects `V1` and has both flags false. `V4` starts at zero and
records the last complete value produced by the writer.

The generated process-control map is `V5`. Its domain is the two process
identifiers `"reader"` and `"writer"`. Each entry holds the control label of
the next step of that process.

- The reader labels are `"ReaderOuterLoop"` (iteration start, `A1`),
  `"ReaderLoadIndex"` (load of the control record, `A2`),
  `"ReaderCheckNewData"` (test of the new-data flag, `A3`), `"ReaderCASPrep"`
  (compare-and-swap preparation, `A4`), `"ReaderCAS"` (compare-and-swap,
  `A5`), `"ReaderReadDataLoop"` (one cell read, `A6`), and
  `"ReaderAfterReadData"` (checks after the copy, `A7`).
- The writer labels are `"WriterOuterLoop"` (iteration start, `A8`),
  `"WriterLoadIdx"` (load of the index and set of the busy flag, `A9`),
  `"WriterWriteDataLoop"` (one cell write, `A10`), and
  `"WriterAfterWriteData"` (publication of the object, `A11`).
- The label `"Done"` means that the process finished all iterations.

Initially, the reader is at `"ReaderOuterLoop"` and the writer is at
`"WriterOuterLoop"`. A process moves to `"Done"` when its iteration start finds
that the outer-loop counter exceeds `kTotalIterationsCount`.

The reader locals are `V6`,
`V7`, `V8`, `V9`,
`V10`, `V11`, and
`V12`. After the reader loads or prepares a value, `V6` and `V7` hold
records with the same three fields as `V3`. The writer locals are `V13`,
`V14`, and `V15`. Both outer-loop indexes start at one, and the reader's
and writer's maximum values start at zero. Other locals start with
`defaultInitValue`.

`O1(value)` builds an object of `kObjectSize` equal cells.
`O2(index)` maps either slot index to the other. `O3(data)`
holds exactly when every cell of the object has the same value.

## Shared-memory interaction

At the start of a reader iteration, reset its cell index and local object, clear
its new-data observation, and advance its outer-loop counter. The reader then
loads the shared control record into `V6`.

If the loaded record says that new data exists, prepare a compare-and-swap by
clearing the local busy field. Build `V7` by flipping the selected
index and clearing both flags. If the shared record no longer equals the
prepared current value, reload it and repeat the preparation. Otherwise,
atomically install `V7`, retain that value in `V6`, and record
that new data was obtained.

The reader reads the slot opposite `V6.idx`, one cell per step. Before
each cell read, the shared slot must not be torn. After all cells have been
copied, the local object must not be torn. If the reader obtained new data,
every copied cell must be greater than `V12`, after which the
first copied cell becomes the new reader maximum.

At the start of a writer iteration, advance its outer-loop counter and reset
its cell index. The writer loads the selected index into `V13` while setting
the shared busy flag. It then writes one cell at a time into that slot. Every
cell receives one more than `V4`. After the object is complete,
the writer clears the busy flag, sets the new-data flag, and increments its
maximum value.

## Transitions

Preserve the exact generated reader label actions:
`A1`, `A2`, `A3`, `A4`,
`A5`, `A6`, and `A7`. Their disjunction
is the top-level action `O6`.

Preserve the exact generated writer label actions: `A8`,
`A9`, `A10`, and `A11`. Their
disjunction is the top-level action `O7`.

`A12` is enabled after both process-control entries are done and leaves
all variables unchanged. `Next` chooses `O6`, `O7`, or `A12`.

## Faults

There are no crashes, dropped operations, extra readers or writers, or weak
memory effects. Interleaving occurs only at the source action boundaries. The
cell-by-cell copies make torn access observable, but torn access is an
assertion failure rather than an allowed fault behavior.

## Fairness

Apply weak fairness separately to `O6` and `O7`. Ordinary stuttering is
allowed. `A12` supplies an explicit stuttering step after both
processes finish.

## Properties

Preserve the three source assertions:

- before every shared cell read, the selected shared slot is not torn;
- after the copy, the reader's local object is not torn;
- whenever the reader reports that it obtained new data, every copied cell is
  strictly newer than the greatest value that reader previously accepted.

Expose `O8`, which states that both processes eventually reach their
done control state. The source configuration checks `Spec`; it does not add
`O8` as a separate configured property.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `defaultInitValue`, `kObjectSize`, `kTotalIterationsCount`
- Variables: `V1`, `V10`, `V11`, `V12`, `V13`, `V14`, `V15`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1`, `A10`, `A11`, `A12`, `A2`, `A3`, `A4`, `A5`, `A6`, `A7`, `A8`, `A9`
- Operators: `Init`, `Next`, `O1(value)`, `O2(index)`, `O3(data)`, `O5`, `O8`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
Preserve the exact observable names and action parameters. Auxiliary helpers
are allowed.
