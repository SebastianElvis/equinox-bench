# Incarnation-fenced diffusing termination

## Summary

This task asks an agent to reconstruct a diffusing-computation termination
detector in which workers may crash and restart. Parent edges and outstanding
child obligations persist, while every transport attempt carries both
endpoints' incarnations. Restart reconciliation retags persistent debt, and
logical deduplication ensures that an old or duplicate acknowledgement cannot
make the root announce termination early.

## Why selected

The Dijkstra--Scholten algorithm is deceptively compact in its failure-free
form: acknowledgements shrink a dynamically constructed dependency tree back
toward its root. Crash recovery turns nearly every part of that reasoning into
a discriminator. A model must distinguish logical work identity from a
transport attempt, persistent responsibility from volatile availability, an
obsolete acknowledgement from a current one, and local root quiescence from
global termination. These interactions make the task substantially harder
than translating familiar pseudocode.

## Key semantic discriminators

Hidden cases exercise a receiver crash before delivery, a sender crash after
delivery, destination- and sender-side reconciliation, duplicate retries while
a child is still active, delayed stale acknowledgements, root termination,
persistent parent/debt/identifier state, and the bounded continuous-progress
premise. Mutants erase recovery state, accept an acknowledgement by logical key
alone, reuse work identifiers, acknowledge a duplicate before completion,
drop old messages, omit reconciliation, underflow debt-like state, or weaken
one of the fairness obligations.

## Provenance

The parent lineage is Dijkstra and Scholten's diffusing-computation termination
detector, circulated as EWD687 and published in *Information Processing
Letters* in 1980. Its central invariant is that signalling obligations induced
by computation messages are conserved until the diffusing computation
collapses back to the initiator.

The crash-recovery and incarnation-fencing transformation is newly authored
benchmark material, not a claim about the original paper. It keeps the
lineage's parent/deficit structure but adds persistent identifiers, endpoint
incarnations, idempotent retry, and reconciliation. The prompt and TLA+ oracle
are released as CC BY 4.0 benchmark material; the cited manuscript remains
under its source's own terms.

## References

- Edsger W. Dijkstra and C. S. Scholten, “Termination detection for diffusing
  computations,” EWD687, 1979:
  [primary manuscript PDF](https://www.cs.utexas.edu/~EWD/ewd06xx/EWD687.PDF)
  and [EWD manuscript index](https://www.cs.utexas.edu/~EWD/transcriptions/EWD06xx/EWD687.html).
  A source-faithful local copy is archived as
  `docs/related-work/1979-dijkstra-scholten-ewd687.pdf`.
- Edsger W. Dijkstra and C. S. Scholten, “Termination detection for diffusing
  computations,” *Information Processing Letters* 11(1), 1980:
  [DOI record](https://doi.org/10.1016/0020-0190(80)90021-6).
