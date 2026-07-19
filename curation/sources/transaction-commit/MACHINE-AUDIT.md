# Transaction Commit machine audit

## Frozen package

- Task digest:
  `sha256:29a519e0775f4845b9e88882bc6ddd8ac01fd455c2ddf1f3f73e3c64e3b3c1cf`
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
`70aa9acf2ae47ca7f08b35c9cf105172e959a0a87501683002e9d9b883653543`.
The PlusCal Docker score is
`curation/mutants/transaction-commit/pluscal-score-docker.json`, SHA-256
`7eb01a412592718a61e84142ef1e4246d28eac8e0dd61b3c5fbd0e6cffb3f9c6`.
Each reports 1,097 deterministic distinct TLC states across all evaluator
checks.

## Observable API audit

The public manifest and prompt expose every representation choice used by the
private checker:

- `rmState` ranges over the exact quoted strings `"working"`, `"prepared"`,
  `"committed"`, and `"aborted"`;
- `tmState` ranges over the exact quoted strings `"init"`, `"committed"`, and
  `"aborted"`; and
- `msgs` is a subset of the heterogeneous union
  `{[type |-> "Prepared", rm |-> r] : r \in RM} \cup
  {[type |-> "Commit"], [type |-> "Abort"]}`.

Prepared records have exactly fields `type` and `rm`; Commit and Abort records
have exactly `type`. The field names, capitalization, quoted tags, and absence
of `rm` on the two broadcast records match `private/Check.tla` exactly. A
literal-by-literal audit also found no divergent observable phase or message
value in the oracle, direct submission, or PlusCal submission.

## Evidence corpus

- Traces: 20 positive and 20 pairwise-distinct negative action sequences; all
  40 independently replayed by TLC.
- Required-action coverage: all seven observable actions.
- Mutants: 14 retained and 14 killed by fresh full evaluator scores (100%).
  The scores evaluated package digest
  `sha256:97d71f17ee8913cbcde2bbc5c2dc7294f7621a5ed4eb3d31de4d8e427c79b2ff`;
  recording their result digests into `private/mutants.yaml` produced the
  frozen package digest above. The audit records both digests explicitly.
- Candidate `Liveness` is checked as a temporal property under the
  stuttering-closed safety-only `Spec`. Focused `Liveness == FALSE` and
  unjustified eventual-decision counterfactuals both fail the liveness gate.
  The former fails only liveness; the latter also fails negative exclusion.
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
  `b82ccdd877b6ad7a5df39b90713ad04add989a5cba293ae8d2273ec31e84a40f`
- trace audit:
  `5924edbf5d86968ec741f92a81d308293bcb76ed9ba285155434bc8dbbeb6791`
- mutant audit:
  `5c79bd0e110071fd84af14f42c713e6e3b1b98b0db66bd4e34d1f72f7a741870`
- `Liveness == FALSE` counterfactual result:
  `59055f0971394ae0939173605f1bd2fb2abc6189e65637c0158c239b8064ef4c`
- eventual-decision counterfactual result:
  `6018d9666bb7dbe401fe2af0864c80c51b58630945ea8f0a11d74047bc89f976`

## Semantic scope

The benchmark asks for the operational, safety-only `TwoPhase.tla` model and
uses `TCommit.tla` as its abstract refinement contract. It does not evaluate
the abstract contract alone. It also does not model or claim coordinator
failure, crash recovery, stable storage, retry logic, nonblocking progress,
eventual delivery, or termination.
