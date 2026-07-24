# Natural-language formalization task

## Model

Model clients `PROCESSES` competing for a lease represented by files in a
shared filesystem. A distinguished expiry process `MARK_EXPIRED_ID` marks
stale leases. Lease acquisition uses exclusive file creation and atomic
rename rather than a shared lock variable.

## State

`files` is a sequence/set-like filesystem state containing file identity,
owner/index, and expiry metadata. `pc` records each client and expiry
process's control location. `result_buffer` stores filesystem-operation
results; `critical` records lease holders; `dead` records killed clients; and
`idx` generates attempt identities.

## Communication

Clients coordinate only through filesystem operations: create, observe,
remove, and atomic move/rename. Operation results are returned through
`result_buffer`.

## Transitions

A client begins a new indexed lease attempt, tries to create its lock file,
checks whether an existing file is stale, waits/retries when necessary, and
uses a rename loop to atomically replace an expired lease. On success it
enters `critical`, later releases and removes its file. The expiry process
nondeterministically marks an eligible file expired. The killing/idling
variant may mark clients dead or suppress their progress.

The candidate `Init` must admit the same initial states as the source `Init`.
The candidate `Next` must implement the same transition relation as the source
`Next`.

## Faults

Clients may die at arbitrary control locations in the killing variant.
Filesystem primitives retain their modeled atomicity.

## Fairness

`Spec` has no fairness. `Spec_With_Fairness` applies the source weak-fairness
conditions to live clients and the expiry process.

## Properties

Require `Only_One_Alive_Critical`, `No_Two_Files_With_Same_Id`,
`Cant_Reach_P_Processes`, `Everyone_Eventually_Gets_Lease_Or_Dies`, and
`Someone_Always_Eventually_Gets_Lease_Or_All_Dead`.

## Observable Interface

Expose exactly:

- Constants: `MARK_EXPIRED_ID`, `PROCESSES`
- Variables: `pc`, `files`, `result_buffer`, `critical`, `dead`, `idx`
- Actions: `Lease_Begin(self)`, `Wait_For_Lock_0(self)`,
  `Check_Stale(self)`, `Wait_For_Stale(self)`, `Wait_For_Lock_1(self)`,
  `Wait_For_Stale_1(self)`, `Rename_Loop(self)`, `Release(self)`,
  `Loop_Expiry`, `Mark_Expired`
- Operators: `Remove_File(fs, id)`, `Is_Expired(fs, idx)`,
  `Already_Exists(files, n)`, `Move(fs, from, to)`, `Client(self)`, `Init`,
  `Next`, `Next_With_Killing_And_Idling`, `Fairness`, `Spec`,
  `Spec_With_Fairness`, `Cant_Reach_P_Processes`,
  `Only_One_Alive_Critical`, `No_Two_Files_With_Same_Id`,
  `Everyone_Eventually_Gets_Lease_Or_Dies`,
  `Someone_Always_Eventually_Gets_Lease_Or_All_Dead`

## Deliverables

Write executable `Solution.tla` or PlusCal, preserving atomic rename.

## Source record
Grounded in DFINITY's pinned [file-based lease specification](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/file_based_lease/Lease.tla).
