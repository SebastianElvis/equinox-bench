# HotStuff paper analysis

## System model

HotStuff considers a fixed permissioned set of `n >= 3f + 1` replicas, up to
`f` of which may behave Byzantine. Messages are authenticated and the
protocol uses threshold signatures. Safety is intended to hold without timing
assumptions. Liveness uses partial synchrony: after an unknown global
stabilization time, messages arrive within a known bound, and a pacemaker
eventually keeps correct replicas in a view with a correct leader long enough
to decide.

## Safety mechanism

Replicas vote in monotonically advancing views and retain a lock derived from
certified history. Quorum intersection ensures two certificates share a
correct voter. The simplified mechanized artifact represents blocks as a
parent tree, requires every proposal parent to be certified, lets Byzantine
nodes bypass the honest vote guards, and moves a signer's lock to a newer
grandparent. Its main safety conclusion is that conflicting branches cannot
both commit.

## Liveness boundary

The paper proves eventual decision only with the pacemaker, post-stabilization
delivery, and a correct leader. The selected artifact explicitly omits
view-change and proposal restrictions that are relevant to progress but not
its safety proof. Consequently this benchmark task does not translate the
paper's liveness theorem into an unsupported fairness formula.

## Formalization choice

The benchmark retains the artifact's operational `Propose` and `Vote`
relations and derived certificate, chain, commit, ancestry, and safety
concepts. Unbounded rounds become `-1..MaxRound`, genesis is explicit rather
than chosen, and a proposal-count bound limits exhaustive state generation.
No probability, real time, messages, or leader scheduling are added.

## Evaluation risks

- A candidate can satisfy its own `Safety` with a vacuous definition, so the
  evaluator independently reconstructs the hidden invariant.
- Treating all replicas as correct over-specifies legal Byzantine traces.
- Replacing quorum membership with an informal numeric threshold can
  under-specify or over-specify nonuniform supplied quorum families.
- Lock movement is to the grandparent, not the parent, and uses a strict round
  comparison.
- A correct vote has two independent guards: newer than `maxVoted` and
  compatible with the current lock.
