# `scored-003` EEMARQ machine audit

Status: `networkless_docker_verified_pending_independent_expert_review`.

## Frozen local evidence

- Task digest:
  `sha256:19f4d04dff10a1a0654ad301ba11fabe8737ac8857ab19e3eeda0ab3daff83dc`.
- Oracle SHA-256:
  `9368886d4a5522d09584eab6040ffcf111f24d3565890bb19b217b9b3375aa61`.
- The direct TLA+ oracle and genuine PlusCal realization both pass all ten
  mandatory gates in the pinned, networkless evaluator image.
- All 44 traces validate: 24 positive and 20 distinct negative.
- All 14 retained non-equivalent mutants are machine-distinguished, for a
  kill rate of 1.0.
- Candidate `Safety` and the explicit safety-only `Liveness == TRUE` contract
  have isolated diagnostics. Controlled `Safety == FALSE` and
  `Liveness == FALSE` submissions fail only their corresponding gate.
- No fairness cases are required: the source and task deliberately make no
  deterministic progress claim.

The retained mutants were scored at the recorded pre-normalization digest
`sha256:0f273d5f53f8d01bebbb1654218b7b601b621da51f0945d31e3711ad7eee7a25`.
Their semantics and witnesses precede contract normalization; the normalized
audit records the frozen task digest above.

Evidence SHA-256 digests:

- networkless Docker direct score:
  `8579272834c1da49c9b0e6ea26c3a850e7035ced0a802e9863eb3c3c9989dbc1`;
- networkless Docker PlusCal score:
  `870d902476d4c19f621424c7771bdac703d78a14de8137a866f5fcf356f8b9f3`;
- trace audit:
  `770c9934704cd571abb06ac745b4e276b27b8004dda43a3190e99c684ce3d006`;
- mutant audit:
  `73de1064600fd0a1bf7cfef5ca68434d51e5cd44e1ddac1464faf110c9523646`;
- property counterfactual audit:
  `3a5523091f30151fce5839ef77bf3ed75e96660ac263a82f09e053ccbca3ff66`.

## Observable API audit

The public contract defines exact `Phase`, `Op`, `Life`, `Addr`, `MaybeKey`,
`MaybeValue`, `MaybeTimestamp`, `Kind`, and `Checkpoint` aliases. Contract lint
checks all nine aliases and all 35 observable variables without issues. The
evaluator API audit finds 25 private configurations, all using only the
approved `Check.tla` wrapper.

The hidden base safety formula is independent of candidate `Safety`; it
re-states list shape, key order, lifecycle, birth/version, map-history, and
validation obligations. A separate configuration checks candidate `Safety`.
The liveness gate checks only the published `Liveness == TRUE` contract.

## Exhaustive scopes

| Scope | Generated states | Distinct states |
|---|---:|---:|
| edge (one process, two values, three epochs) | 5,137 | 2,583 |
| small (two processes, two begun operations) | 433,309 | 90,425 |
| medium (renamed identities, longer clock) | 435,477 | 90,425 |

Dedicated reachability configurations cover all 19 required actions,
including prior traversal, validation failure, retirement, reallocation, and
rollback that are not all exercised in the singleton edge graph.

## Direct/PlusCal equivalence

The PlusCal artifact is an executable process family, not a decorative
translation marker. Each worker nondeterministically dispatches all 19
protocol transitions over one atomic record state. The 35 required observable
operators project the record fields, and every public action relates the
current record to the same next-record constructor used by PlusCal. The
translated small model exhausts 90,425 states, matching the direct oracle.

Both artifacts admit all positive witnesses, reject all negative witnesses,
and pass the same hidden safety, safety-only liveness, and robustness checks.
The PlusCal artifact's additional program-counter state is unobservable.

## Mutation coverage

The retained mutants cover logical-presence and timestamp guards,
successor-copy history, removed-key linearization, missing helping,
map-version propagation, insertion prior history, stale timestamps,
collection of newer nodes, prior reuse validation, birth assignment,
incarnation clearing, rollback clearing, and early range completion. Every
mutant has a named distinguishing witness and retained machine-result digest.

## Provenance and progress limitation

The primary source is the [OPODIS 2022
paper](https://doi.org/10.4230/LIPIcs.OPODIS.2022.5), cross-checked against the
[pinned author artifact](https://github.com/galisheffi/EEMARQ/tree/eb016e508308384b62fb2b071ed1dd8d88386169).
This is a new bounded abstraction, not copied implementation code.

Section 3.3 permits repeated range rollback after prior-address reuse.
Therefore this version evaluates safety, snapshot linearizability,
reclamation, and checkpoint correctness, but does not claim starvation
freedom or attach artificial fairness assumptions.

## Reproduction

```sh
uv run tlabench validate-task tasks/private/scored-003 --private
uv run tlabench lint-contract tasks/private/scored-003
uv run tlabench audit-evaluator-api tasks/private/scored-003
uv run tlabench audit-traces tasks/private/scored-003 \
  examples/submissions/scored-003/oracle --jar tools/tla2tools.jar \
  --jobs 1 --output curation/mutants/scored-003/trace-audit-final.json
uv run tlabench score tasks/private/scored-003 \
  examples/submissions/scored-003/oracle --docker \
  --image tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  --workers 8 --curation --output \
  curation/mutants/scored-003/direct-docker-score.json
uv run tlabench score tasks/private/scored-003 \
  examples/submissions/scored-003/pluscal --docker \
  --image tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  --workers 8 --curation --output \
  curation/mutants/scored-003/pluscal-docker-score.json
```

Independent Expert B review has not been performed and is not claimed.
