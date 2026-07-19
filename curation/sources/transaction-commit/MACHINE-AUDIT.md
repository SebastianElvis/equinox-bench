# Transaction Commit machine audit

## Frozen package

- Task digest:
  `sha256:fe5e7d940290b4d2fc89c84ff72c37fee2dad8ced5e44a6c589967f0c672dc91`
- Evaluator image:
  `tla-agent-bench@sha256:e1085480517b37f2d2234795588c2dd288d298f9ea73ec2e5c68085cabc9c462`
- Execution mode: evaluator Docker sandbox with networking disabled.
- TLA+ Examples source revision:
  `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`.

## Direct and PlusCal equivalence

Both the direct TLA+ submission and the genuine PlusCal submission passed all
ten mandatory gates in the pinned image. Their exhaustive execution checks
have identical projected state spaces:

| Scope | RM count | Generated states | Distinct projected states |
|---|---:|---:|---:|
| edge | 1 | 20 | 12 |
| small | 2 | 154 | 56 |
| medium | 3 | 1,146 | 288 |

The direct Docker score is
`curation/mutants/transaction-commit/direct-score-docker.json`, SHA-256
`fb5cc379e1e8c498ab6c736c6a6465a9251250b2673e7ab1cb5b50e7f68de917`.
The PlusCal Docker score is
`curation/mutants/transaction-commit/pluscal-score-docker.json`, SHA-256
`8bbb3989e88effbb2bf893523c4e2818076a851e60a19ef14b7976892757db0e`.
Each reports 1,097 deterministic distinct TLC states across all evaluator
checks.

## Evidence corpus

- Traces: 20 positive and 20 pairwise-distinct negative action sequences; all
  40 independently replayed by TLC.
- Required-action coverage: all seven observable actions.
- Mutants: 14 retained and 14 killed by full evaluator scores (100%).
- Candidate `Liveness` is checked as a temporal property under the
  stuttering-closed safety-only `Spec`. Focused `Liveness == FALSE` and
  unjustified eventual-decision counterfactuals both fail the liveness gate
  and no other gate.
- Fairness lassos: zero, because the selected artifact is explicitly
  safety-only.
- Evaluator API audit: valid for all four private configurations and
  `Check.tla`.
- Private task validation: valid.
- Direct submission validation: valid (`tla` mode).
- PlusCal submission validation: valid (`pluscal` mode).

Evidence hashes:

- `private/traces.yaml`:
  `df00bc66ded99ff3a5cfac5ba6dc63058edfbfedb108f79dd548a13e0b29e0d8`
- `private/mutants.yaml`:
  `8ef9cc84c28a6901c9ab45589524bdba4066f049d49732bed1e9cf45c01cf4ef`
- trace audit:
  `5924edbf5d86968ec741f92a81d308293bcb76ed9ba285155434bc8dbbeb6791`
- mutant audit:
  `3caa1eaa5dd13161032ddb4fa0deb713bbc836d0057f6cd5676f0152ed1d7a05`
- `Liveness == FALSE` counterfactual result:
  `b10494eb446f7d362819f4216845a038ca5aa7562e44c3019551e21513b17fd2`
- eventual-decision counterfactual result:
  `d0eeddf981ba83d69964a45100f1aafcc21fd8cc80eb8377a4e0cd8001780be2`

## Semantic scope

The benchmark asks for the operational, safety-only `TwoPhase.tla` model and
uses `TCommit.tla` as its abstract refinement contract. It does not evaluate
the abstract contract alone. It also does not model or claim coordinator
failure, crash recovery, stable storage, retry logic, nonblocking progress,
eventual delivery, or termination.
