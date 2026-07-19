# Lossy Hinted-Handoff Register

The public prompt is at version 1.3. It explicitly fixes the executable type
aliases, field names, and domains of every record that appears inside the
observable `store`, `hints`, and `network` values. This prevents a hidden
evaluator from mistaking a reasonable record-field alias for a protocol error.

## Summary

This task asks an agent to reconstruct a one-key, Dynamo-style replicated
register from structured prose. It composes sloppy read/write quorums, vector
clocks and sibling preservation, hinted handoff, crash-recovery persistence,
lossy unordered messages, explicit idempotent retries, and read repair.

The logical home target of a write is deliberately distinct from the actual
fallback holder. Quorums count distinct actual holders, while persistent hints
remember the logical home to which a version must eventually be handed back.

## Why selected

Each mechanism is familiar in isolation, but their composition creates
corner cases that shallow TLA+ models commonly miss.

## Key semantic discriminators

- two unavailable home targets cannot manufacture two acknowledgements from
  one fallback holder;
- a lost handoff acknowledgement must retain the hint, and retry must be
  idempotent;
- vector-clock dominance removes obsolete versions while incomparable
  siblings survive writes, reads, handoff, and repair;
- crashes preserve both ordinary versions and pending hints;
- an undelivered hint remains durable even if its payload is later dominated
  and pruned from the fallback holder's ordinary sibling set;
- arbitrary loss and permanent quorum loss make unconditional liveness false,
  so progress is required only after an eventually permanent up quorum.

This makes the task substantially harder than merely encoding a quorum
register or obtaining a successful TLC run.

## Provenance

This is an artifact-informed newly authored oracle. The source lineage and
licensing boundaries were audited before the task semantics were frozen.

## References

- DeCandia et al., “Dynamo: Amazon's Highly Available Key-value Store,” SOSP
  2007: [author-hosted PDF](https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf)
  and [ACM record](https://dl.acm.org/doi/10.1145/1294261.1294281). The exact
  audited PDF is archived locally as
  `docs/related-work/Dynamo_Amazons_Highly_Available_Key_Value_Store_SOSP_2007.pdf`.
- Pinned official TLA+ Examples repository, commit
  `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`,
  [`specifications/VoldemortKV`](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/VoldemortKV).
- The official index points to Murat Demirbas's PlusCal examples, pinned here
  at commit `559f4b1e1956999fe8751acc3720b671822d21f8`:
  [`VoldemortKV`](https://github.com/muratdem/PlusCal-examples/tree/559f4b1e1956999fe8751acc3720b671822d21f8/VoldemortKV).

## License audit

The pinned TLA+ Examples repository declares MIT for its examples. The linked
`VoldemortKV/README.md` in `muratdem/PlusCal-examples` also explicitly declares
MIT, although GitHub exposes no repository-level SPDX license metadata. The
linked specifications are used only as artifact-informed lineage evidence:
this task does not redistribute or adapt their TLA+ text. The prompt, fact
sheet, hidden oracle, and evaluator evidence are newly authored. The prompt is
CC BY 4.0; new oracle and harness artifacts follow the benchmark's Apache-2.0
code policy.

The Dynamo PDF was fetched over anonymous HTTPS from the author-hosted URL for
source auditing only; its SHA-256 is
`5cacd624cd7bfd37e3d22e04d8c2e347a49579d2927dbb06f40a89c0bcd40bd4`.

## Classification

This is an artifact-informed `new_oracle`, not an artifact-backed extraction.
The old educational Voldemort model covers a much smaller replicated-version
protocol; the lossy network, precise sloppy-quorum accounting, hinted-handoff
acknowledgements, maximal sibling semantics, repair, and stable-period
liveness are new benchmark semantics.
