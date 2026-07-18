# Ordered-Delta Distributed Progress Tracking

## Summary

This task reconstructs the clock protocol behind a distributed dataflow
system. Processors transform records at ordered logical stages, accumulate
local occupancy deltas, broadcast positive information before the negative
information it supports, and consume reliable FIFO updates to maintain delayed
local progress estimates.

## Why selected

The protocol is genuinely distributed yet distinct from consensus and
replication tasks. Its central invariant relates four locations for the same
information: actual occupancy, unsent per-node deltas, per-link FIFO queues,
and receiver-local estimates. Models that parse and terminate can still send
consumption too early, omit one broadcast destination, deliver out of order,
apply an update to the sender, duplicate delivery, or claim vacancy from an
unsafe estimate.

The bounded two-stage form retains the source proof's essential
positive-before-negative discipline and global accounting identity while
making exhaustive hidden checks practical.

## Key semantic discriminators

- Computation changes actual occupancy and only the executing node's unsent
  delta.
- Positive production is broadcast before its supporting negative
  consumption.
- Every announcement is appended to every sender-receiver FIFO, including the
  self-channel.
- Delivery removes exactly the oldest queued update and changes only the
  destination estimate.
- Receiver estimates plus all information still heading toward that receiver
  equal actual occupancy.
- Vacancy reported by a local estimate is safe despite arbitrary channel delay.

## Provenance

The task is an artifact-backed finite transcription of the Naiad Clock
protocol. It preserves the no-fault model, reliable completely ordered
channels, per-processor temporary deltas, broadcast updates, delayed global
views, and vacancy-safety claim.

## References

- Derek G. Murray et al., “Naiad: A Timely Dataflow System,” SOSP 2013:
  [paper PDF](https://www.microsoft.com/en-us/research/wp-content/uploads/2013/11/naiad_sosp2013.pdf)
  and [ACM DOI](https://doi.org/10.1145/2517349.2522738).
- Thomas L. Rodeheffer, “The Naiad Clock Protocol: Specification, Model
  Checking, and Correctness Proof”:
  [formal report PDF](https://www.microsoft.com/en-us/research/wp-content/uploads/2013/02/paper.pdf).
- Official TLA+ Examples artifact entry at pinned revision
  `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`:
  [artifact directory](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/naiad),
  [artifact manifest](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/naiad/README.md),
  and [MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md).

Archived paper and rights records are listed in `private/SOURCE_AUDIT.md`.

## Scope decisions

- The source permits arbitrary partially ordered virtual times; this finite
  task fixes a two-point chain to isolate the clock protocol.
- Each processor performs at most one consume-produce operation.
- The source's reliable completely ordered per-sender channels are preserved.
- The source has no fault model, so the task does not invent crashes or loss.
- The benchmark asks for behavioral reconstruction, not the source's
  mechanized proof.

## Calibration

The task is classified as `medium`, not `hard` or `expert`. On the pre-freeze
v1.0 diagnostic, both frontier agents reconstructed models that passed all ten
semantic gate families. Their attempts exceeded the official 250,000-token
budget, but token exhaustion is not evidence of semantic difficulty. Version
1.1 also records `has_fault_model: false`: reliable FIFO delivery is a
communication assumption, while the source explicitly has no fault model.
