# Snapshot-based hazard reclamation machine audit

Status: `networkless_docker_verified_pending_independent_expert_review`.

## Frozen local evidence

- Task digest:
  `sha256:7429bebe3d9dd1d749589447d4d819d2636e49d9bd56294aba0d0705eca5b5f4`.
- Oracle SHA-256:
  `45eee44825b85dd27844360075be8e66935f812529b8db8fb0827fb545e0fc8c`.
- The direct oracle and a genuine multiprocess PlusCal realization pass all
  ten mandatory gates in the pinned, networkless evaluator image.
- All 40 trace witnesses (20 positive and 20 distinct negative) are
  machine-validated.
- All 12 retained semantic mutants are machine-distinguished (kill rate 1.0):
  eleven by exact targeted trace replay and the reclaim-fairness mutant by full
  scoring.
- Four fairness/lasso cases independently omit all fairness, scan-start
  fairness, reclaim fairness, and scan-finish fairness.
- Controlled `Safety == FALSE` and `Liveness == FALSE` submissions fail only
  their corresponding gate.

The reclaim-fairness mutant evaluated the immediate pre-freeze task digest
`sha256:53498486ce004a84563918f80e7496fe4f49aae98ab8ae8029891b7b0e65358b`.
Recording that result in the task's mutant manifest produced the frozen digest
above without changing the protocol or evaluator configurations.

Evidence SHA-256 digests:

- trace audit:
  `60cd2eb61b729c346b46480172e9585ba9a9c3e4b6b9ae3f644c741d5e8ea351`;
- mutant audit:
  `a42e75d2fce7343b8e45e75ef40516d418f7c4734e28d194c12cd3203b2577c9`;
- fairness audit:
  `294a8aaf822d02353d00cd8bcc6c3c763fbb0c20cd303f1ae73669f507916577`;
- property counterfactual audit:
  `d924c49165f101b7ceaba0ac99a53eff5a933047c2838817a8b96f2fc4580ae3`;
- final networkless Docker direct score:
  `6503b57215a54c6b573d00feda6d42a26c9f97c49d6a0ca50c6e971c91fb6a29`;
- final networkless Docker PlusCal score:
  `2f79a3eea0f290e2b91984305144dbc50657cc3677db1db38bea603afc532e98`.

Both official scores used evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with eight TLC workers and no network access.

## Observable API audit

The public manifest defines `Control` as the exact six quoted strings and
`MaybeNode` as `Node \cup {Null}`. `Null` is explicitly the supplied model
constant, not `"Null"`. The seven variables expose the shared head, per-thread
control/observation/hazard state, retirement and reclamation sets, and fixed
scan snapshots.

Contract lint checks both aliases and all seven variables with no issues. The
evaluator API audit finds 15 private configurations, all using only the
approved `Check.tla` wrapper.

## Exhaustive scopes

| Scope | Generated states | Distinct states |
|---|---:|---:|
| edge (one thread, one node) | 10 | 8 |
| small (two threads, one node) | 90 | 47 |
| medium (three threads, two nodes) | 629 | 230 |

Across the complete suite, all nine required actions are reachable. The medium
scope exercises the late-read validation-retry interleaving that is absent in
the singleton edge case.

## Direct/PlusCal equivalence

The PlusCal artifact contains actual multiprocess algorithm blocks rather than
an untranslated prose comment. Its translator-generated state is auxiliary;
the required public `phase` variable is separate from PlusCal's reserved
program counter. The translated model exposes the exact nine actions and
required fairness clauses and passes the same trace, safety, liveness, and
robustness gates as the direct TLA+ oracle.

## Mutation and fairness evidence

The targeted mutants cover a dropped validation guard, ignored or mutable scan
protection, an empty snapshot, forbidden late publication, premature scan
completion, stale hazards after retry/use, omitted retirement recording,
abandoned rescans, and publication of the wrong pointer. Each has a named
positive or negative witness and a distinct machine-result digest.

The full-score mutant omits weak fairness for `Reclaim`. It fails only the
liveness gate. The evaluator also checks the candidate-authored properties in
dedicated configurations and checks the required fairness formula separately,
so `Safety == TRUE` or a weakened `Spec` cannot substitute for the hidden
properties.

## Provenance limitation

Michael (2004) is the algorithmic lineage, not a source TLA+ artifact. The
benchmark oracle is a newly authored bounded abstraction and intentionally
does not claim exact correspondence to the paper's complete implementation.
The source audit records the abstraction boundary and benchmark rights.

## Reproduction

```sh
uv run tlabench validate-task \
  tasks/private/hazard-snapshot-reclamation --private
uv run tlabench lint-contract \
  tasks/private/hazard-snapshot-reclamation
uv run tlabench audit-evaluator-api \
  tasks/private/hazard-snapshot-reclamation
uv run tlabench audit-traces \
  tasks/private/hazard-snapshot-reclamation \
  tasks/private/hazard-snapshot-reclamation/oracle --jobs 1 \
  --output curation/mutants/hazard-snapshot-reclamation/trace-audit.json
uv run tlabench score \
  tasks/private/hazard-snapshot-reclamation \
  examples/submissions/hazard-snapshot-reclamation/oracle --docker \
  --image tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  --curation --workers 8 \
  --output curation/mutants/hazard-snapshot-reclamation/direct-final-score.json
uv run tlabench score \
  tasks/private/hazard-snapshot-reclamation \
  examples/submissions/hazard-snapshot-reclamation/pluscal --docker \
  --image tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  --curation --workers 8 \
  --output curation/mutants/hazard-snapshot-reclamation/pluscal-final-score.json
```

Independent Expert B review has not been performed and is not claimed.
