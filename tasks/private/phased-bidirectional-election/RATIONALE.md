# Phased bidirectional election

## Summary

This task models a finite asynchronous bidirectional ring in which every
participant initially competes to become leader.  A contender explores both
directions to an exponentially increasing radius.  A lower-priority probe is
suppressed by a higher-priority active contender, while a higher-priority
probe makes the receiver passive and continues through it.  A probe that
reaches its phase radius turns into a reply, and a contender starts its next
phase only after both replies return.  A probe that travels around the ring to
its own origin elects that origin.

## Why selected

Hirschberg and Sinclair's extrema-finding algorithm is a foundational
topology-sensitive distributed coordination protocol.  Unlike elementary
one-way ring election, it combines two directions, phase-local bookkeeping,
distance-bounded exploration, message reversal, and passive forwarding.  It
therefore exercises NL-to-state-machine formalization without requiring
probability, real time, or an unbounded data abstraction.

## Key semantic discriminators

Plausible but incorrect models commonly:

- use the phase radius off by one;
- forward a dominated probe instead of suppressing it;
- suppress a higher-priority probe at a passive node;
- count one returning direction twice;
- advance before both replies return;
- elect at the phase boundary rather than only after a complete traversal;
- reverse a reply incorrectly; or
- state eventual election without the message-processing fairness needed to
  rule out permanent delay.

The small scopes expose all of these errors while retaining asynchronous
interleavings and messages from obsolete phases.

## Provenance

The lineage is the phased bidirectional extrema-finding algorithm introduced
by Hirschberg and Sinclair.  The prompt, oracle, traces, and mutants are newly
authored from the operational description and are not copied from the paper.
The original article is cited but is not redistributed as part of this task.
Participant names and action names are genericized for the private split.
New benchmark materials are intended for the repository's Apache-2.0 code and
CC BY 4.0 documentation terms.

## References

- D. S. Hirschberg and J. B. Sinclair, “Decentralized extrema-finding in
  circular configurations of processors,” *Communications of the ACM* 23(11),
  1980: [DOI landing page](https://doi.org/10.1145/359024.359029).
- [ACM Digital Library record](https://dl.acm.org/doi/10.1145/359024.359029).
