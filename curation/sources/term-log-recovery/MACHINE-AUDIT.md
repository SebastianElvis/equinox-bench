# Recoverable term-and-log replication machine audit

Status: `networkless_docker_verified_pending_independent_expert_review`.

## Frozen local evidence

- Task digest:
  `sha256:857be05b71a1d92b925ba15c250aab3b7579cf3cae978a8be5b4531216d4a427`.
- Oracle SHA-256:
  `152e60db102077a645acc55e971d9cbc81ade88dd21c9167296754af367156ad`.
- The direct oracle and a genuine multiprocess PlusCal realization pass all
  ten mandatory gates in the pinned, networkless evaluator image.
- All 40 traces (20 positive and 20 distinct negative) are machine-validated.
- All 12 retained semantic mutants are machine-distinguished (kill rate 1.0):
  ten by exact targeted replay and two fairness mutants by full scoring.
- Four fairness/lasso cases cover full fixed-majority progress, completely
  unfair stuttering, missing replication fairness, and missing commit fairness.
- Controlled `Safety == FALSE` and `Liveness == FALSE` submissions fail only
  their corresponding mandatory gate.

The two fairness mutants evaluated pre-freeze digests recorded in the mutant
audit. Stamping their result hashes into the task manifest produced the frozen
digest above without changing the protocol or evaluator configurations.

Evidence SHA-256 digests:

- trace audit:
  `8b9ca80b234db4ec3f8c1848ab37bdf3423ab70caa23ab16e5f44bacd0d9ead9`;
- mutant audit:
  `27e9a41db627b6171fbbfeb78be8eda62a8b31758f5ffc446f4ffe31a6c0905a`;
- fairness audit:
  `e5079aba49609cb42759ccb3f617d66d23b29826134fddd0d4cbe016fdb11383`;
- property counterfactual audit:
  `403b68afbf53d389facfee44de63b2b9833735bb1baff7cbad6b52377ff1e0b2`;
- final networkless Docker direct score:
  `fea3cb6d528494a842ea1ad37b3c18650c3a0c5c5ad4c562e712dbdab32ab67d`;
- final networkless Docker PlusCal score:
  `2930d5c378f91fd378c25d97e6d42b91d7facf2a208c0b1e4a5f29cc0bfc5918`.

Both official scores used evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with eight TLC workers and no network access. Each explored 335,690 distinct
states across the scoring suite.

## Observable API audit

The public contract defines exact `Role`, `Entry`, `ElectionRecord`, and
`CommitRecord` aliases. The prompt repeats that roles are the quoted strings
`"follower"`, `"candidate"`, and `"leader"` and that `Nil` is the supplied
model value, not a string.

Contract lint checks all four aliases and eleven observable variables with no
issues. The evaluator API audit finds 14 private configurations, all using
only the approved `Check.tla` wrapper.

## Exhaustive scopes

| Scope | Generated states | Distinct states |
|---|---:|---:|
| edge (one server, two values) | 510 | 394 |
| small (two servers, one value) | 303 | 132 |
| medium (three servers, two terms) | 1,194,445 | 333,376 |

Together the scopes reach all eight required actions. The singleton scope
checks self-election and self-commit, the two-server scope isolates strict
majority behavior, and the three-server scope exercises competing terms,
log-freshness voting, leader step-down, and peer permutations.

## Direct/PlusCal equivalence

The PlusCal artifact contains an actual algorithm with an unfair dispatcher
for crash, recovery, election, voting, leadership, and client append actions;
separate fair process families implement replication and commit advancement.
The translated model has the same eleven observable variables and projects to
the same action relation as the direct oracle. It passes the same trace,
safety, liveness, and robustness gates, including the full medium scope.

## Mutation and property evidence

The targeted mutants cover incorrect recovery reset, stale timeout terms,
missing self-votes, ignored log freshness, double voting, sub-majority
leadership, wrong entry terms, skipped backtracking, sub-majority commit, and
direct old-term commit. Each has a named distinguishing witness and unique
machine-result digest.

Removing either replication or commit-advance fairness fails only liveness.
Candidate `Safety`, candidate `Liveness`, and the independently stated
required-fairness formula are checked in dedicated configurations. The
controlled false-property submissions confirm those checks are semantic rather
than parse-only.

## Provenance limitation

The pinned Ongaro repository is the formal-artifact source and is CC BY 4.0,
but this task's oracle is a new bounded abstraction. It replaces explicit RPC
message sets with atomic exchanges and omits membership change, snapshots,
client deduplication, and state-machine application. The source audit records
this boundary so the task is not misreported as the original `raft.tla`.

## Reproduction

```sh
uv run tlabench validate-task tasks/private/term-log-recovery --private
uv run tlabench lint-contract tasks/private/term-log-recovery
uv run tlabench audit-evaluator-api tasks/private/term-log-recovery
uv run tlabench audit-traces tasks/private/term-log-recovery \
  tasks/private/term-log-recovery/oracle --jobs 1 \
  --output curation/mutants/term-log-recovery/trace-audit.json
uv run tlabench score tasks/private/term-log-recovery \
  examples/submissions/term-log-recovery/oracle --docker \
  --image tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  --curation --workers 8 \
  --output curation/mutants/term-log-recovery/direct-final-score.json
uv run tlabench score tasks/private/term-log-recovery \
  examples/submissions/term-log-recovery/pluscal --docker \
  --image tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  --curation --workers 8 \
  --output curation/mutants/term-log-recovery/pluscal-final-score.json
```

Independent Expert B review has not been performed and is not claimed.
