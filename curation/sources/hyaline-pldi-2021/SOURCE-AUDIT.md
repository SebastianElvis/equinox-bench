# Hyaline source audit

## Identity

- Title: *Snapshot-Free, Transparent, and Robust Memory Reclamation for
  Lock-Free Data Structures*
- Authors: Ruslan Nikolaev and Binoy Ravindran
- Venue: PLDI 2021, pages 987–1002
- DOI: https://doi.org/10.1145/3453483.3454090
- arXiv: https://arxiv.org/abs/1905.07903
- Artifact: https://github.com/rusnikola/lfsmr
- Audited artifact revision: `64f944145184e8fb13c3ca12584f8f5ee7e6ff9c`
- Local paper SHA-256: `b00279686cccbc4eb4e5f149fc314155aba2892cc1ed5d8026e2c49d50aa1019`

## Rights

The paper is an author manuscript whose notice permits personal use but says
it is not for redistribution. It may remain in this private research
repository, but a public benchmark release must replace it with the DOI and
arXiv links unless a redistribution grant is established.

The artifact has no root license file. Files under `hyaline/` carry complete
BSD-2-Clause notices, and `hyaline/README.md` explicitly identifies the
Hyaline code as BSD-2-Clause. Only those file-scoped components may be
redistributed. The surrounding benchmark contains separately licensed and
unlicensed material and must not be treated as uniformly BSD-licensed.

## Source semantics

The strongest benchmark target is robust shared-slot Hyaline-S:

1. Each slot head combines the retired-list pointer and an active-thread
   reference count. `enter` atomically increments the count while returning a
   handle to the list position visible at entry.
2. Nodes accumulate in a local batch. Retiring the batch inserts it into every
   relevant slot and adjusts the batch reference count from snapshots of
   active-thread counts. `leave` traverses precisely the batches retired since
   its handle, and the last required decrement frees the batch.
3. Each allocated node records a birth era; the batch records the minimum
   birth era. `deref` monotonically raises the selected slot's access era.
   Retirement may skip an inactive slot or a slot whose access era is older
   than the batch minimum birth era.
4. Shared slots accumulate acknowledgements. After enough retirements, a slot
   occupied only by stalled threads is avoided. If all current slots become
   unusable, a directory adds a power-of-two block of slots; older blocks
   remain reachable.

The source states:

- Theorem 1: every Hyaline variant is reclamation-safe;
- Theorem 2: every Hyaline variant is lock-free with respect to CPU progress;
- Theorem 3: Hyaline and Hyaline-S have amortized `O(n/k)` reclamation cost;
- Theorem 4: Hyaline-1 and Hyaline-1S have `O(1)` reclamation cost; and
- Theorem 5: Hyaline-S and Hyaline-1S are robust against indefinitely stalled
  threads under the stated bounded-restart assumption for starved operations.

## Proposed finite abstraction

Use two or three clients, an initial pair of shared slots, one optional
resizing block, two bounded batches, and enough node identities to make the
minimum-birth calculation nontrivial. Keep active, paused, and indefinitely
stalled clients distinct. Model reference-count adjustment atomically, but
split enter, batch publication across slots, leave traversal, dereference
touch, acknowledgement, stalled-slot detection, and directory growth.

Required observables should include:

- per-slot head, active count, access era, acknowledgement count, and usability;
- per-client operation phase, chosen slot, entry handle, and last traversed
  batch;
- per-batch lifecycle, member set, minimum birth era, inserted-slot set,
  reference count, and reclaimed flag;
- allocation era, per-node birth era, global era, and directory size.

The finite task should check safety and aggregate progress. It must not claim
wait-freedom, bounded latency for a particular active client, or robustness
against a running-but-starved operation that can reserve unboundedly many
objects without the source's restart discipline.

## Initial distinguishing obligations

- increment the active count separately from taking the entry handle;
- omit one active slot when publishing a batch;
- seed a reference count from current rather than publication-time activity;
- let `leave` skip an intervening batch;
- reclaim when one active entrant has not acknowledged the batch;
- compute batch birth with maximum rather than minimum;
- skip a slot when `accessEra <= minBirth` rather than strictly older;
- return a dereferenced node before its access era is touched;
- treat a paused client as indefinitely stalled too early;
- reuse a stalled slot without acknowledgement evidence;
- grow the directory but make an old slot block unreachable; and
- claim per-client wait-freedom instead of lock-freedom.

Every retained mutant needs a machine-generated projected distinguishing
trace. Source performance bounds are explanatory only and are not v1 scoring
properties.

## Curation status

Source identity, artifact revision, file-scoped license, algorithms, and
theorem claims are audited. No oracle has been frozen. Independent
construction, exhaustive validation, trace/mutant evidence, source/model
review, and blind reconstruction remain required.
