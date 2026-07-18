# Drift-fenced quorum lease

## Summary

This task models acquisition, renewal, use, and handoff of an exclusive
distributed lease. A client obtains grants from a majority of servers. Each
server measures its grant using its own bounded-drift clock, while the client
uses a conservative deadline shortened by twice the drift bound. Lease holders
attach monotonically increasing fencing tokens to protected-resource
operations, so a delayed or partitioned former holder cannot overwrite work
performed under a newer lease.

## Why selected

Leases look simple in prose but combine three distinct correctness arguments:
majority intersection, real-time reasoning across non-identical clocks, and
persistent fencing at an external resource. Renewal adds a second protocol
phase whose acknowledgements must not be confused with acquisition grants.
This combination is representative of production coordination services and is
substantially harder to formalize faithfully than a timeout-free mutex.

## Key semantic discriminators

Near-miss models commonly use a server deadline directly at the client, forget
one or both drift margins, count non-majority grants, reuse a fencing token,
renew from stale grants, clear persistent grants on crash, or allow stale
resource operations. The hidden evaluator distinguishes these errors with
clock-skew schedules, crash/recovery, handoff, renewal, and stale-token traces.

## Provenance

The task is a newly authored finite abstraction. Its time-bounded lease rule is
derived from Gray and Cheriton's physical-clock lease argument. Its persistent
sequencer/fencing behavior is derived from Chubby's lock sequencers. Its use of
intersecting quorums and ordered leader epochs is informed by Nerio. The prompt
uses anonymized roles and action names and does not reproduce source text or a
published TLA+ model.

## Redistribution

The prompt, oracle, checks, traces, and mutants are newly authored under the
repository's benchmark licenses. The cited papers remain under their
publishers' or authors' terms and are linked rather than redistributed here.

## References

- Cary G. Gray and David R. Cheriton, “Leases: An Efficient Fault-Tolerant
  Mechanism for Distributed File Cache Consistency,” SOSP 1989:
  [DOI](https://doi.org/10.1145/74850.74870) and
  [author-hosted PDF](https://web.stanford.edu/class/cs240/readings/leases.pdf).
- Mike Burrows, “The Chubby Lock Service for Loosely-Coupled Distributed
  Systems,” OSDI 2006:
  [USENIX paper page](https://www.usenix.org/conference/osdi-06/chubby-lock-service-loosely-coupled-distributed-systems).
- Robbert van Renesse, Fred B. Schneider, and Johannes Gehrke, “Nerio: Leader
  Election and Edict Ordering,” 2011:
  [arXiv:1109.5111](https://arxiv.org/abs/1109.5111).
