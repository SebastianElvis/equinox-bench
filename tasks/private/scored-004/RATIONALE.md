## Summary

This expert task exercises a memory-reclamation design in which correctness is
distributed across entry handles, shared retirement lists, batch reference
counts, birth/access eras, stalled-thread evidence, and directory growth.

## Why selected

Those interacting mechanisms make it materially different from ordinary
hazard-pointer and epoch tasks, while remaining finitely model-checkable.

## Key semantic discriminators

The evaluator distinguishes atomic entry handles, publication-time entrant
snapshots, exact leave acknowledgement, minimum birth eras, strict skip
comparisons, per-held-batch protection records, evidence-based stalled-slot
detection, old-directory retention, and aggregate rather than per-client
progress.

## Provenance

The source is Nikolaev and Ravindran, “Snapshot-Free, Transparent, and Robust
Memory Reclamation for Lock-Free Data Structures,” PLDI 2021:

## References

- [DOI](https://doi.org/10.1145/3453483.3454090)
- [arXiv record](https://arxiv.org/abs/1905.07903)
- [authors' implementation](https://github.com/rusnikola/lfsmr/tree/64f944145184e8fb13c3ca12584f8f5ee7e6ff9c/hyaline)

The benchmark uses a newly authored finite abstraction and prose prompt. It
does not copy source code. The implementation repository has no root license;
only files under `hyaline/` bearing their own BSD-2-Clause notices are treated
as redistributable. The local paper copy is an author manuscript retained only
in this private research repository and must be replaced by links in a public
release.

Selection is provisional pending independent source/model review, lexical
leakage review, adjudication, and blind reconstruction.
