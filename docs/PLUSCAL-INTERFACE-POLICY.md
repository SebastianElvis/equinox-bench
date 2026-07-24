# PlusCal observable-interface policy

## Decision

The benchmark's required action signatures are a logical observable API, not
the PlusCal translator's process ABI. A PlusCal submission may therefore use a
transparent TLA+ action adapter around a translator-generated label action.
For example, when PlusCal emits `PCCollectVote(self)`, the submitted module may
expose:

```tla
CollectVote(t, s, d) == PCCollectVote(<<"vote", t, s, d>>)
```

This is the same kind of compilation boundary as the translator-generated
`pc` variable: it changes representation but does not add protocol behavior.
Forbidding it would make heterogeneous parameterized action APIs impossible
to express in ordinary multiprocess PlusCal, whose generated label actions
uniformly take `self`.

This decision does not relax behavioral equivalence. The translated artifact,
including the adapter, must expose every exact public action signature and pass
the same hidden trace, refinement, safety, liveness, mutation, and robustness
gates as a direct-TLA+ submission.

## What counts as a transparent adapter

For curated PlusCal goldens, an adapter is transparent only when all of the
following hold:

1. The PlusCal label deliberately uses the `PC` prefix (for example,
   `PCCollectVote`) to keep its generated name distinct; TLA+ does not
   overload operator names, so
   `CollectVote(self)` and `CollectVote(t, s, d)` cannot coexist.
2. The adapter body is a single call to that one translator-generated label
   action.
3. It only renames the action and packs, unpacks, or permutes the declared
   public parameters into the generated process identifier.
4. The parameter encoding is total and injective over the task's finite public
   domains.
5. It adds no guard, nondeterministic choice, quantifier, fairness condition,
   state update, or primed expression.
6. The generated label, not handwritten TLA+, contains the observable state
   transition.
7. Action-by-action projected traces and the complete direct/PlusCal gate
   results agree. When both models have no projected auxiliary state, curators
   also require bidirectional small-scope refinement.

Curators must record the generated action signature, adapter definition, and
finite-scope injectivity check in the task's machine audit. An adapter that
merges multiple generated labels, selects behavior existentially, or repairs a
split/incorrect PlusCal transition is not transparent.

## Submission and scoring behavior

`mode: "pluscal"` now has one enforceable syntactic meaning: `Solution.tla`
must contain a `--algorithm` or `--fair algorithm` block, and the pinned
translator must successfully translate it before SANY and TLC run. Surrounding
TLA+ definitions are permitted because PlusCal is embedded in a TLA+ module.
The pre-translation validator recognizes an algorithm marker only inside a
TLA+ block comment; an ordinary string containing `--algorithm` is
insufficient. After translation, the package/build gate generates a
`CandidateInterface` module and runs SANY over every required action at its
declared arity and every required operator. Names that appear only in the
algorithm comment, and definitions with the wrong arity, therefore fail the
package. Subsequent hidden semantic checks reject behaviorally incorrect
definitions.

The evaluator does not trust an adapter because it looks transparent. Hidden
semantic gates remain authoritative, and the headline score is unchanged.
The stricter seven-part transparency review above applies when the project
labels a curated golden spec as a *genuine PlusCal golden*; it is source record and
equivalence records, not a replacement correctness test.

## Effect on the five remaining static-ready tasks

This policy removes the compiler-signature blocker for
`byzantine-transaction-fallback`, `dependency-sensitive-leaderless-commit`,
and `helped-faa-wait-free-queue`. They remain static-ready until real PlusCal
algorithms, transparent adapters, direct/PlusCal parity records, and pinned
Docker results are checked in.

It does not solve the semantic blockers for `hazard-protected-ms-queue` or
`lossy-hinted-handoff-register`. Those tasks still need PlusCal algorithms
whose atomic CAS/hazard-publication boundaries and lossy hinted-handoff
behavior match their frozen direct golden specs.
