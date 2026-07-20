# Independent model review: balanced-relaxed-fifo

Reviewer class: Expert-B-style **AI model review**, not human expert review.

Review date: 2026-07-20.

Status: source-faithful at the declared abstraction boundary. Machine evidence
is maintained separately in
`curation/mutants/balanced-relaxed-fifo/MACHINE-AUDIT.md`; scored-release
anonymization remains required.

## Evidence inspected

- the complete local 14-page PPoPP 2025 paper,
  `docs/related-work/2025-von-geijer-et-al-balanced-relaxed-fifo-ppopp.pdf`,
  whose SHA-256 is
  `7872cf20f6cb3e155f00f4ca0c808326d88cceaf849fbc1ee4d08454293860fc`;
- Algorithm 1, Definition 4.2, Theorems 4.6--4.9, the implementation
  discussion, and the artifact appendix;
- Zenodo record 14591707 metadata and the 22.8 KB
  `relaxed-queue-simulations.zip` evidence archive;
- the prompt, task manifest, oracle, hidden checks, 40 trace descriptions,
  14 mutant specifications and concrete mutant modules, direct submission,
  PlusCal algorithm, and static translation/adapter source shape.

The source-faithfulness findings below remain an Expert-B-style static
semantic review. Subsequent machine validation is deliberately recorded in a
separate evidence file so that updating run metadata does not change the
digested task package.

## Source-faithfulness findings

### Accepted semantics

1. **Operation-count selection is faithful.** `Enqueue` minimizes the exact
   successful enqueue count over two samples, and `StartDequeue` minimizes the
   exact successful nonempty-dequeue count. Samples may repeat and tied
   minima remain nondeterministic. This is a sound finite abstraction of
   Algorithm 1's random sampling with replacement and `argmin`.
2. **Component behavior is faithful.** Every modeled component is a strict
   FIFO, and only its head may be removed. Exact counters instantiate the
   paper's more general component interface, which permits bounded
   approximation only for concurrent implementations.
3. **Rank observation is faithful.** `rankAtRemoval` counts older enqueued
   items that remain live at the removal linearization point, matching
   Definition 4.2. The task correctly permits positive rank and does not turn
   the paper's high-probability asymptotic result into a deterministic bound.
4. **Empty detection preserves the essential proof obligation.** A sampled
   miss cannot return empty. The model captures a version before trying each
   component, validates every captured version, and restarts after a change.
   An enqueue after an earlier validation may coexist with a valid empty
   return because the return can linearize before that enqueue, as in the
   paper's double-collect argument.
5. **The liveness boundary is honest.** `has_liveness: false`,
   `Liveness == TRUE`, zero fairness lassos, and no fairness assumptions are
   appropriate because the model omits the component-level lock-free
   implementation and the finite-change premise used by Theorem 4.9.
   Probabilistic rank/delay claims are also correctly excluded.

### Declared abstraction with a release caveat

The paper recommends beginning the fallback scan at a random component to
avoid sub-queue bias. Its compact sequential artifact instead continues
round-robin from the sampled component. This task fixes the scan at numeric
component zero. That specialization preserves the empty-linearization
argument but narrows which item can be returned when several components are
nonempty. It is acceptable only as the explicitly declared deterministic-scan
benchmark variant; it must not be described as the full set of d-CBO
behaviors. A future source-complete variant should expose a nondeterministic
scan start and add witnesses that distinguish the resulting return orders.

The model also permits only one split top-level dequeue at a time while
allowing enqueues to interleave with both empty-detection passes. This is
clearly disclosed and is suitable for isolating the enqueue race, but it does
not claim to model arbitrary overlapping dequeue operations.

## Static defects corrected during review

1. The `dequeue-by-length` mutant chose the *shortest* sampled component,
   whereas the paper's earlier length-balanced queue chooses a longest
   component for dequeue. The comparator and its dedicated distinguishing
   trace now encode the correct plausible error.
2. The enqueue-count and length-based dequeue mutants previously shared a
   witness that could not distinguish both metrics. They now have separate
   witnesses while retaining exactly 20 negative traces.
3. The `strict-global-fifo` mutant constrained only `StartDequeue`, leaving
   the fallback `CollectStep` able to remove a positive-rank item. The same
   rank-zero guard now covers both removal paths.
