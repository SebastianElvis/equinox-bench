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

The candidate `Init` must admit the initial states described above. The
candidate `Next` must implement the transition relation described above.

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

Expose exactly these required names and signatures.

- Constants: `MARK_EXPIRED_ID`, `PROCESSES`
- Variables: `critical`, `dead`, `files`, `idx`, `pc`, `result_buffer`
- Actions: `Check_Stale(self)`, `Client(self)`, `Lease_Begin(self)`, `Mark_Expired`, `Release(self)`, `Rename_Loop(self)`, `Wait_For_Lock_0(self)`, `Wait_For_Lock_1(self)`, `Wait_For_Stale(self)`, `Wait_For_Stale_1(self)`
- Operators: `Already_Exists(files, n)`, `Cant_Reach_P_Processes`, `Everyone_Eventually_Gets_Lease_Or_Dies`, `Fairness`, `Init`, `Is_Expired(fs, idx)`, `Loop_Expiry`, `Move(fs, from, to)`, `Next`, `Next_With_Killing_And_Idling`, `No_Two_Files_With_Same_Id`, `Only_One_Alive_Critical`, `ProcSet`, `Remove_File(fs, id)`, `Someone_Always_Eventually_Gets_Lease_Or_All_Dead`, `Spec`, `Spec_With_Fairness`, `Symmetry_Permutations`, `Symmetry_Sets`

## Deliverables

Write executable `Solution.tla` in direct TLA+. Preserve atomic rename.
