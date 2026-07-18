# Certified branch locking

## Summary

This expert task exercises the safety-critical core of a chained Byzantine
consensus protocol: certified-parent proposals, asymmetric correct/Byzantine
voting rules, monotone vote rounds, grandparent lock movement, and
ancestor-comparability of committed branches. It is selected because a model
can parse and execute while still being behaviorally wrong in many plausible
ways: treating Byzantine replicas as honest, accepting an uncertified parent,
using a parent rather than a grandparent lock, weakening strict inequalities,
or misreading certificate closure.

## Why selected

The task is compact enough for exhaustive finite-state evaluation but combines
quorum intersection, Byzantine exceptions, tree structure, and history-based
locks. Those interacting obligations make it substantially harder than a
syntax or invariant-completion exercise.

## Key semantic discriminators

- Correct votes require both a strictly newer round and a lock-compatible
  parent; Byzantine votes require neither condition.
- Proposal parents are certified, not merely proposed.
- Certification uses membership in an explicitly upward-closed quorum family.
- A successful vote always updates `maxVoted`, but moves the lock only to a
  strictly newer grandparent.
- Commitment is derived from a certified two-link chain, and safety compares
  committed branches by reflexive ancestry.

## Provenance

The primary reference is the PODC 2019 paper
[HotStuff: BFT Consensus with Linearity and Responsiveness](https://doi.org/10.1145/3293611.3331591),
also available as [arXiv:1803.05069](https://arxiv.org/abs/1803.05069).
The mechanized source is the MIT-licensed
[hotstuff-ivy repository](https://github.com/leandernikolaus/hotstuff-ivy) at
commit
[`21ef22e655338d70936807ea8689971e78888402`](https://github.com/leandernikolaus/hotstuff-ivy/tree/21ef22e655338d70936807ea8689971e78888402).
Direct pinned links are provided for
[`hotstuff.tla`](https://raw.githubusercontent.com/leandernikolaus/hotstuff-ivy/21ef22e655338d70936807ea8689971e78888402/hotstuff.tla),
[`Tree.tla`](https://raw.githubusercontent.com/leandernikolaus/hotstuff-ivy/21ef22e655338d70936807ea8689971e78888402/Tree.tla),
the artifact
[`README`](https://raw.githubusercontent.com/leandernikolaus/hotstuff-ivy/21ef22e655338d70936807ea8689971e78888402/README.md),
and its
[`LICENSE`](https://raw.githubusercontent.com/leandernikolaus/hotstuff-ivy/21ef22e655338d70936807ea8689971e78888402/LICENSE).

The benchmark oracle is a faithful finite executable abstraction of the
artifact's shared certified-tree state machine, not a direct executable
translation of the full network protocol. It preserves the artifact's
proposal, certificate, correct-versus-faulty vote, maximum-voted-round, lock
update, two-link commit, and branch-safety semantics. It replaces the
artifact's unbounded natural rounds and chosen genesis with explicit finite
constants and adds only a proposal-count bound for exhaustive TLC checking.
Certification remains the artifact's upward-closed quorum membership test,
represented by the public `votes[block]` set; there are no hidden message,
block, or QC record fields.

The artifact deliberately omits leader proposal restrictions, view change,
and pacemaker rules because those serve liveness rather than the proved
safety core. The paper's eventual progress argument assumes partial
synchrony, a correct leader, and a pacemaker. Since those mechanisms are not
present in the selected artifact, this task is honestly safety-only and
introduces no invented fairness or liveness obligation.

The archived paper and pinned artifact files are retained under
`private/source/`. The MIT license applies to the artifact sources; the paper
is retained as scholarly reference material under its own publication terms.

## References

- Yin et al., “HotStuff: BFT Consensus with Linearity and Responsiveness,”
  PODC 2019, [DOI](https://doi.org/10.1145/3293611.3331591),
  [arXiv](https://arxiv.org/abs/1803.05069).
- Nikolaus, [hotstuff-ivy artifact](https://github.com/leandernikolaus/hotstuff-ivy/tree/21ef22e655338d70936807ea8689971e78888402),
  pinned commit `21ef22e655338d70936807ea8689971e78888402`, MIT.