4. The rank mutant and prose described "computing after removal" as a
   semantic error. Removing the selected item does not change the set of
   *older* live items, so that timing is not distinguishing. The retained
   concrete mutant is now accurately documented as an off-by-one downward
   adjustment.
5. `HiddenSafety` did not independently check exact historical recorded
   ranks, stamp freshness/uniqueness, or the `nextStamp` count. It now derives
   the expected rank from stamps plus the dequeue order and checks these
   lifecycle obligations.
6. The length-based enqueue mutant now retains the source model's sample
   domain guards; only its intended selection metric differs.

## Witness and mutant review

- The file contains exactly 20 positive and 20 negative witnesses.
- Positive witnesses cover repeated sampling, both tie choices, intra-queue
  FIFO, ranks one and two, both initial-dequeue outcomes, both collect
  outcomes, validation, restart, stable empty return, and enqueue races in
  each pass.
- Negative witnesses cover identity reuse, sample membership and domain,
  both wrong selection metrics, mode/cursor errors, premature empty returns,
  stale validation, strict-FIFO over-specification, and incorrect rank.
- Fourteen concrete mutant directories exist. After the static corrections,
  each changes a specific semantic obligation rather than only its metadata.

The serial replay audit later admitted all 20 positive witnesses and rejected
all 20 negative witnesses without a timeout. Full scorer runs also rejected
all 14 concrete mutants without a timeout. Exact result and digest records
belong to the external machine-audit file.

## PlusCal interface review

The PlusCal source uses distinct `PCEnqueue`, `PCStartDequeue`,
`PCCollectStep`, and `PCValidateStep` single-loop process actions, with
PC-prefixed loop labels and process identifiers that injectively encode the
required action parameters. During this static-only review, a source-shaped
translation and four transparent adapters were checked in:

| Public action | Generated label call |
|---|---|
| `Enqueue(a,b,q,item)` | `PCEnqueue(<<"enqueue",a,b,q,item>>)` |
| `StartDequeue(a,b,q)` | `PCStartDequeue(<<"dequeue",a,b,q>>)` |
| `CollectStep(q)` | `PCCollectStep(<<"collect",q>>)` |
| `ValidateStep(q)` | `PCValidateStep(<<"validate",q>>)` |

Each adapter body is exactly one generated-label call. Distinct string tags
separate the four process families, tuple arity separates their shapes, and
the remaining tuple fields preserve every public parameter in order.
Therefore the encodings are total and injective over the finite public
domains, and the adapters add no guard, choice, update, or fairness.

The checked-in translation section was subsequently regenerated with the
pinned TLA+ Tools 1.7.4 PlusCal translator. SANY, the evaluator API audit, and
complete direct/PlusCal local scoring passed. Exact state-count parity and
container evidence belong to the external machine-audit file.

## Contamination and rights

The prompt does not contain a citation, theorem number, TLA+ fragment, or the
`d-CBO` name. Its combination of "operation-based two-choice", separate
enqueue/dequeue counters, and versioned double collect is nevertheless
searchable. More importantly, the current task ID
`balanced-relaxed-fifo` and lineage `d-choice-balanced-operations-queue`
reveal the source family. Before scored release, the packaging layer must
replace these user-visible identifiers with opaque IDs and keep provenance
private. The exact exclusion contract is recorded in `private/DELIVERY.md`.
This is a release blocker until the redacted-view integration test passes,
not an oracle-semantic defect.

Zenodo API metadata for record 14591707 declares `gpl-2.0`; the indexed
simulation checksum matches the record. The paper carries its ACM
personal/classroom-copying notice. No artifact file or paper prose is copied
into this task package. The newly authored prompt, oracle, witnesses, checks,
and mutants may therefore use the benchmark's CC BY 4.0 license without
creating a claim that GPL artifact code was relicensed. The artifact remains
evidence only.

## Admission decision

Approve the semantics for the declared fixed-scan, single-split-dequeue finite
abstraction. Machine admission is controlled by the external machine-audit
record and final validator output, not by this static review. Scored release
still requires the packaging layer to hide the descriptive task and lineage
identifiers.
