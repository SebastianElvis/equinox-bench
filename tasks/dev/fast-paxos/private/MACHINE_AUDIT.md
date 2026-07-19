# Fast Paxos machine-audit evidence

Status: `machine_audited_pending_independent_expert_review`.

## Frozen artifacts

- Oracle SHA-256:
  `59b3c17a91973eef181975f714a95f63ded31a138720ecac0d9297577a348fae`
- Final evaluated task digest: recorded in
  `curation/mutants/fast-paxos/golden-final-docker-score.json` and the
  equivalent PlusCal result. It is intentionally not copied into this file,
  because this file is part of the task-directory digest.
- Direct golden submission digest:
  `sha256:6ce7a447b8885557fbee6b65b313272da2a0d5e0b18f029712b596ddd8989645`
- PlusCal golden submission digest:
  `sha256:2543ed60968f8cd434974e0510aaff0abe445802a4f64c9b58ec56c29b75a225`
- Trace witnesses: 24 positive and 24 negative; 48/48 machine
  validated with per-witness replay digests.
- Retained mutants: 12/12 machine distinguished; kill rate 1.0.
- Fairness/lasso cases: 8, comprising three expected-progress cases and five
  controlled missing-fairness violations.

## Historical networkless Docker results

Before the exact-contract remediation, both direct TLA+ and translated PlusCal
passed all ten mandatory gates:
package/build, execution, non-vacuity, positive inclusion, negative exclusion,
under-specification, over-specification, safety, liveness, and robustness.

Those Docker files remain historical evidence at their recorded task digest;
they must not be presented as results for the remediated digest. The remediated
package is validated locally pending a future Docker rerun.

The evaluator API independence audit passes with `valid: true` across 23
private configurations and `Check.tla`. Hidden maximum selection is defined
by the checker-local `HiddenSetMax`; the checker does not depend on the
candidate's optional helper operators.

The direct golden exhaustive execution scopes report:

| Scope | Generated states | Distinct states |
|---|---:|---:|
| edge | 273 | 88 |
| medium | 9,985 | 2,930 |
| small | 14,795 | 3,844 |

Every required action has positive coverage. In the small scope alone TLC
observed 1,112 `Submit`, 228 `StartFast`, 990 `FastVote`, 52 `Prepare`,
1,680 `Promise`, 508 `Recover`, 4,284 `ClassicVote`, and 2,096 `Learn`
transitions.

The translated PlusCal execution has the same projected distinct-state counts
in every scope. Its total diagnostic count differs by four states because the
evaluator also accounts for package/translation diagnostics; projected
behavior is identical.

## Contract and property diagnostics

The public contract exposes five exact TLA+ aliases and exact types for all
eight variables. Contract lint checks all five aliases and eight variables
without relying on prose-only record descriptions.

The evaluator independently checks candidate `Safety` and candidate
`Liveness`, alongside hidden safety/liveness and required-fairness checks.
Controlled local `Safety == FALSE` and `Liveness == FALSE` submissions are
required to fail only their corresponding property gate.

## Reproduction commands

```sh
uv run tlabench validate-task tasks/dev/fast-paxos
uv run tlabench validate-submission tasks/dev/fast-paxos examples/submissions/fast-paxos/golden
uv run tlabench validate-submission tasks/dev/fast-paxos examples/submissions/fast-paxos/pluscal
uv run tlabench audit-evaluator-api tasks/dev/fast-paxos

uv run tlabench score tasks/dev/fast-paxos \
  examples/submissions/fast-paxos/golden \
  --docker --curation --workers 4 \
  --output curation/mutants/fast-paxos/golden-final-docker-score.json

uv run tlabench score tasks/dev/fast-paxos \
  examples/submissions/fast-paxos/pluscal \
  --docker --curation --workers 4 \
  --output curation/mutants/fast-paxos/pluscal-final-docker-score.json

docker run --rm --network none -m 8g --cpus 8 \
  -v "$PWD:/workspace" -w /workspace tla-agent-bench:local \
  audit-traces tasks/dev/fast-paxos tasks/dev/fast-paxos/oracle \
  --jobs 1 --output curation/mutants/fast-paxos/trace-audit.json

uv run tlabench record-mutant-audit tasks/dev/fast-paxos \
  curation/mutants/fast-paxos/results \
  --output curation/mutants/fast-paxos/validation-summary.json
```

The score command's Docker runner disables networking. Trace replay was also
run explicitly with `--network none`.

## Deliberately rejected mutants

Two generated mutations survived the bounded evaluator and were not retained:
an existential weakening of the fast-intersection predicate and a classic
highest-report weakening that is unreachable in the frozen two-ballot small
scope. Retaining either would falsely claim machine discrimination. The
published suite contains only the 12 executable mutants with recorded failed
gates.
