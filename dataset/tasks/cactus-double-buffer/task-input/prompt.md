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

The slot indexes are `1` and `2`. `V1` is initially either slot index, and
no action changes `V1`. `V2` is the shared buffer. It is a two-element
sequence of objects, and `V2[k]` is the object in slot `k`. An object is a
sequence of `kObjectSize` cells with the cell indexes `1` to `kObjectSize`.
Both slots initially contain an object whose cells are zero. `V3` is the shared
control record with fields `"idx"`, `"newdata"`, and `"busy"`. The `"idx"`
field holds a slot index, and the other two fields hold booleans. It initially
selects `V1` and has both flags false. `V4` starts at zero and records the last
complete value produced by the writer.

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
`"WriterOuterLoop"`. Each action is enabled only when the entry of its process
in `V5` holds its own label.

The reader locals have these roles:

- `V6` is the current control value of the reader.
- `V7` is the new control value that the reader prepares.
- `V8` is the reader cell index.
- `V9` is the reader local object.
- `V10` is the reader outer-loop counter.
- `V11` is the reader new-data observation.
- `V12` is the reader maximum value.

After the reader loads or prepares a value, `V6` and `V7` hold records with the
same three fields as `V3`.

The writer locals have these roles:

- `V13` is the slot index that the writer loaded.
- `V14` is the writer cell index.
- `V15` is the writer outer-loop counter.

Both outer-loop counters `V10` and `V15` start at one. The reader maximum `V12`
starts at zero. All other locals (`V6`, `V7`, `V8`, `V9`, `V11`, `V13`, and
`V14`) start with `defaultInitValue`.

`O1(value)` builds an object of `kObjectSize` cells that all hold `value`.
`O2(index)` maps slot `1` to slot `2` and every other index to slot `1`.
`O3(data)` holds exactly when every cell of the object has the same value.

## Shared-memory interaction

Each step below is one action. A step changes only the variables that it
names and the entry of its own process in `V5`.

`A1` starts a reader iteration. If `V10` is at most `kTotalIterationsCount`,
`A1` sets `V8` to `1`, sets `V9` to `O1(0)`, sets `V11` to `FALSE`, increases
`V10` by one, and moves to `"ReaderLoadIndex"`. Otherwise, `A1` only moves the
reader to `"Done"`.

`A2` copies `V3` into `V6` and moves to `"ReaderCheckNewData"`.

`A3` changes only the reader label. If `V6.newdata` is `TRUE`, `A3` moves to
`"ReaderCASPrep"`. Otherwise, `A3` moves directly to `"ReaderReadDataLoop"`.

`A4` prepares a compare-and-swap. It sets `V6` to a record with the same
`"idx"` and `"newdata"` fields and a `"busy"` field of `FALSE`. In the same
step, it sets `V7` to `[idx |-> O2(i), newdata |-> FALSE, busy |-> FALSE]`,
where `i` is the `"idx"` field of the new `V6`. `A4` then moves to
`"ReaderCAS"`.

`A5` compares `V3` with `V6`. If `V3` differs from `V6`, `A5` copies `V3` into
`V6` and moves back to `"ReaderCASPrep"` in the same step. This path does not
go back to `A2` or `A3`. If `V3` equals `V6`, `A5` sets both `V3` and `V6` to
`V7`, sets `V11` to `TRUE`, and moves to `"ReaderReadDataLoop"`.

`A6` reads the slot `O2(V6.idx)`, which is opposite `V6.idx`. If `V8` is at
most `kObjectSize`, `A6` first asserts that this shared slot is not torn. It
then copies cell `V8` of that slot into cell `V8` of `V9`, increases `V8` by
one, and stays at `"ReaderReadDataLoop"`. If `V8` is greater than
`kObjectSize`, `A6` takes one separate step. That step changes only the reader
label, to `"ReaderAfterReadData"`.

`A7` asserts that `V9` is not torn. It also asserts that, if `V11` is `TRUE`,
every cell of `V9` is greater than `V12`. If `V11` is `TRUE`, `A7` sets `V12`
to cell `1` of `V9`. Otherwise, `V12` does not change. `A7` then moves back to
`"ReaderOuterLoop"`.

`A8` starts a writer iteration. If `V15` is at most `kTotalIterationsCount`,
`A8` increases `V15` by one, sets `V14` to `1`, and moves to
`"WriterLoadIdx"`. Otherwise, `A8` only moves the writer to `"Done"`.

`A9` copies `V3.idx` into `V13` and sets `V3.busy` to `TRUE` in the same step.
It then moves to `"WriterWriteDataLoop"`.

`A10` writes the slot `V13`. If `V14` is at most `kObjectSize`, `A10` sets
cell `V14` of slot `V13` in `V2` to `V4 + 1`, increases `V14` by one, and stays
at `"WriterWriteDataLoop"`. If `V14` is greater than `kObjectSize`, `A10` takes
one separate step. That step changes only the writer label, to
`"WriterAfterWriteData"`.

`A11` sets `V3.busy` to `FALSE` and `V3.newdata` to `TRUE` in one step. It
keeps `V3.idx`. It also increases `V4` by one and moves back to
`"WriterOuterLoop"`.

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
