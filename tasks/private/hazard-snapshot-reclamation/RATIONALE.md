# Hazard-snapshot reclamation

## Summary

Threads protect a shared pointer with hazard slots, validate that protection,
retire removed nodes, snapshot published hazards, and reclaim only retired
nodes absent from that snapshot.

## Why selected

Memory reclamation is underrepresented in NL-to-formal-spec benchmarks and
forces agents to model fine-grained split operations rather than an abstract
atomic data structure. The safety violation is temporal: a node can become
unsafe through an incorrect ordering even when each local action looks
plausible.

## Key semantic discriminators

Reading precedes hazard publication; use follows successful validation;
validation failure clears protection; scans use a stable snapshot; reclamation
requires retirement and snapshot absence; and no freed node may be used.
Moving or omitting any one of these steps creates a realistic bug mutant.

## Exact observable contract

The task publishes two exact aliases:

- `Control == {"idle", "reading", "validating", "using", "retiring",
  "scanning"}`;
- `MaybeNode == Node \cup {Null}`, where `Null` is a model constant rather
  than the quoted string `"Null"`.

The seven observable variables are `head`, `phase`, `observed`, `hazard`,
`retired`, `freed`, and `scanProtected`. The nine parameterized actions split
read, publication, validation, retirement, scanning, reclamation, and scan
completion so that ordering bugs remain observable.

## Provenance

This is a newly authored CC BY 4.0 task based on the hazard-pointer scan
lineage described by Michael (2004). It is a benchmark abstraction, not a
transcription of the paper's algorithm or a redistributed research artifact.
The bounded oracle, traces, and mutation suite are original Apache-2.0
benchmark artifacts pending independent technical review.

## References

- [Michael, Hazard Pointers, TPDS 2004](https://doi.org/10.1109/TPDS.2004.8)
