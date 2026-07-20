# Source and licensing audit

## Bibliographic record

- Paper: Kåre von Geijer, Philippas Tsigas, Elias Johansson, and Sebastian
  Hermansson, *Balanced Allocations over Efficient Queues: A Fast Relaxed FIFO
  Queue*, PPoPP 2025.
- Publication DOI: https://doi.org/10.1145/3710848.3710892
- Author-hosted paper:
  https://karevongeijer.com/research/balanced-allocations-over-efficient-queues.pdf
- Artifact DOI: https://doi.org/10.5281/zenodo.14591707
- Local research copy:
  `docs/related-work/2025-von-geijer-et-al-balanced-relaxed-fifo-ppopp.pdf`
- Local SHA-256:
  `7872cf20f6cb3e155f00f4ca0c808326d88cceaf849fbc1ee4d08454293860fc`

## Semantic audit

Algorithm 1 requires exact component `EnqCount`, `DeqCount`, and `EnqVersion`
interfaces. It selects an enqueue component by minimum `EnqCount` and a
dequeue component by minimum `DeqCount`. On a sampled empty dequeue, its
`DoubleCollect` captures enqueue versions while trying every component, then
returns empty only if the versions remain unchanged.

The source defines rank error as the number of earlier-enqueued items still
present when an item is removed. The finite task directly records that
quantity. It does not convert the source's high-probability asymptotic theorem
into an unsupported deterministic bound.

The paper recommends randomizing the component at which a fallback scan starts
to avoid bias. The benchmark uses the public numeric order beginning at zero;
this preserves the empty-linearization argument and keeps the bounded trace
API deterministic, but narrows fallback return order and is not a performance
model of randomized scan starts. Admission is specifically for this
paper-derived deterministic-scan variant, not for the full randomized d-CBO
behavior set.

## Admission rubric

- Operational completeness: 3/3 (explicit pseudocode and sub-queue contract).
- Semantic richness: 3/3 (dual choice metrics, relaxed rank, double collect).
- Bounded modelability: 3/3 (finite items and exact atomic components).
- Oracle evidence: 3/3 (paper definitions, proof boundary, archival artifact).
- Contamination resistance: 2/3 (public algorithm, but no public TLA+ model).
- Total: 14/15, above the 12/15 admission threshold.

## Rights boundary

The author-hosted ACM paper carries a personal/classroom copying notice. The
Zenodo artifact declares GPL-2.0-only. Neither paper prose nor artifact source
is redistributed inside this task. The operational prompt, oracle, checks,
traces, and mutants are independent new benchmark material under CC BY 4.0.
The local paper remains in `docs/related-work` with its separate rights record.
