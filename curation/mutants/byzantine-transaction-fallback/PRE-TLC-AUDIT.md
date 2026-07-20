# Byzantine transaction fallback refreeze audit

## Scope and source boundary

This task is a bounded, newly authored abstraction of the prepare, durable
logging, recovery, transaction-local fallback, certification, and writeback
path described by Basil. It intentionally excludes MVTSO execution,
cryptographic encodings, replica identities, timestamp bounds, batching, and
the full implementation's timeout machinery. The source and abstraction
boundary are recorded in
`tasks/private/byzantine-transaction-fallback/private/SOURCE_ANALYSIS.md`.

## Contract audit

The public interface has 19 observable variables, four named finite type
aliases, 18 parameterized actions, and the required `Init`, `Next`, `Spec`,
`TypeOK`, `Safety`, `Liveness`, and `StateConstraint` operators. The evaluator
API audit loads all 27 private configurations against `Check.tla`.

The model preserves the protocol distinctions selected for this task:

- `n = 5f+1`;
- slow commit at `3f+1` votes at every shard;
- slow abort at `f+1` votes at one shard;
- fast commit at all replicas and fast abort at `3f+1`;
- at most `f` equivocations above the replica population;
- `n-f` durable logging replies, election messages, and fallback adoptions;
- consistent recovery versus mixed-evidence fallback;
- certificate-preserving reconciliation;
- all-shard writeback before completion; and
- stage-specific weak fairness.

The small scope has one shard, the medium scope has two shards, and the edge
scope adds one bounded fallback view. All use two transaction identifiers,
one correct owner, `f=1`, six replicas, and one active/completed transaction.
All configuration files use singular `INVARIANT` declarations so wrapper
rewriting cannot accidentally leave a public invariant active beside a hidden
one.

## Semantic evidence

The corpus contains 51 action-sequence witnesses:

- 27 positive traces covering every required action and every phase; and
- 24 negative traces distinguishing active bounds, Byzantine equivocation
  limits, fast and slow thresholds, faulty-owner behavior, recovery
  consistency, fallback election/adoption thresholds, reconciliation,
  writeback, and completion.

The retained suite has 15 non-equivalent mutants: five threshold mutations,
three fault/identity mutations, five dropped or weakened guards, one
reconciliation mutation, and one fairness mutation. Each retained mutant is
scored as a complete concrete submission and must fail at least one semantic
gate at the current normalized task digest.

The five lasso cases cover the candidate's declared fairness, completely
unfair stuttering, omitted decision fairness, omitted recovery fairness, and
omitted proposal fairness. Separate candidate packages set only `Safety` or
only `Liveness` to `FALSE`; they must isolate failure to the corresponding
gate family.

## PlusCal parity decision

An exact generated PlusCal package is blocked at the public action API.
The pinned translator turns a label whose process identifier contains
`t`, `s`, and `d` into `CollectVote(self)`, not the required
`CollectVote(t, s, d)`. The translated machine probe and reproduction command
are in `pluscal-signature-probe/SignatureProbe.tla` and
`PLUSCAL-BLOCKER.md`. No wrapper-relabeled TLA+ package is represented as
genuine generated parity.
