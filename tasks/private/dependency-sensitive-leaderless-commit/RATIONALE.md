# Dependency-sensitive leaderless commit

## Summary

This task asks an agent to reconstruct the executable core of a leaderless
dependency-ordering consensus protocol: per-owner instances, fast pre-accept,
dependency/sequence reconciliation, a majority accept fallback, dissemination
of committed attributes, and bounded prepare-based recovery. A fixed set of
unavailable replicas makes quorum and progress assumptions observable without
adding fault transitions absent from the source specification.

## Why selected

The task composes ten interacting actions and several near-miss distinctions
that syntax-only evaluation misses: fast replies must agree on both dependency
and sequence attributes; slow and recovery paths must merge quorum evidence;
interfering decisions must be ordered; a higher ballot cannot simply discard
the prior command; and decision learning needs its own fairness. It is an
expert artifact-backed task with a substantially larger semantic surface than
single-decree majority consensus.

## Key semantic discriminators

- Fast replies must agree on both dependencies and sequence numbers.
- Slow and recovery quorums merge, rather than overwrite, dependency evidence.
- Conflicting committed commands need a dependency edge in some direction.
- Recovery increments a bounded ballot and cannot replace the stored command.
- Unavailable replicas contribute to no quorum or fairness obligation.
- Commitment and remote learning are separate progress obligations.

The source TLA+ model is known to have attracted later correctness criticism,
especially around recovery. The benchmark therefore scores a finite,
explicitly audited slice and does not claim to validate every behavior of the
2013 implementation or the full upstream recovery algorithm.

## Provenance

The executable source is
[`tla+/EgalitarianPaxos.tla`](https://github.com/efficient/epaxos/blob/791b115669fca472d3136f6a2eda46c00b3f8251/tla%2B/EgalitarianPaxos.tla)
at commit `791b115669fca472d3136f6a2eda46c00b3f8251`. The repository's
[`LICENSE`](https://github.com/efficient/epaxos/blob/791b115669fca472d3136f6a2eda46c00b3f8251/LICENSE)
is Apache License 2.0. The official TLA+ Examples corpus independently indexes
this upstream artifact in its
[`egalitarian-paxos` entry](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/egalitarian-paxos).

The primary paper is Iulian Moraru, David G. Andersen, and Michael Kaminsky,
“There Is More Consensus in Egalitarian Parliaments,” SOSP 2013,
[DOI 10.1145/2517349.2517350](https://doi.org/10.1145/2517349.2517350).
An author-hosted PDF is
[available from Carnegie Mellon](https://www.cs.cmu.edu/~dga/papers/epaxos-sosp2013.pdf).
The archived local copy and its SHA-256 are recorded in the private fact sheet
and related-work index.

New prompt prose is CC BY 4.0. Benchmark wrappers, hidden checks, traces, and
mutants are Apache-2.0. The upstream formal artifact remains Apache-2.0.

## References

- https://doi.org/10.1145/2517349.2517350
- https://www.cs.cmu.edu/~dga/papers/epaxos-sosp2013.pdf
- https://github.com/efficient/epaxos/blob/791b115669fca472d3136f6a2eda46c00b3f8251/tla%2B/EgalitarianPaxos.tla
- https://github.com/efficient/epaxos/blob/791b115669fca472d3136f6a2eda46c00b3f8251/LICENSE
- https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/egalitarian-paxos
- https://arxiv.org/abs/1906.10917
