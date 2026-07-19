# Flexible Paxos machine audit

Status: `networkless_docker_verified_pending_independent_expert_review`.

## Contract and oracle

The public interface defines exact `Ballot`, `MaybeBallot`, `MaybeValue`,
`PromiseRecord`, `RequestRecord`, and `VoteRecord` aliases. Seven observable
variables and six parameterized actions are mandatory. Candidate-authored
`Safety` and `Liveness` operators have explicit diagnostics, while the hidden
base safety formula independently restates the protocol invariants.

The direct TLA+ oracle and genuine PlusCal realization implement the same
observable transition system. The PlusCal source contains executable fair
process families for clients, coordinators, promisers, acceptors, and
learners; scoring runs its generated TLA+ translation.

## Semantic evidence

- Frozen task digest:
  `sha256:e92f613e43ba7003460a23373d424851458dee529f62f7dd0075e49e0ea46f66`.
- Oracle SHA-256:
  `2a30026789873527c3dccfc3ee101d7efecf983558019f3a94ef55c921bdece4`.
- Direct and genuine PlusCal submissions pass all ten mandatory gates in the
  pinned networkless evaluator image,
  including isolated candidate `Safety` and `Liveness` checks.
- 24 positive and 24 negative projected traces cover every required action,
  both protocol phases, recovery, ballot-local choice, and learning.
- 13 retained non-equivalent mutants cover quorum, fencing, recovery,
  uniqueness, learning, and fairness errors.
- Six fairness cases include the fully fair protocol and five distinct
  omitted-fairness lassos.
- Small, medium, and edge configurations include legal internally disjoint
  quorum families and a singleton boundary scope.

Evidence SHA-256 digests:

- networkless Docker direct score:
  `a749f2c1525516f035cdd6ad30896b56826aa8133e04b615746ee010d7f26f85`;
- networkless Docker genuine PlusCal score:
  `7e977bf3b2ad15fc6264ebdf98f39333e889fcddc714f7f4182bf7a665da9481`;
- trace audit:
  `b9fab6c0b564b3324b61554f13e6c8a6cb9c84b0d24efe76fd55fb5a509db587`;
- normalized mutant audit:
  `a97d5838fe3f132fd382aafa14d59225a91441ad65c47c7c13a620ddf5517246`;
- fairness audit:
  `6e60ae3ade7a6afbc34f4c01966d7167eab89e41e0426a1f18e754fba9917d00`;
  and
- property counterfactual audit:
  `7d799f0a405e673a4aa65e973195edf488b515cc109d65e98d6c6cc79e9f2cea`.

The controlled `Safety == FALSE` submission fails only the safety gate. After
correcting the candidate-liveness configuration to check the required
candidate operator rather than the hidden oracle property, controlled
`Liveness == FALSE` fails only the liveness gate.

## Reproduction

```sh
uv run tlabench validate-task tasks/dev/flexible-paxos
uv run tlabench lint-contract tasks/dev/flexible-paxos
uv run tlabench audit-evaluator-api tasks/dev/flexible-paxos
uv run tlabench audit-traces tasks/dev/flexible-paxos \
  examples/submissions/flexible-paxos/golden --jar tools/tla2tools.jar \
  --jobs 1 --output curation/mutants/flexible-paxos/trace-audit-final.json
uv run tlabench score tasks/dev/flexible-paxos \
  examples/submissions/flexible-paxos/golden --docker \
  --image tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  --workers 8 --curation --output \
  curation/mutants/flexible-paxos/direct-docker-refreeze.json
uv run tlabench score tasks/dev/flexible-paxos \
  examples/submissions/flexible-paxos/pluscal --docker \
  --image tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  --workers 8 --curation --output \
  curation/mutants/flexible-paxos/pluscal-docker-refreeze.json
```

Independent Expert B review has not been performed and is not claimed.
